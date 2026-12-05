"""Compare observable answer changes independently of timing and request admin metadata."""
import json,sys
from pathlib import Path
from collections import Counter
from grade import grade
before,after,out=map(Path,sys.argv[1:])
_,base=grade(before); _,candidate=grade(after)
rows=[]
for key,v in candidate.items():
    old=base[key]
    diff={f:{"before":old[f],"after":v[f]} for f in old if f not in {"elapsed_s","graph_calls"} and old[f]!=v[f]}
    if not diff:continue
    notes=[]
    if 'status' in diff:notes.append(f"HTTP {old['status']} to {v['status']}; returned candidates: {len(v['candidates'])}")
    if 'seed' in diff:notes.append("starting records changed")
    if 'nodes' in diff:
        x,y=old["nodes"],v["nodes"]
        notes.append(f"returned {len(set(y)-set(x))} added and {len(set(x)-set(y))} removed records" if set(x)!=set(y) else "same records, different order")
    for field,description in [('missing','required event IDs missing'),('forbidden','forbidden event IDs returned'),('ordering','failed ordering constraints'),('missing_candidates','disambiguation candidates missing')]:
        if field in diff:notes.append(f"{description}: {len(old[field])} to {len(v[field])}")
    rows.append({"turn":key[0],"route":key[1],"observed_changes":notes,"delta":diff})
out.write_text(json.dumps(dict(routes=dict(Counter(k[1] for k in base)),changes=rows),indent=2))
print(len(rows),out.name)
