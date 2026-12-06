"""Attach reviewed evidence to the complete Wave One tree without promoting unverified tasks."""
from lookup_paths import lookup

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


# A contextual record cannot establish a required historical measurement,
# population, or decision. Preserve the original assessment as a review trail.
CONTEXT_ONLY = {
    "TASK-F2.4.1": "Original order details supply no revised terms or change-order record.",
    "TASK-F8.1.3": "The defect description cannot establish prioritization, and the ticket writer does not set priority.",
    "TASK-F8.3.3": "Deployment context cannot establish either rollback safety or a forward fix.",
    "TASK-N1.2.3": "Settlement date does not establish accounting recognition or cutoff.",
    "TASK-N8.2.3": "Ordinary review evidence cannot identify an emergency bypass or a required post-deployment audit.",
    "PRC-PO-02a": "An observed signer supplies no required role or authority threshold.",
    "PRC-PO-11c": "Supplier and issuance date supply no historical unit price.",
    "SWD-REL-04": "A work item is insufficient to establish any actual blocking dependency.",
    "SWD-REL-07": "The records do not distinguish a hotfix bypass from an ordinary change.",
    "SWD-REL-13": "No verified service-start path enumerates deployments within the requested window.",
    "TASK-C02": "A current invoice's amount and settlement date cannot establish outstanding balances at period close.",
    "TASK-C14": "Session handoff metadata supplies neither acceptance nor open business milestones; R01Handoff is not a declared Sales seed.",
    "TASK-F5.3.1": "Incident escalation is a different operation from routing a defect to engineering.",
    "TASK-N5.1.3": "A ticket-to-incident edge cannot establish executive bridge activation or participation.",
    "TASK-N5.2.3": "Individual ticket summaries lack comparable quarter populations or a classified contact driver.",
    "TASK-F7.2.2": "Current deal stage is insufficient to establish any week-on-week forecast movement.",
    "HR-EMP-12": "The effective date alone cannot show that entry was late.",
    "SEC-ACC-13": "One grant snapshot provides neither a covered audit population nor historical compliance.",
    "INC-OPS-01": "One identified incident cannot establish which incidents are currently active across the population.",
    "FIN-AP-12a": "The current invoice amount does not establish its balance at a previous cutoff.",
    "TASK-F5.1.1": "The ticket has no assigned priority or applicable priority rule.",
    "TASK-F5.1.2": "A ticket summary provides neither a verified match to a known issue nor an approved resolution.",
    "TASK-F3.2.1": "Employment status alone cannot establish an onboarding start or the provisioning action required.",
    "TASK-F6.2.3": "An incident region cannot establish whether failover is warranted.",
    "TASK-N8.3.2": "An observed deployment cannot establish a rollback trigger, outcome, or schema compatibility.",
    "TASK-N8.4.3": "An individual deployment supplies no vulnerable-image lineage or patch evidence.",
}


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
    with (HERE / "reviewed-fragments.tsv").open() as stream:
        fragments = list(csv.DictReader(stream, delimiter="\t"))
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
        if task["task_id"] == "PRC-PO-14":
            approval = lookup(definitions, "procure", "Approval", ["po_id", "approved_on"], "APPROVED_BY")
            approval.update(answerable="Which employee signed this approval and on what recorded date?",
                            time_meaning="approved_on is the source approval date; no policy validity interval",
                            authority="unavailable")
            order = lookup(definitions, "procure", "PurchaseOrder", ["issued_on"])
            order.update(answerable="When was this order issued?", authority="unavailable",
                         time_meaning="issued_on is an order date",
                         missing_step="No declared order-to-approval edge or po_id join route")
            row["lookups"] = [approval, order]
        if task["task_id"] in CONTEXT_ONLY:
            row["verification"] = "unavailable"
            row["decision_basis"] = CONTEXT_ONLY[task["task_id"]]
        for check in row["prior_checks"]:
            direct = check.get("direct_binding")
            if direct:
                path = lookup(definitions, pack, direct["record_type"], direct["fields"])
                path.update(answerable=check["question"], time_meaning=direct["time_meaning"])
                row.setdefault("lookups", []).append(path)
        for fragment in fragments:
            if task["task_id"] in fragment["ids"].split():
                path = lookup(definitions, fragment["pack"], fragment["node"],
                              fragment["fields"].split(",") if fragment["fields"] else [],
                              fragment["edge"] or None)
                path.update(answerable=fragment["answerable"], time_meaning=fragment["time"],
                            forbidden_inference=fragment["near_miss"])
                row.setdefault("lookups", []).append(path)
        refs = {ref for path in row.get("lookups", []) for ref in path["element_refs"]}
        row["contributing_ontologies"] = sorted({ref.split("/")[0] for ref in refs})
        row["protected_cross_pack_elements"] = sorted(ref for ref in refs if ref.split("/")[0] != pack)
        rows.append(row)
    assert len(rows) == len({r["task"] for r in rows}) == len(tasks)
    (HERE / "ontology-bindings-v2.json").write_text(json.dumps(
        {"schema_version": 2, "scope": "Wave Two working bindings", "tasks": rows}, indent=2) + "\n")


if __name__ == "__main__":
    main()
