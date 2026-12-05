"""Exercise normal ingest and projection in a leased Spanner sandbox."""
import asyncio
import json
import os
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

import httpx
from fastapi import FastAPI
from rehearse_workbench_lifecycle import existing_gcloud_credentials
from context_graph.adapters.spanner.tenant_control import tenant_snapshot
from context_graph.api.routes import artifacts, events
from context_graph.ontology.__main__ import _retriever, evaluate_graph
from context_graph.ontology.versioning import EvalPending, record_state
from context_graph.domain.pack_bundle import resolve_bundle
from context_graph.workbench.execution import Principal, sandbox_source_id
from context_graph.workbench.journey_runner import (
    OntologyRegistry, PackProjector, ProjectionConsumer, SourceTrustPolicy,
    frozen_registry, load_pack_file,
)
from context_graph.workbench.pool_config import configured_execution

root = Path(__file__).resolve().parent
source = "decision-fixture"


def event(kind, number, payload):
    return dict(event_id=str(uuid5(NAMESPACE_URL, "decision-fit/" + str(number))),
                event_type=kind, occurred_at=f"2026-11-0{number}T10:00:00Z",
                session_id="decision-fit", agent_id=source, trace_id=f"trace-{number}",
                payload_ref=f"fixture:{number}", payload=payload)


