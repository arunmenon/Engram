"""Join the discovery tree to pinned files, source systems and task-level findings."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ONE = HERE.parent / "taxonomy-v2-wave-one"


def read(path):
    return json.loads(path.read_text())


def main():
    areas = {(r["domain"], r["area"]): r for r in read(ONE / "subdomains.json")}
    boundaries = read(ONE / "domain-boundaries.json")
    domains = {}
    for task in read(HERE / "ontology-bindings-v2.json")["tasks"]:
        name, area, capability, title = task["tree"]
        domain = domains.setdefault(name, {
            "ontology": task["ontology"], "pinned_file": task["pinned_source"],
            "ownership_boundary": boundaries[name][-1], "subdomains": {}})
        source = areas[(name, area)]
        branch = domain["subdomains"].setdefault(area, {
            "proposed_business_sources": source["sources"], "capabilities": {}})
        cap = branch["capabilities"].setdefault(capability, {"proposed_records": [], "lookups": []})
        branch["contributing_ontologies"] = sorted(set(branch.get("contributing_ontologies", []))
                                                  | set(task["contributing_ontologies"]))
        cap["verified_graph_elements"] = sorted(set(cap.get("verified_graph_elements", []))
                                                | {ref for path in task.get("lookups", [])
                                                   for ref in path["element_refs"]})
        if task["proposed_concepts"] not in cap["proposed_records"]:
            cap["proposed_records"].append(task["proposed_concepts"])
        cap["lookups"].append({"task_id": task["task"], "activity": title,
                               "pinned_pack_assessment": task["verification"]})
    (HERE / "hierarchy.json").write_text(json.dumps(domains, indent=2) + "\n")
    caps = [cap for dom in domains.values() for sub in dom["subdomains"].values()
            for cap in sub["capabilities"].values()]
    print(len(domains), "ontologies,", len(caps), "capabilities,",
          sum(len(cap["lookups"]) for cap in caps), "task references")


if __name__ == "__main__":
    main()
