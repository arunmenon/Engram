import collections,json,statistics,sys
from pathlib import Path
p=Path(sys.argv[1]); d=json.loads((p/'result.json').read_text())
assert len(d['receipts'])==34 and not d['errors'] and not d['dead_letters'] and d['storage']['cleanup']=='verified'
rows=d['probe']
assert len(rows)==72 and all(r['status']==200 and r['stored_matches'] and not r['forbidden_hits'] for r in rows)
summary=[]
for key in sorted(set(r['key'] for r in rows)):
 for mode in ('latest','history','text'):
    samples=[r for r in rows if r['key']==key and r['mode']==mode]
    t=samples[0]; timings=sorted(r['elapsed_ms'] for r in samples if r['trial']>0)
    fields=collections.defaultdict(list)
    ops=collections.Counter()
    for record in t.get('db',[]):
        for k,v in record.get('stats',{}).items():
            fields[k].append(v)
        ops.update(record.get('operators',[]))
    summary.append(dict(key=key,size=t['degree'],mode=mode,stored_match=True,forbidden_hits=0,
        expected_latest=t['expected_latest'],expected_history=t['expected_history'],cited=[r['cited'] for r in samples],
        correct_citation_runs=sum(bool(set(r['cited'])&set(r['expected_latest'] if mode=='latest' else [r['expected_history']])) for r in samples) if mode!='text' else None,
        truncated=[r['truncated'] for r in samples], counts_by_operation=dict(collections.Counter(c['operation'] for c in t['calls'])),
        adapter_rows=sum(c['rows'] for c in t['calls']),adapter_bytes_estimate=sum(c['bytes_serialized'] for c in t['calls']),
        server_stat_fields=dict(fields),server_plan_operators=dict(ops),database_read_calls=len(t.get('db',[])),
        sql_statements=sum('sql' in c for c in t.get('db',[])),direct_reads=sum('read_table' in c for c in t.get('db',[])),
        ordinary_time_ms=timings,ordinary_median_ms=statistics.median(timings),ordinary_max_ms=max(timings),
        ordinary_p95_ms=max(timings),ordinary_n=len(timings),timeouts=0))
(p/'summary.json').write_text(json.dumps(summary,indent=2,default=str))
print('summarized',len(summary),'cases', 'cleanup',d['storage']['cleanup'])
