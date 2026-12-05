import asyncio,json
from pathlib import Path
import httpx
from fastapi import FastAPI
from context_graph.api.routes import artifacts
from context_graph.adapters.memory.graph import MemoryGraphStore
from context_graph.domain.models import Event
from context_graph.domain.projection import event_to_node
from context_graph.domain.pack_projection import PackProjector
from context_graph.worker.pack_projection import apply_plan
from context_graph.workbench.journey_runner import frozen_registry,OntologyRegistry,load_pack_file
from context_graph.settings import Settings
from measure_probe import measure
async def main():
    root=Path(__file__).parent/'probe-a'
    reg=OntologyRegistry([*frozen_registry().packs,*[load_pack_file(root/(k+'.pack.yaml')) for k in ('incops','procure','sales')]])
    graph=MemoryGraphStore(); rows=list(map(json.loads,(root/'input.jsonl').read_text().splitlines()))
    projector=PackProjector(reg,frozenset(x['agent_id'] for x in rows))
    for i,row in enumerate(rows):
        event=Event.model_validate_json(json.dumps({k:v for k,v in row.items() if k!='payload'}|{'global_position':f'{i+1}-0'}))
        await graph.merge_event_node(event_to_node(event))
        await apply_plan(graph,projector.plan(event,row),1000)
    app=FastAPI();app.include_router(artifacts.router,prefix='/v1')
    app.state.settings=Settings();app.state.ontology=reg
    from context_graph.ontology.versioning import EvalPending, record_state
    await record_state(graph,reg,applied="r01-test",extra={"eval_pending":[]})
    app.state.eval_pending=EvalPending(graph,reg,ttl_s=0)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url='http://fixture') as api:
        probe=await measure(root,graph,reg,app.state.settings,app,api)
    (root.parent/'memory-probe-results.json').write_text(json.dumps(probe))
asyncio.run(main())
