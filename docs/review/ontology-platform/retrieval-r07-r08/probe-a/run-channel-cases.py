import asyncio,json,time
from pathlib import Path
import httpx
from fastapi import FastAPI
from rehearse_workbench_lifecycle import existing_gcloud_credentials
from context_graph.api.routes import events,artifacts
from context_graph.workbench.journey_runner import frozen_registry,OntologyRegistry,load_pack_file,ProjectionConsumer,PackProjector,SourceTrustPolicy,observed_graph
from context_graph.domain.pack_bundle import resolve_bundle
from context_graph.workbench.pool_config import configured_execution
from context_graph.workbench.execution import sandbox_source_id,Principal
from context_graph.ontology.__main__ import _retriever
root=Path(__file__).resolve().parent
async def main():
    registry=OntologyRegistry([*frozen_registry().packs,*[load_pack_file(root/(n+'.pack.yaml')) for n in ('incops','procure','sales')]])
    bundle=resolve_bundle(registry)
    existing_gcloud_credentials('/Users/arunmenon/google-cloud-sdk/bin/gcloud')
    ex=configured_execution(Path('.workbench/spanner-pool-live.json'))
    rows=[json.loads(s) for s in (root/'input.jsonl').read_text().splitlines()]
    aliases=sorted(set(r['agent_id'] for r in rows))
    result={'receipts':[],'errors':[],'answers':[]}
    from context_graph.api.routes import query
    from context_graph.retrieval import RetrievalEngine
    from context_graph.domain.pack_intents import RegistryIntents
    from context_graph.ontology.__main__ import evaluate_graph
    from context_graph.ontology.versioning import record_state
    from context_graph.workbench.storage_views import observed_dead_letters
    from context_graph.adapters.spanner.tenant_control import tenant_snapshot
    try:
        async with ex.open(bundle,aliases) as rt:
            app=FastAPI();app.include_router(events.router,prefix='/v1');app.include_router(artifacts.router,prefix='/v1')
            g=rt.stores.graph
            await g.ensure_pack_schema(registry,rt.settings.embedding.dimensions)
            app.state.settings=rt.settings;app.state.ontology=registry;app.state.event_store=rt.stores.event_log;app.state.tenant_binding=rt.binding;app.state.artifacts=_retriever(rt.settings,g,registry)
            from context_graph.ontology.versioning import EvalPending
            app.state.eval_pending=EvalPending(g,registry,ttl_s=0)
            @app.middleware('http')
            async def principal(req,call):
                req.scope['engram.principal']=Principal('sandbox-example',rt.binding.tenant_id,frozenset({'api'}),sandbox_source_id(req.headers.get('x-fixture-alias',aliases[0])))
                return await call(req)
            app.include_router(query.router,prefix='/v1')
            app.state.retrieval=RetrievalEngine(rt.stores.graph_reads,decay=rt.settings.decay,keyword_index=rt.stores.keyword_index,vector_index=rt.stores.vector_index,intents=RegistryIntents.for_events(registry),pending_packs=app.state.eval_pending.packs,bundle=bundle,pack_graph=g,provenance_source='spanner')
            rt.settings.consumer.projection_batch_size=32
            rt.settings.consumer.projection_batch_timeout_ms=5000
            sub=rt.stores.subscription('r01-projection','trial');await sub.ensure_group()
            consumer=ProjectionConsumer(sub,rt.stores.event_log,g,rt.settings,PackProjector(registry,frozenset(aliases),source_policy=SourceTrustPolicy.from_binding(rt.binding)))
            task=asyncio.create_task(consumer.run())
            try:
                async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url='http://trial') as api:
                    from itertools import groupby
                    for alias,group in groupby(rows,key=lambda r:r['agent_id']):
                        chunk=list(group)
                        for offset in range(0,len(chunk),25):
                            resp=await api.post('/v1/events/batch',json={'events':chunk[offset:offset+25]},headers={'x-fixture-alias':alias})
                            body=resp.json()
                            result['receipts'].extend(body.get('results',[]))
                            result['errors'].extend(body.get('errors',[body] if resp.status_code!=201 else []))
                    print('INGESTED',len(result['receipts']),len(result['errors']),flush=True)
                    async with asyncio.timeout(490):
                        while await sub.lag() or await sub.delivery_counts(100):
                            if task.done(): await task
                            await asyncio.sleep(.5)
                    result['dead_letters']=await observed_dead_letters(sub)
                    with tenant_snapshot(g._database,g._tenant_fence,operation='read') as snapshot:
                        result['nodes_by_type']=dict(snapshot.execute_sql('SELECT label, COUNT(*) FROM GraphNodes GROUP BY label'))
                        result['links']=list(snapshot.execute_sql("SELECT src_id, edge_type, dst_id FROM GraphEdges WHERE edge_type IN ('JUSTIFIED_BY','LINKED_CHANGE')"))
                    print('PROJECTED',result['nodes_by_type'],len(result['dead_letters']),flush=True)
                    await record_state(g,registry,applied='r01-test',extra={'eval_pending':[]})
                    result['pending']=sorted(await app.state.eval_pending.packs())
                    from unittest.mock import AsyncMock
                    from context_graph.ports.errors import RuntimeFencedError
                    engine = app.state.retrieval
                    for state in ("empty", "disabled", "failed", "partial", "fenced"):
                        session = rows[0]["session_id"] if state in ("partial","fenced") else "absent-session"
                        keyword = rt.stores.keyword_index
                        if state == "disabled":
                            keyword = None
                        elif state in ("failed","partial","fenced"):
                            keyword = AsyncMock()
                            keyword.search.side_effect = RuntimeFencedError("fixture fence") if state=="fenced" else TimeoutError("private fixture detail")
                        engine._keyword_index = keyword
                        try:
                            response = await api.post("/v1/query/subgraph",json=dict(query="unmatchablexyz",session_id=session,agent_id="r01-reader"))
                        except RuntimeFencedError:
                            assert state=="fenced"
                            result["answers"].append(dict(state=state,typed_error="RuntimeFencedError"))
                            continue
                        body=response.json()
                        result["answers"].append(dict(state=state,status=response.status_code,meta=body.get("meta"),nodes=list(body.get("nodes",{}))))
                        assert state!="fenced" and response.status_code==200,(state,response.status_code)
                        meta=body["meta"]
                        assert meta["channel_outcomes"]["bm25"]["status"]==("failed" if state=="partial" else state)
                        assert meta["partial"]==(state=="partial") and bool(body["nodes"])==(state=="partial")
                        assert "private fixture detail" not in response.text
            finally:
                task.cancel();await asyncio.gather(task,return_exceptions=True)
    finally:
        if 'rt' in locals():result['storage']=rt.evidence
        (root/'result.json').write_text(json.dumps(result,default=str,indent=2))
asyncio.run(main())
