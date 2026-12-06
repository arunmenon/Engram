"""Attach reviewed evidence to the complete Wave One tree without promoting unverified tasks."""
import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PLATFORM = HERE.parent
LEGACY = PLATFORM / "jev-evaluation/onboarding-taxonomy"
DOMAINS = {"Finance": "finance", "Procurement": "procure", "Human Resources": "hr",
           "Security": "security", "Incident Operations": "incops", "Customer Support": "support",
           "Sales": "sales", "Software Delivery": "pdlc"}


# Each of these exact legacy questions has a usable fragment described in its
# pack assessment. A record with a similar name alone does not qualify.
PARTIAL_PRIOR = set("""
FIN-AP-04 FIN-AP-12a HR-EMP-06 HR-EMP-12 INC-OPS-01 INC-OPS-02 INC-OPS-04
INC-OPS-06b INC-OPS-10 INC-OPS-12 PRC-PO-02a PRC-PO-02b PRC-PO-11a
PRC-PO-11c PRC-PO-13 PRC-PO-14 SEC-ACC-01 SEC-ACC-02 SEC-ACC-04a
SEC-ACC-07 SEC-ACC-11b SEC-ACC-12 SEC-ACC-13 SLS-DL-01 SLS-DL-04
SLS-DL-06 SLS-DL-09a SLS-DL-12a SUP-TKT-01 SUP-TKT-06a SUP-TKT-11
SWD-REL-01 SWD-REL-05a SWD-REL-05b SWD-REL-13
""".split())


def load(path):
    return json.loads(path.read_text())


def main():
    tasks = load(PLATFORM / "taxonomy-v2-wave-one/catalogue.json")
    prior = {r["id"]: r for r in load(LEGACY / "catalogue.json")}
    routes = load(LEGACY / "declared-routes.json")
    index = load(HERE / "pack-index.json")
    definitions = {r["pack"]["name"]: r for r in index["definitions"].values()}
    with (HERE / "expanded-assessments.tsv").open() as stream:
        expanded = {r["task"]: r for r in csv.DictReader(stream, delimiter="\t")}
    rows = []
    for task in tasks:
        pack = DOMAINS[task["domain"]]
        row = {"task": task["task_id"], "tree": [task["domain"], task["subdomain"],
               task["capability_id"], task["title"]], "ontology": pack,
               "pinned_source": definitions[pack]["source"], "proposed_concepts": task["proposed_records"],
               "prior_checks": [], "verification": "pending expanded-task assessment"}
        for old_id in task["legacy_ids"]:
            old = prior[old_id]
            check = {key: old.get(key) for key in ("id", "question", "starting_record", "caller_scope",
                     "coverage", "required_evidence", "forbidden_evidence", "pack_assessment", "direct_binding")}
            check["narrower_routes"] = {key: routes[key] for key in old["partial_routes"]}
            row["prior_checks"].append(check)
            if old_id == task["task_id"]:
                if old["coverage"] == "direct record lookup":
                    verdict = "supported"
                elif old_id in PARTIAL_PRIOR or check["narrower_routes"]:
                    verdict = "partial"
                else:
                    verdict = "unavailable"
                row["verification"] = verdict
                row["verified_scope"] = "Exact prior question, pinned schema and projection"
                row["remaining_condition"] = old["pack_assessment"]
        if task["task_id"] in expanded:
            assessment = expanded[task["task_id"]]
            row.update(verification=assessment["status"], starting_identifier=assessment["start"],
                       remaining_condition=assessment["evidence_or_gap"])
        rows.append(row)
    assert len(rows) == len({r["task"] for r in rows}) == len(tasks)
    (HERE / "ontology-bindings-v2.json").write_text(json.dumps(
        {"schema_version": 2, "scope": "Wave Two working bindings", "tasks": rows}, indent=2) + "\n")


if __name__ == "__main__":
    main()
