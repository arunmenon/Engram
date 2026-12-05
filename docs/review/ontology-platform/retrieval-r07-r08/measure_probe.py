import json,time
from context_graph.ontology.__main__ import _retriever
from context_graph.ports.pack_graph import NodeRef

async def measure(root,graph,registry,settings,app,api):
    oracle=json.loads((root/'oracle.json').read_text())
    settings.ontology.retrieval_neighbor_limit=3
    app.state.artifacts=_retriever(settings,graph,registry)
    calls=[]
    from contextvars import ContextVar
    from google.cloud.spanner_v1.snapshot import Snapshot
    from google.cloud.spanner_v1.types import ExecuteSqlRequest
    metrics=ContextVar("probe_metrics",default=None)
    original_sql=Snapshot.execute_sql
    original_read=Snapshot.read
    def sql(snapshot, statement, *args, **kwargs):
        context=metrics.get()
        if context is None:
            return original_sql(snapshot,statement,*args,**kwargs)
        records,profile=context
        if profile:
            kwargs["query_mode"]=ExecuteSqlRequest.QueryMode.PROFILE
        result=original_sql(snapshot,statement,*args,**kwargs)
        entry={"sql":statement,"profile":profile}
        records.append(entry)
        def consume():
            count=0
            for row in result:
                count+=1
                yield row
            entry["rows"]=count
            if profile and result.stats:
                entry["stats"]=dict(result.stats.query_stats or {})
                entry["operators"]=[n.display_name for n in result.stats.query_plan.plan_nodes]
        return consume()
    def read(snapshot,table,*args,**kwargs):
        ctx=metrics.get()
        if ctx is not None:ctx[0].append({"read_table":table})
        return original_read(snapshot,table,*args,**kwargs)
    Snapshot.execute_sql=sql
    Snapshot.read=read
    def instrument(name,operation):
        async def run(*args,**kwargs):
            t=time.perf_counter()
            rows=await operation(*args,**kwargs)
            calls.append(dict(operation=name,rows=len(rows),ms=round((time.perf_counter()-t)*1000,3),
                              bytes_serialized=len(json.dumps(list(rows.items()) if isinstance(rows,dict) else rows,default=str).encode())))
            return rows
        return run
    for name in ('search_node_labels','find_nodes','find_nodes_matching','search_nodes','neighbors','get_nodes'):
        if hasattr(graph,name):
            setattr(graph,name,instrument(name,getattr(graph,name)))
    output=[]
    for case in oracle:
        key=case['label']+':'+case['scope']+'|'+case['key']
        ref=NodeRef(case['label'],key)
        sources=await graph.neighbors([ref],['DERIVED_FROM'],'out',100)
        stored=[e['node']['event_id'] for e in sources]
        for mode,question in [('latest',f"What happened most recently to {case['key']} in {case['scope']}?"),
                              ('history',f"What originally justified {case['key']} in {case['scope']}?"),
                              ('text',f"Find {case['description']}")]:
            for trial in range(3):
                calls.clear(); db=[]; metrics.set((db,trial==0)); t=time.perf_counter()
                res=await api.post('/v1/query/artifacts',json={'query':question})
                body=res.json(); meta=body.get('meta',{})
                ids=[n['provenance']['event_id'] for n in body.get('nodes',{}).values() if n.get('provenance')]
                output.append(dict(key=key,mode=mode,question=question,trial=trial,degree=case['size'],
                    stored=stored,stored_matches=set(stored)==set(case['ids']),expected_latest=case['latest'],
                    expected_history=case['historical'],cited=ids,forbidden_hits=sorted(set(ids)&set(case['forbidden'])),
                    db=db,status=res.status_code,seeds=meta.get('seed_nodes'),truncated=meta.get('truncated'),
                    elapsed_ms=round(1000*(time.perf_counter()-t),2),calls=list(calls)))
    metrics.set(None)
    Snapshot.execute_sql=original_sql
    Snapshot.read=original_read
    return output
