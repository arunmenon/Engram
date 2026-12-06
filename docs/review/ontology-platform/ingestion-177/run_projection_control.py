"""Record hosted Tenant A ledger and projection results for the frozen as-is packs."""
import argparse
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
from context_graph.workbench.journey_runner import PackProjector, ProjectionConsumer, SourceTrustPolicy
from context_graph.workbench.pool_config import configured_execution
from experiment_registry import experiment_registry

ROOT = Path(__file__).resolve().parent
SOURCE = "decision-fixture"


async def run(configured: bool, extract_pair: bool, route: bool, full: bool, tenant: str, recover: bool):
    existing_gcloud_credentials(os.environ["GCLOUD_BIN"])
    registry = experiment_registry(configured=configured)
    bundle = resolve_bundle(registry)
    from tenant_b_execution import TenantBExecution
    execution = TenantBExecution() if tenant == "B" else configured_execution(Path(os.environ["ENGRAM_POOL_CONFIG"]))
    if full and tenant == "A":
        from context_graph.workbench.spanner_pool import DedicatedSlot, SandboxPool

        class ExperimentSlot(DedicatedSlot):
            def claim(self, *, run_id, bundle_digest, lease_seconds=1200):
                return super().claim(run_id=run_id, bundle_digest=bundle_digest, lease_seconds=lease_seconds)

        execution.pool = SandboxPool(tuple(
            ExperimentSlot(s.database, resource=s.resource, pool_id=s.pool_id) for s in execution.pool.slots
        ))
    inputs = [r["event"] for r in json.loads((ROOT / "input-traces.json").read_text()) if r["tenant_alias"] == tenant]
    receipt = {"bundle": bundle.identity, "workers": ["projection"], "batches": []}
    output = "hosted-A-configured-projection.json" if configured else "hosted-A-projection-control.json"
    if route:
        from jev_routing import score
        output = "hosted-A-routing.json"
        receipt["routing"] = {}
    if extract_pair or full:
        from local_extraction_model import LocalExtractionModel
        from context_graph.domain.pack_extraction import extraction_profiles
        from context_graph.worker.pack_extraction import PackExtractionConsumer

        output = "hosted-A-extraction-pair.json"
        if full:
            output = ("hosted-A-assisted.json" if route else "hosted-A-unassisted.json") if configured else "hosted-A-as-is-workers.json"
        else:
            inputs = inputs[:3]  # Employee setup, assertion, then same-vocabulary question.
        model = LocalExtractionModel()
        await model.pin()
        receipt["workers"].append("pack extraction")
        receipt["model_calls"] = model.calls
    try:
        async with execution.open(bundle, [SOURCE]) as rt:
            receipt["lease"] = rt.evidence
            receipt["tenant"] = rt.binding.tenant_id
            graph = rt.stores.graph
            await graph.ensure_pack_schema(registry, rt.settings.embedding.dimensions)
            app = FastAPI()
            app.include_router(events.router, prefix="/v1")
            app.state.settings = rt.settings
            app.state.ontology = registry
            app.state.event_store = rt.stores.event_log
            app.state.tenant_binding = rt.binding

            @app.middleware("http")
            async def authenticate(request, call_next):
                request.scope["engram.principal"] = Principal(
                    "fixture", rt.binding.tenant_id, frozenset({"api"}), sandbox_source_id(SOURCE)
                )
                return await call_next(request)

            sub = rt.stores.subscription("ingest-177-control", "worker")
            await sub.ensure_group()
            projector = PackProjector(registry, frozenset([SOURCE]), source_policy=SourceTrustPolicy.from_binding(rt.binding))
            task = asyncio.create_task(ProjectionConsumer(sub, rt.stores.event_log, graph, rt.settings, projector).run())
            try:
                async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://fixture") as client:
                    if recover:
                        from recovery_probe import recovery
                        output = "hosted-A-recovery.json"
                        await recovery(client, rt, registry, projector, sub, task, inputs, receipt)
                        return
                    for phase in ["initial", "replay"]:
                        response = await client.post("/v1/events/batch", json={"events": inputs})
                        response.raise_for_status()
                        receipt["batches"].append(response.json())
                        async with asyncio.timeout(120):
                            while await sub.lag() or await sub.delivery_counts(100):
                                if task.done():
                                    await task
                                await asyncio.sleep(0.5)
                        if route and phase == "initial":
                            for row in inputs:
                                event_id = row["event_id"]
                                (record,) = await rt.stores.event_log.get_accepted_records([event_id])
                                receipt["routing"][event_id] = await asyncio.to_thread(
                                    score, tenant, record, registry, Path(os.environ["ENGRAM_JEV_LEDGER"])
                                )
                        if (extract_pair or full) and phase == "initial":
                            profiles = extraction_profiles(registry, max_nodes=10, max_links=10, max_text_chars=4000)
                            worker = PackExtractionConsumer(
                                rt.stores.subscription("ingest-177-pair", "worker"),
                                rt.stores.event_log, graph, profiles, projector, model, rt.settings,
                            )
                            # Invoke the worker handler in ledger order for this diagnostic.
                            # Subscription redelivery and restart are separate full-run checks.
                            accepted = {event["event_id"] for event in response.json()["results"]}
                            for row in inputs:
                                if row["event_id"] not in accepted:
                                    continue
                                if route:
                                    selected = receipt["routing"][row["event_id"]]["selected"]
                                    worker._profiles = [profile for profile in profiles if profile.pack_name in selected]
                                await worker.process_message(row["event_id"], {"event_id": row["event_id"]})
                        with tenant_snapshot(graph._database, graph._tenant_fence, operation="read") as snap:
                            receipt[phase] = {
                                table: [list(row) for row in snap.execute_sql(f"SELECT {cols} FROM {table} ORDER BY 1,2")]
                                for table, cols in {"Events":"event_id,event_type_tag","GraphNodes":"label,node_id,TO_JSON_STRING(props)", "GraphEdges":"src_id,edge_type,dst_id,TO_JSON_STRING(props)"}.items()
                            }
            finally:
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)
    finally:
        (ROOT / output.replace("hosted-A-", f"hosted-{tenant}-")).write_text(json.dumps(receipt, indent=2, default=str)+"\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--configured", action="store_true")
    parser.add_argument("--extract-pair", action="store_true")
    parser.add_argument("--route", action="store_true")
    parser.add_argument("--full", action="store_true")
    parser.add_argument("--tenant", choices=["A", "B"], default="A")
    parser.add_argument("--recovery", action="store_true")
    parser.add_argument("--as-is-extract", action="store_true")
    args = parser.parse_args()
    asyncio.run(run(args.configured or args.extract_pair or args.route or args.full or args.recovery, args.extract_pair, args.route, args.full or args.as_is_extract, args.tenant, args.recovery))
