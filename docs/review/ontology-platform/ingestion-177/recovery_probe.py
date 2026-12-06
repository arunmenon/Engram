"""Exercise pending extraction across a restart and a genuinely late employee."""
import asyncio

from context_graph.adapters.spanner.tenant_control import tenant_snapshot
from context_graph.domain.pack_extraction import extraction_profiles
from context_graph.worker.pack_extraction import PackExtractionConsumer
from local_extraction_model import LocalExtractionModel


async def drained(subscription, task):
    async with asyncio.timeout(150):
        while await subscription.lag() or await subscription.delivery_counts(100):
            if task.done():
                await task
            await asyncio.sleep(.3)


def snapshot(graph):
    with tenant_snapshot(graph._database, graph._tenant_fence, operation="read") as snap:
        return {
            table: [list(row) for row in snap.execute_sql(f"SELECT {columns} FROM {table} ORDER BY 1,2")]
            for table, columns in {"Events":"event_id,event_type_tag","GraphNodes":"label,node_id,TO_JSON_STRING(props)",
                                   "GraphEdges":"src_id,edge_type,dst_id,TO_JSON_STRING(props)"}.items()
        }


async def recovery(client, rt, registry, projector, projection_sub, projection_task, inputs, result):
    late_source, late_employee = inputs[6:8]
    local = LocalExtractionModel()
    await local.pin()
    result["model_calls"] = local.calls
    profiles = extraction_profiles(registry, max_nodes=10, max_links=10, max_text_chars=4000)
    def worker(subscription, model):
        return PackExtractionConsumer(subscription, rt.stores.event_log, rt.stores.graph, profiles, projector, model, rt.settings)
    async def ingest(event):
        response = await client.post("/v1/events/batch", json={"events":[event]})
        response.raise_for_status()
        assert response.json()["accepted"] == 1, response.json()
        await drained(projection_sub, projection_task)
        return response.json()

    class TimeoutModel:
        async def generate_text(self, prompt):
            raise TimeoutError("intentional experiment timeout")

    def subscription():
        return rt.stores.subscription("ingest-177-recovery", "restarting-worker")
    sub = subscription()
    await sub.ensure_group()
    result["source_ingest"] = await ingest(late_source)
    delivery, = await sub.read_new(1, 1000)
    try:
        await worker(sub, TimeoutModel()).process_message(delivery.position, delivery.fields)
    except TimeoutError:
        result["timeout_pending"] = await sub.delivery_counts(100)
    else:
        raise AssertionError("timeout did not reach worker boundary")
    result["after_timeout"] = snapshot(rt.stores.graph)
    reopened = subscription()
    task = asyncio.create_task(worker(reopened, local).run())
    try:
        await drained(reopened, task)
        result["after_restart_before_employee"] = snapshot(rt.stores.graph)
        result["employee_ingest"] = await ingest(late_employee)
        await drained(reopened, task)
        result["after_employee"] = snapshot(rt.stores.graph)
        result["repeat_source"] = await ingest(late_source)
        await drained(reopened, task)
        result["after_repeat"] = snapshot(rt.stores.graph)
        result["final_pending"] = await reopened.delivery_counts(100)
    finally:
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)
