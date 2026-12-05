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
    method=ContextVar("engram_graph_method",default="outside_query")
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
        entry={"sql":statement,"profile":profile,"method":method.get()}
        records.append(entry)
        def consume():
            count=0
            for row in result:
                count+=1
                yield row
            entry["rows"]=count
            if profile and result.stats:
                entry["stats"]=dict(result.stats.query_stats or {})
                plan=result.stats.query_plan
                entry["operators"]=[n.display_name for n in plan.plan_nodes] if plan else []
        return consume()
    def read(snapshot,table,*args,**kwargs):
        ctx=metrics.get()
        stream=original_read(snapshot,table,*args,**kwargs)
        if ctx is None:
            return stream
        entry={"read_table":table,"method":method.get(),"rows":0}
        ctx[0].append(entry)
        def consume():
            for row in stream:
                entry["rows"]+=1
                yield row
        return consume()
    Snapshot.execute_sql=sql
    Snapshot.read=read
    def instrument(name,operation):
        async def run(*args,**kwargs):
            t=time.perf_counter()
            token=method.set(name)
            try:
                rows=await operation(*args,**kwargs)
            finally:
                method.reset(token)
            evidence_edges=[]
            event_ids=[]
            if name=="neighbors":
                evidence_edges=[{"source":r.get("source_key"),"event_id":r["node"]["event_id"]} for r in rows if r.get("node_label")=="Event" and r.get("node",{}).get("event_id")]
                event_ids=[edge["event_id"] for edge in evidence_edges]
            calls.append(dict(operation=name,rows=len(rows),event_ids=event_ids,evidence_edges=evidence_edges,ms=round((time.perf_counter()-t)*1000,3),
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