async def main():
    existing_gcloud_credentials(os.environ["GCLOUD_BIN"])
    registry = OntologyRegistry([*[p for p in frozen_registry().packs if p.name == "core"], *[
        load_pack_file(root / name) for name in ("hr.pack.yaml", "procure.pack.yaml")]])
    bundle = resolve_bundle(registry)
    execution = configured_execution(Path(os.environ["ENGRAM_POOL_CONFIG"]))
    rows = [
        event("hr.employment.recorded", 1, dict(employee_id="EMP-21", employment_status="active", effective_on="2026-11-01")),
        event("procure.approval.recorded", 2, dict(approval_id="APR-42", po_id="PO-42", approved_on="2026-11-02", employee_id="EMP-21")),
        event("hr.employment.recorded", 3, dict(employee_id="EMP-21", employment_status="departed", effective_on="2026-11-03")),
        event("hr.employment.recorded", 4, dict(employee_id="EMP-22", employment_status="active", effective_on="2026-11-04")),
    ]
    rows.append(event("procure.approval.recorded", 5, dict(approval_id="APR-43", po_id="PO-43", approved_on="2026-11-05", employee_id="EMP-22")))
    result = {"bundle": bundle.identity, "input": rows}
    try:
        async with execution.open(bundle, [source]) as rt:
            graph = rt.stores.graph
            await graph.ensure_pack_schema(registry, rt.settings.embedding.dimensions)
            app = FastAPI()
            app.include_router(events.router, prefix="/v1")
            app.state.settings = rt.settings
            app.state.ontology = registry
            app.state.event_store = rt.stores.event_log
            app.state.tenant_binding = rt.binding

            @app.middleware("http")
            async def synthetic_principal(request, call_next):
                request.scope["engram.principal"] = Principal("fixture", rt.binding.tenant_id,
                    frozenset({"api"}), sandbox_source_id(source))
                return await call_next(request)

            sub = rt.stores.subscription("decision-fit", "worker")
            await sub.ensure_group()
            projector = PackProjector(registry, frozenset([source]), source_policy=SourceTrustPolicy.from_binding(rt.binding))
            task = asyncio.create_task(ProjectionConsumer(sub, rt.stores.event_log, graph, rt.settings, projector).run())
            try:
                async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://fixture") as client:
                    response = await client.post("/v1/events/batch", json={"events": rows})
                    result["ingest"] = response.json()
                    response.raise_for_status()
                async with asyncio.timeout(120):
                    while await sub.lag() or await sub.delivery_counts(100):
                        if task.done():
                            await task
                        await asyncio.sleep(.5)
                with tenant_snapshot(graph._database, graph._tenant_fence, operation="read") as snap:
                    result["nodes"] = list(snap.execute_sql("SELECT node_id,label FROM GraphNodes WHERE label IN ('Approval','Employee') ORDER BY node_id"))
                    result["edges"] = list(snap.execute_sql("SELECT src_id,dst_id FROM GraphEdges WHERE edge_type='APPROVED_BY'"))
                assert {tuple(edge) for edge in result["edges"]} == {("Approval:APR-42", "Employee:EMP-21"), ("Approval:APR-43", "Employee:EMP-22")}
                await record_state(graph, registry, applied="fixture-ingested", extra={"eval_pending": ["hr", "procure"]})
                reports = await evaluate_graph(rt.settings, graph, registry, [root], record=True)
                result["evaluations"] = [report.as_dict() for report in reports]
                app.include_router(artifacts.router, prefix="/v1")
                app.state.artifacts = _retriever(rt.settings, graph, registry)
                app.state.eval_pending = EvalPending(graph, registry, ttl_s=0)
                result["pending"] = sorted(await app.state.eval_pending.packs())
                async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://fixture") as client:
                    res = await client.post("/v1/query/artifacts", json={"query": "Who approved APR-42 and when did the employee leave?"})
                    result["search"] = {"status": res.status_code, "body": res.json()}
                    broad_query = "Which purchases were approved by employees who later left the company?"
                    broad = await client.post("/v1/query/artifacts", json={"query": broad_query})
                    result["enumeration"] = {"query": broad_query, "status": broad.status_code, "body": broad.json(),
                        "expected_evidence": [rows[1]["event_id"], rows[2]["event_id"]],
                        "forbidden_answer_purchase": "PO-43"}
                assert reports and all(report.passed for report in reports), result["evaluations"]
                assert not result["pending"] and res.status_code == 200

                import secrets
                from context_graph.api.tenants import create_tenant_app
                from context_graph.tenancy import TenantCatalog, CredentialGrant
                grants = []
                tokens = {}
                for identity, scope in [("both", {"procure", "hr"}), ("buyer", {"procure"})]:
                    tokens[identity] = secrets.token_hex(32)
                    reader = Principal(identity, rt.binding.tenant_id, frozenset({"api"}), sandbox_source_id(source), frozenset(scope))
                    grants.append(CredentialGrant.from_token(reader, tokens[identity]))
                gateway = create_tenant_app(TenantCatalog((rt.binding,), tuple(grants)))
                await gateway._start()
                try:
                    result["credential_reads"] = []
                    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=gateway), base_url="http://fixture") as api:
                        result["availability_control"] = {
                            "business_packs": sorted(p.name for p in registry.packs if p.name != "core"),
                            "bundle": bundle.identity, "reads": [],
                        }
                        for question in ["Who approved APR-42?", "Which invoice was billed against INV-42?"]:
                            response = await api.post("/v1/query/artifacts", json={"query": question},
                                headers={"Authorization":"Bearer "+tokens["both"]})
                            body = response.json()
                            result["availability_control"]["reads"].append({
                                "query": question, "status": response.status_code,
                                "nodes": sorted(body.get("nodes", {})),
                                "inferred_intents": body.get("meta", {}).get("inferred_intents", {}),
                            })
                        positive, absent = result["availability_control"]["reads"]
                        assert positive["status"] == absent["status"] == 200
                        assert "Approval:APR-42" in positive["nodes"] and not absent["nodes"]
                        assert "invoice_order" not in absent["inferred_intents"]
                        for identity, payload in [
                            ("both", {"query": "Who approved APR-42?"}),
                            ("buyer", {"query": "Who approved APR-42?"}),
                            ("buyer", {"query": "employee", "seed_mode": "explicit", "seed_node_ids": ["Employee:EMP-21"]}),
                            ("both", {"query": "Who approved APR-42?"}),
                        ]:
                            resp = await api.post("/v1/query/artifacts", json=payload, headers={"Authorization":"Bearer "+tokens[identity]})
                            result["credential_reads"].append({"reader":identity,"request":payload,"status":resp.status_code,"body":resp.json()})
                finally:
                    await gateway._stop()
                # Controlled storage probe after all normal API requests have completed.
                from context_graph.ports.pack_graph import EdgeWrite, NodeRef
                employee = NodeRef("Employee", "Employee:EMP-21")
                visible = NodeRef("Approval", "Approval:APR-43")
                await graph.upsert_edges([EdgeWrite("PROBE_LINK", employee, endpoint, {}) for endpoint in (visible, NodeRef("Employee", "Employee:EMP-22"))])
                baseline = await graph.neighbors([employee], ["PROBE_LINK"], "out", 1)
                scoped = await graph.neighbors([employee], ["PROBE_LINK"], "out", 1, readable_labels=frozenset({"Employee"}))
                result["bounded_read"] = {"unrestricted": [r["target_key"] for r in baseline], "hr_only": [r["target_key"] for r in scoped], "limit": 1}
                assert result["bounded_read"] == {"unrestricted": ["Approval:APR-43"], "hr_only": ["Employee:EMP-22"], "limit": 1}
                full, limited, denied, again = result["credential_reads"]
                assert full["status"] == limited["status"] == again["status"] == 200
                assert denied["status"] == 403
                assert set(full["body"]["nodes"]) == set(again["body"]["nodes"]) == {"Employee:EMP-21", "Approval:APR-42"}
                assert set(limited["body"]["nodes"]) == {"Approval:APR-42"}
                serialized = json.dumps(limited["body"])
                assert not any(value in serialized for value in ["EMP-21", "departed", rows[2]["event_id"]])
                assert rows[1]["event_id"] in serialized and rows[2]["event_id"] in json.dumps(full["body"])
            finally:
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)
    finally:
        if "rt" in locals():
            result["storage"] = rt.evidence
        Path(os.environ["ENGRAM_RECEIPT"]).write_text(json.dumps(result, default=str, indent=2) + "\n")


if __name__ == "__main__":
    asyncio.run(main())
