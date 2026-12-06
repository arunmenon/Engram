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


async def run(configured: bool):
    existing_gcloud_credentials(os.environ["GCLOUD_BIN"])
    registry = experiment_registry(configured=configured)
    bundle = resolve_bundle(registry)
    execution = configured_execution(Path(os.environ["ENGRAM_POOL_CONFIG"]))
    inputs = [r["event"] for r in json.loads((ROOT / "input-traces.json").read_text()) if r["tenant_alias"] == "A"]
    receipt = {"bundle": bundle.identity, "workers": ["projection"], "batches": []}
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
                    for phase in ["initial", "replay"]:
                        response = await client.post("/v1/events/batch", json={"events": inputs})
                        response.raise_for_status()
                        receipt["batches"].append(response.json())
                        async with asyncio.timeout(120):
                            while await sub.lag() or await sub.delivery_counts(100):
                                if task.done():
                                    await task
                                await asyncio.sleep(0.5)
                        with tenant_snapshot(graph._database, graph._tenant_fence, operation="read") as snap:
                            receipt[phase] = {
                                table: [list(row) for row in snap.execute_sql(f"SELECT {cols} FROM {table} ORDER BY 1,2")]
                                for table, cols in {"Events":"event_id,event_type_tag","GraphNodes":"label,node_id,TO_JSON_STRING(props)", "GraphEdges":"src_id,edge_type,dst_id,TO_JSON_STRING(props)"}.items()
                            }
            finally:
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)
    finally:
        (ROOT / ("hosted-A-configured-projection.json" if configured else "hosted-A-projection-control.json")).write_text(json.dumps(receipt, indent=2, default=str)+"\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--configured", action="store_true")
    asyncio.run(run(parser.parse_args().configured))
