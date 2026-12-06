"""Exercise normal ingest and projection in a leased Spanner sandbox."""

import asyncio
import json
import os
from pathlib import Path

import httpx
from fastapi import FastAPI
from rehearse_workbench_lifecycle import existing_gcloud_credentials
from context_graph.adapters.spanner.tenant_control import tenant_snapshot
from context_graph.api.routes import events
from context_graph.domain.pack_bundle import resolve_bundle
from context_graph.workbench.execution import Principal, sandbox_source_id
from context_graph.workbench.journey_runner import (
    OntologyRegistry,
    PackProjector,
    ProjectionConsumer,
    SourceTrustPolicy,
    frozen_registry,
    load_pack_file,
)
from context_graph.workbench.pool_config import configured_execution
from context_graph.workbench.spanner_pool import DedicatedSlot, SandboxPool

root = Path(__file__).resolve().parent
source = "decision-fixture"


class DevelopmentExperimentSlot(DedicatedSlot):
    """Request the supported twenty-minute lease for the larger development dataset."""
    def claim(self, *, run_id, bundle_digest, lease_seconds=1200):
        return super().claim(run_id=run_id, bundle_digest=bundle_digest, lease_seconds=1200)


async def main():
    existing_gcloud_credentials(os.environ["GCLOUD_BIN"])
    registry = OntologyRegistry(
        [
            *[p for p in frozen_registry().packs if p.name in {"core", "pdlc"}],
            *[load_pack_file(path) for path in sorted(root.glob("*.pack.yaml"))],
        ]
    )
    bundle = resolve_bundle(registry)
    assert bundle.identity == json.loads((root / "manifest.json").read_text())["bundle"]
    execution = configured_execution(Path(os.environ["ENGRAM_POOL_CONFIG"]))
    rows = json.loads((root / "topology-control-events.json").read_text())
    cases = []
    expected_by_family = {}
    probe = os.environ.get("ENGRAM_PROBE_SPLIT", "holdout" if os.environ.get("ENGRAM_HOLDOUT_PROBE") == "1" else "")
    if probe in {"dev", "everyday_dev", "everyday_holdout"} or os.environ.get("ENGRAM_ROUTING_LEDGER"):
        execution.pool = SandboxPool(tuple(
            DevelopmentExperimentSlot(s.database, resource=s.resource, pool_id=s.pool_id)
            for s in execution.pool.slots
        ))
    if probe:
        from seed_families import compile_families
        if probe == "dev":
            proposals = json.loads((root / "family-seeds/dev-v5-proposals.json").read_text())
            cases = json.loads((root / "challenge-authoring/proposed-dev-v5.json").read_text())
        elif probe in {"everyday_dev", "everyday_holdout"}:
            split = probe.removeprefix("everyday_")
            folder = root / "everyday-authoring"
            proposals = json.loads((folder / f"{split}-final-seeds.json").read_text())
            cases = json.loads((folder / f"{split}-final.json").read_text())
        elif probe == "holdout":
            proposals = json.loads((root / "family-seeds/holdout-proposals.json").read_text())
            authored = (root / "challenge-authoring/holdout-response.txt").read_text()
            cases, _ = json.JSONDecoder().raw_decode(authored[authored.index("["):])
        else:
            raise ValueError("Unknown discovery split")
        extra, expected_by_family = compile_families(registry, proposals, "tenant-a")
        rows.extend(extra)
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
                request.scope["engram.principal"] = Principal(
                    "fixture", rt.binding.tenant_id, frozenset({"api"}), sandbox_source_id(source)
                )
                return await call_next(request)

            sub = rt.stores.subscription("decision-fit", "worker")
            await sub.ensure_group()
            projector = PackProjector(
                registry,
                frozenset([source]),
                source_policy=SourceTrustPolicy.from_binding(rt.binding),
            )
            task = asyncio.create_task(
                ProjectionConsumer(sub, rt.stores.event_log, graph, rt.settings, projector).run()
            )
            try:
                async with httpx.AsyncClient(
                    transport=httpx.ASGITransport(app=app), base_url="http://fixture"
                ) as client:
                    result["ingest_batches"] = []
                    for offset in range(0, len(rows), 40):
                        batch = rows[offset:offset + 40]
                        response = await client.post("/v1/events/batch", json={"events": batch})
                        response.raise_for_status()
                        receipt = response.json()
                        result["ingest_batches"].append(receipt)
                        assert receipt["rejected"] == 0 and receipt["accepted"] == len(batch)
                async with asyncio.timeout(45 + len(rows) * 9):
                    while await sub.lag() or await sub.delivery_counts(100):
                        if task.done():
                            await task
                        await asyncio.sleep(0.5)
                with tenant_snapshot(
                    graph._database, graph._tenant_fence, operation="read"
                ) as snap:
                    expected = {
                        "APPROVED_BY",
                        "BILLED_AGAINST",
                        "GRANTED_TO",
                        "FULFILLED_BY_RELEASE",
                        "ASSOCIATED_DEPLOYMENT",
                        "ESCALATED_TO",
                    }
                    edges = list(snap.execute_sql("SELECT edge_type,src_id,dst_id FROM GraphEdges"))
                    result["links"] = sorted([list(row) for row in edges if row[0] in expected])
                assert {row[0] for row in result["links"]} == expected, result["links"]
                from context_graph.api.routes import artifacts
                from context_graph.ontology.__main__ import _retriever, evaluate_graph
                from context_graph.ontology.versioning import EvalPending, record_state

                names = sorted(pack.name for pack in registry.packs if pack.name != "core")
                await record_state(
                    graph, registry, applied="topology-control", extra={"eval_pending": names}
                )
                reports = await evaluate_graph(rt.settings, graph, registry, [root], record=True)
                result["evaluations"] = [report.as_dict() for report in reports]
                app.include_router(artifacts.router, prefix="/v1")
                app.state.artifacts = _retriever(rt.settings, graph, registry)
                app.state.eval_pending = EvalPending(graph, registry, ttl_s=0)
                result["pending"] = sorted(await app.state.eval_pending.packs())
                result["queries"] = []
                async with httpx.AsyncClient(
                    transport=httpx.ASGITransport(app=app), base_url="http://fixture"
                ) as client:
                    from snapshot_receipt import snapshot_receipt

                    result["before_repeat_ingest"] = snapshot_receipt(graph, registry)
                    result["duplicate_batches"] = []
                    for offset in range(0, len(rows), 40):
                        duplicate = await client.post("/v1/events/batch", json={"events": rows[offset:offset+40]})
                        duplicate.raise_for_status()
                        result["duplicate_batches"].append(duplicate.json())
                    result["after_repeat_ingest"] = snapshot_receipt(graph, registry)
                    before = result["before_repeat_ingest"]
                    after = result["after_repeat_ingest"]
                    assert all(before[k] == after[k] for k in before if k != "snapshot_time")
                    for control in json.loads((root / "topology-search-controls.json").read_text()):
                        response = await client.post(
                            "/v1/query/artifacts", json={"query": control["query"]}
                        )
                        body = response.json()
                        nodes = body.get("nodes", {})
                        citations = sorted(
                            {
                                n["provenance"]["event_id"]
                                for n in nodes.values()
                                if (n.get("provenance") or {}).get("event_id")
                            }
                        )
                        result["queries"].append(
                            {
                                "pack": control["pack"],
                                "status": response.status_code,
                                "nodes": sorted(nodes),
                                "citations": citations,
                                "edges": body.get("edges", []),
                                "truncated": body.get("meta", {}).get("truncated"),
                                "found_target": control["expected_node"] in nodes,
                                "missing_citations": sorted(
                                    set(control["required_citations"]) - set(citations)
                                ),
                            }
                        )
                    independent_targets = {
                        "hr": "Employee:EMP-21",
                        "procure": "Approval:APR-42",
                        "finance": "VendorInvoice:INV-42",
                        "sales": "SalesCommitment:CMT-42",
                        "security": "AccessGrant:GRT-42",
                        "support": "SupportTicket:TKT-42",
                        "incops": "R01Incident:example|INC-42",
                        "pdlc": "Release:example/payments|1.2.0",
                    }
                    result["independent_record_reads"] = []
                    for domain, target in independent_targets.items():
                        response = await client.post(
                            "/v1/query/artifacts",
                            json={
                                "query": "Show this record.",
                                "seed_mode": "explicit",
                                "seed_node_ids": [target],
                                "max_nodes": 1,
                            },
                        )
                        node = response.json().get("nodes", {}).get(target, {})
                        result["independent_record_reads"].append(
                            {
                                "domain": domain,
                                "target": target,
                                "status": response.status_code,
                                "source_event_id": (node.get("provenance") or {}).get("event_id"),
                            }
                        )
                    result[f"{probe or 'holdout'}_discovery"] = []
                    discovery_cases = [] if os.environ.get("ENGRAM_ROUTING_LEDGER") else cases
                    for case in discovery_cases:
                        response = await client.post("/v1/query/artifacts", json={"query": case["question"]})
                        body = response.json()
                        citations = sorted({n["provenance"]["event_id"] for n in body.get("nodes", {}).values()
                            if (n.get("provenance") or {}).get("event_id")})
                        expected = expected_by_family[case["id"]]
                        result[f"{probe or 'holdout'}_discovery"].append({
                            "id": case["id"], "status": response.status_code, "citations": citations,
                            "required": expected["required"], "forbidden": expected["forbidden"],
                            "missing": sorted(set(expected["required"]) - set(citations)),
                            "forbidden_hits": sorted(set(expected["forbidden"]) & set(citations)),
                            "truncated": body.get("meta", {}).get("truncated"),
                        })
                    if os.environ.get("ENGRAM_ROUTING_LEDGER"):
                        from hosted_route_replay import replay
                        result["routed_replay"] = await replay(
                            client, probe, cases, expected_by_family, os.environ["ENGRAM_ROUTING_LEDGER"]
                        )
            finally:
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)
    finally:
        if "rt" in locals():
            result["storage"] = rt.evidence
        Path(os.environ["ENGRAM_RECEIPT"]).write_text(
            json.dumps(result, default=str, indent=2) + "\n"
        )


if __name__ == "__main__":
    asyncio.run(main())
