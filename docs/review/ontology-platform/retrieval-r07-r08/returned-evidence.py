"""Compare exact ordered records, citation -> record mapping and graph edge identities."""
import json,sys,collections
from pathlib import Path

def answers(path):
    rows={}
    for a in json.loads(Path(path).read_text())["answers"]:
        body=a["body"]; meta=body.get("meta",{}); nodes=body.get("nodes",{})
        rows[a["route"],a["turn"]]={
            "status":a["status"],
            "nodes":list(nodes),
            "citations":{k:(n.get("provenance") or {}).get("event_id") for k,n in nodes.items()},
            "edges":sorted(json.dumps([edge.get(k) for k in ("source","target","edge_type")]) for edge in body.get("edges",[])),
            "seed_nodes":meta.get("seed_nodes"),"inferred_intents":meta.get("inferred_intents"),
            "truncated":meta.get("truncated"),"capacity":meta.get("capacity"),
            "candidate_ids":body.get("candidate_ids"),"reason":body.get("reason"),
            "retrieval_channels":meta.get("retrieval_channels")
        }
    return rows

a,b=map(answers,sys.argv[1:3]); assert a.keys()==b.keys()
changes=[]
for k in sorted(a):
    delta={f:{"before":v,"after":b[k][f]} for f,v in a[k].items() if v!=b[k][f]}
    if delta: changes.append({"route":k[0],"turn":k[1],"changed":delta})
Path(sys.argv[3]).write_text(json.dumps({"checked":dict(collections.Counter(k[0] for k in a)),"changes":changes},indent=2))
print([(x["turn"],list(x["changed"])) for x in changes])
