"""Render candidate business trees and retain the competing source evidence at each leaf."""
import json
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
def read(name):
    return json.loads((ROOT / name).read_text())

items = read("discovery-items.json")
by_id = {r["id"]: r for r in items}
placements = read("discovery-capability-decisions.json")
legacy_placements = read("legacy-capability-decisions.json")
legacy = read("../jev-evaluation/onboarding-taxonomy/catalogue.json")
# Two prompts belong to one job when the same business decision uses the same evidence.
equivalent = {
    "N1.1.3":"F1.2.4", "N2.2.3":"F2.1.3", "N2.3.2":"F2.3.3", "N2.3.3":"F2.2.3",
    "N3.2.1":"F3.2.1", "N3.2.3":"F3.2.3", "N3.4.2":"F3.4.3",
    "N4.1.2":"F4.1.2", "N4.3.1":"F4.2.1", "N4.4.2":"F4.4.3", "N4.4.3":"F4.4.4",
    "N5.2.1":"F5.3.1", "N7.1.3":"F7.1.3", "N7.2.3":"F7.3.3", "N7.3.1":"F7.4.2",
    "N8.3.3":"F8.3.5",
}
legacy_aliases = {"F2.2.1":"FIN-AP-10","F4.1.3":"SEC-ACC-07","F6.2.2":"INC-OPS-02",
                  "F6.4.2":"INC-OPS-08","F7.3.4":"SLS-DL-04","F8.3.1":"SWD-REL-10"}
domains = list(dict.fromkeys(r["domain"] for r in items))
tree = {d: defaultdict(lambda: defaultdict(list)) for d in domains}
groups = defaultdict(list)
for row in items:
    key = equivalent.get(row["id"], row["id"])
    groups[legacy_aliases.get(key,key)].append(row)
for row in legacy:
    groups[row["id"]].append(row)
assert len(legacy)==len(legacy_placements)==132
assert len(items)==len(by_id)==194
assert set(placements)=={key for key in by_id if key.startswith("N")}
def capability(key):
    dest=placements.get(key)
    cap=by_id[dest["capability_id"] if dest else key]
    return cap["domain"], dest["subdomain"] if dest else cap["subdomain"], cap
for task, variants in groups.items():
    domain,sub,cap=capability(legacy_placements.get(task,task))
    tree[domain][sub][cap["id"]].append((task,variants))
out=ROOT/"domains";out.mkdir(exist_ok=True)
for domain,areas in tree.items():
    dnum=domains.index(domain)+1
    owners=[]
    for author in ("fable","neon"):
        raw=(ROOT/"discovery"/(author+".md")).read_text()
        section=raw.split("## "+str(dnum)+". "+domain,1)[1].split("###",1)[0]
        owners.append(section.strip())
    lines=["# "+domain,"","Proposed records and relationships. Tenant-pack verification belongs to Wave 2.","",*owners,""]
    owner, families, seam = read("domain-boundaries.json")[domain]
    lines[2:2] = ["**Candidate business owner:** "+owner, "", "**Proposed ontology families:** "+families, "", seam, ""]
    for sub,caps in areas.items():
        lines.extend(["## "+sub,""])
        for cap_id,jobs in caps.items():
            cap=by_id[cap_id]
            lines.extend(["### "+cap["capability"],"",cap["source_system"],"",
                          "**Proposed records and links** — "+cap["ontology"],""])
            for task,variants in jobs:
                for i,v in enumerate(variants):
                    if "task" in v:
                        name=re.split(r'\s*\[|\s*\(\*Facts',v["task"])[0].strip()
                        evidence=v["task"][len(name):].strip()
                        source="neon" if v["id"].startswith("N") else "fable"
                        ref=f"[{v['id']}](../discovery/{source}.md#L{v['source_line']})"
                        lines.append(f"- **{task}** · {name}. {ref}" if not i else f"  - Same job, additional example: {name}. {ref}")
                        lines.append("  - "+evidence)
                        if cap["ontology"]!=v["ontology"]:lines.append("  - Additional proposed evidence: "+v["ontology"])
                    else:
                        lines.extend([f"- **{task}** · {v['question']} (preserved legacy wording).",
                                      "  - Required evidence: "+" ".join(v["required_evidence"])])
            lines.append("")
    (out/(domain.lower().replace(" ","-")+".md")).write_text("\n".join(lines)+"\n")
print(len(tree),"domains;",sum(len(v) for v in tree.values()),"sub-domains;",
      sum(len(c) for v in tree.values() for c in v.values()),"capabilities;",len(groups),"candidate jobs")

# Persist the reconciled graph so consumers need not scrape Markdown.
catalogue = []
source_ids = []
legacy_ids = []
for domain, areas in tree.items():
    for sub, capabilities in areas.items():
        for cap_id, jobs in capabilities.items():
            cap = by_id[cap_id]
            for task, variants in jobs:
                discovered = [v for v in variants if "task" in v]
                old = [v for v in variants if "task" not in v]
                ids = [v["id"] for v in discovered]
                source_ids.extend(ids)
                legacy_ids.extend(v["id"] for v in old)
                label = (old[0]["title"] if old else
                         re.split(r'\s*\[|\s*\(\*Facts', discovered[0]["task"])[0].strip())
                catalogue.append(dict(task_id=task,domain=domain,subdomain=sub,capability_id=cap_id,
                                      capability=cap["capability"],title=label,source_ids=ids,
                                      legacy_ids=[v["id"] for v in old],proposed_records=cap["ontology"],
                                      evidence_variants=[v["task"] for v in discovered],
                                      legacy_evidence=[v["required_evidence"] for v in old],
                                      owner_status="candidate",pack_binding_status="proposed; verify in Wave 2"))
assert len(catalogue) == len({r["task_id"] for r in catalogue})
assert sorted(source_ids) == sorted(by_id)
assert sorted(legacy_ids) == sorted(legacy_placements)
(ROOT/"catalogue.json").write_text(json.dumps(catalogue,indent=2,ensure_ascii=False)+"\n")

overview = ["# Read the proposed ontology from the top down", "",
            "Each domain lists its business areas and proposed sources. Capabilities underneath identify the records and relationships a search would need. Open the full domain view to inspect task-level examples and competing source evidence.", ""]
for domain, areas in tree.items():
    owner, families, seam = read("domain-boundaries.json")[domain]
    overview.extend(["## "+domain, "", "**Business owner:** "+owner+". **Ontology families:** "+families+".", "", seam, "",
                     "[Inspect the tasks](domains/"+domain.lower().replace(" ","-")+".md)", ""])
    for sub, caps in areas.items():
        distinct_sources = dict.fromkeys(by_id[k]["source_system"] for k in caps)
        overview.extend(["### "+sub, "", *distinct_sources, ""])
        for cap_id in caps:
            cap=by_id[cap_id]
            overview.append("- **"+cap["capability"]+"** — "+cap["ontology"])
        overview.append("")
(ROOT/"top-down.md").write_text("\n".join(overview).rstrip()+"\n")
