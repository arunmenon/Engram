"""Generate the two operator views and verify full source accounting."""
import json
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
def read(name):
    return json.loads((ROOT/name).read_text())
def write(name,value):
    (ROOT/name).write_text(json.dumps(value,indent=2,ensure_ascii=False)+"\n")
def clean(s):
    return s.replace("**","").replace("*","").replace("`","").strip()
items = {r["id"]:r for r in read("discovery-items.json")}
legacy = {r["id"]:r for r in read("../jev-evaluation/onboarding-taxonomy/catalogue.json")}
edits = read("editorial-capabilities.json")
boundaries = read("domain-boundaries.json")
source_caps = read("discovery-capability-decisions.json")
extra = read("additional-records.json")
ledger = read("reconciliation.json")
record = {r["source"]:r for r in ledger}
assert len(record)==len(ledger)
assert {k for k,v in record.items() if v["level"]=="item"}==items.keys()
assert {k for k,v in record.items() if v["level"]=="legacy"}==legacy.keys()
assert {k for k,v in record.items() if v["level"]=="subdomain"}=={k.rsplit(".",1)[0] for k in items}
caps=items|edits
grouped=defaultdict(list)
for k in [*items,*legacy]:
    grouped[record[k]["task"]].append(k)
for k,v in edits.items():
    grouped["TASK-"+k].append(k)
# Source order and names remain frozen. Published IDs have distinct capability/task namespaces.
catalogue=[]; hierarchy={}
for key,variants in grouped.items():
    cid=record[key]["capability"] if key in record else key.removeprefix("TASK-")
    c=caps[cid]; domain=c["domain"]; area=source_caps.get(cid,{}).get("subdomain",c["subdomain"])
    system=clean(c["source_system"]);role=system.split("Lifecycle")[0].strip(" |.")
    owner=c.get("owner") or re.sub(r"^Role\s*/\s*(?:Source System|system):\s*", "",role,flags=re.I).split(";")[0].split(" / ")[0].strip()
    a=hierarchy.setdefault(domain,{}).setdefault(area,{})
    a[cid]={"title":c["capability"],"owner":owner,"source":system,
            "proposed_records":c["ontology"]+" "+extra.get(cid,"")}
    v=legacy.get(key) or (items|edits)[variants[0]]
    title=v["title"] if key in legacy else re.split(r"\s*\[|\s*\(\*Facts",v["task"])[0].strip()
    task={"task_id":key if key in legacy or key.startswith("TASK-") else "TASK-"+key,
          "domain":domain,"subdomain":area,"capability_id":"CAP-"+cid,"title":title,"business_owner":owner,
          "source_ids":[x for x in variants if x in items],"legacy_ids":[x for x in variants if x in legacy],
          "legacy_home_pack":legacy[key]["pack"] if key in legacy else None,
          "proposed_records":a[cid]["proposed_records"],"variants":[],"domain_owner_signoff":"pending","pack_support":"unverified"}
    for x in variants:
        if x in legacy:
            task["variants"].append(legacy[x]["question"]+" Earlier evidence requirement: "+" ".join(legacy[x]["required_evidence"]))
        else:
            r=caps[x]
            task["variants"].append(r["task"]+" Proposed records: "+r["ontology"])
    catalogue.append(task)
assert len(catalogue)==len({x["task_id"] for x in catalogue})
assert sorted(x for t in catalogue for x in t["source_ids"])==sorted(items)
assert sorted(x for t in catalogue for x in t["legacy_ids"])==sorted(legacy)
write("catalogue.json",catalogue)
overview=["# Business areas, capabilities and their proposed ontology",""]
layers=[]
for domain,areas in hierarchy.items():
    owner,families,seam=boundaries[domain]
    opening=["# "+domain,"","**Accountable domain:** "+owner,"","**Proposed ontology families:** "+families,"",seam,""]
    lines=opening.copy(); overview+=["#"+opening[0],*opening[1:]]
    for area,cs in areas.items():
        sources=list(dict.fromkeys(v["source"] for v in cs.values()))
        scope=", ".join(v["title"] for v in cs.values())
        section=["### "+area,"","**Included work:** "+scope,"","**Accountable roles and proposed sources:**",
                 *["- "+s for s in sources],"","**Adjacent ownership boundary:** "+seam,""]
        layers.append(dict(domain=domain,area=area,owners=sorted({c["owner"] for c in cs.values()}),sources=sources,in_scope=scope,boundary=seam,capabilities=list(cs)))
        lines+=section;overview+=section
        for cid,c in cs.items():
            line="**"+c["title"]+"** — "+c["proposed_records"]
            overview.append("- "+line);lines+=["#### "+c["title"],"",line,"","Candidate accountable role: "+c["owner"],""]
            subset=[t for t in catalogue if t["capability_id"]=="CAP-"+cid]
            if len(subset)==1:lines.append("Single-task capability; further task discrimination is untested.\n")
            for t in subset:
                lines.append("- **"+t["task_id"]+"** · "+t["title"])
                lines.extend("  - "+v for v in t["variants"])
            lines.append("")
        overview.append("")
    (ROOT/"domains"/(domain.lower().replace(" ","-")+".md")).write_text("\n".join(lines).rstrip()+"\n")
(ROOT/"top-down.md").write_text("\n".join(overview).rstrip()+"\n")
write("subdomains.json",layers)
print(len(hierarchy),"domains;",len(layers),"areas;",sum(len(c) for a in hierarchy.values() for c in a.values()),"capabilities;",len(catalogue),"jobs")
