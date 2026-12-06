"""Link the revised business leaves to proposed evidence and strictly scoped experiment routes."""
import csv
import json

from build_job_matrix import build
from revised_tree import revised_jobs
from route_runtime import route_observations
from verify_catalogue import ROOT


def assemble():
    ground = {r["id"]: r for r in build()}
    leaves = revised_jobs()
    amendments = json.loads((ROOT / "reviews/neon-amendments.json").read_text())
    additions = {r["id"]: r for r in amendments["additions"]}
    with (ROOT / "split-evidence.tsv").open() as f:
        splits = {r["id"]:r for r in csv.DictReader(f,delimiter="\t")}
    with (ROOT / "split-questions.tsv").open() as f:
        split_questions = {r["id"]: r["question"] for r in csv.DictReader(f, delimiter="\t")}
    assert split_questions.keys() == splits.keys()
    addition_evidence = json.loads((ROOT / "addition-evidence.json").read_text())
    assert addition_evidence.keys() == additions.keys()
    routes = json.loads((ROOT / "declared-routes.json").read_text())
    manifest = json.loads((ROOT.parent / "eight-domain/manifest.json").read_text())
    reviewed_links = {
        "FIN-AP-14": [], "PRC-PO-13": ["procure:approval"], "HR-EMP-14": [],
        "SEC-ACC-14": [], "SUP-TKT-13": [], "INC-OPS-13": [], "SLS-DL-13": [], "SWD-REL-13": [],
        "PRC-PO-02b": ["procure:approval"], "PRC-PO-11a": ["procure:approval"],
        "SUP-TKT-06a": ["support:escalation"], "SLS-DL-09a": ["sales:commitment_delivery"],
        "SWD-REL-05a": ["pdlc:trace"], "SWD-REL-05b": ["pdlc:preflight", "pdlc:completeness"],
    }
    # A shared record or a similar edge label cannot establish this job's evidence.
    reviewed_links.update({
        "SWD-REL-04": ["pdlc:completeness"], "SWD-REL-10": [],
        "SUP-TKT-04": [], "SLS-DL-04": [], "SEC-ACC-01": [], "SEC-ACC-02": [],
        "SEC-ACC-12": [], "PRC-PO-02b": [], "INC-OPS-12": [], "SWD-REL-05a": [],
    })
    observed = route_observations()
    result = []
    for key, leaf in sorted(leaves.items()):
        row = dict(leaf)
        final_addition = key not in ground and key not in additions and key not in splits
        if final_addition:
            assert row["required_evidence"] and row["pack_assessment"]
        elif key in splits:
            patch = splits[key]
            row.update(coverage=patch["coverage"], required_evidence=leaf["evidence_needed"],
                       pack_assessment=patch["available_or_required_difference"],
                       forbidden_evidence=patch["forbidden_evidence"])
            row["question"] = split_questions[key]
        elif key in additions:
            add = additions[key]
            row.update(coverage="whole-job gap",required_evidence=add["required_evidence"],
                       available_evidence=addition_evidence[key][0],pack_assessment=addition_evidence[key][1],
                       forbidden_evidence=addition_evidence[key][2],
                       exclusions=add["exclusions"])
        else:
            proposal = ground[key]
            coverage = {"declared": "declared subtask; whole job unverified",
                        "direct": "direct lookup proposed; whole job unverified"}.get(proposal["disposition"], proposal["disposition"])
            row.update(coverage=coverage,required_evidence=proposal["required_evidence"],
                       starting_record=proposal["starting_record"],pack_assessment=proposal["limitations"],
                       forbidden_evidence=proposal["forbidden_evidence"])
        pack = row["pack"]
        row["pack_version"] = manifest["pack_versions"][pack]
        row["pack_sha256"] = manifest["file_sha256"][pack + ".pack.yaml"]
        row["partial_routes"] = reviewed_links.get(key, [] if final_addition or key in splits or key in additions
                                                   else ground[key]["declared_subtasks"])
        assert all(route in routes for route in row["partial_routes"])
        if row["coverage"] == "declared subtask; whole job unverified" and not row["partial_routes"]:
            row["coverage"] = "partial record evidence; no validated task binding"
        row["route_receipts"] = {route: observed[route] for route in row["partial_routes"]}
        if key == "HR-EMP-01":
            row.update(required_evidence="An authoritative classification for the exact employee and effective date.",
                       pack_assessment="The Employee record has employment status and effective date; worker classification is missing.",
                       forbidden_evidence="Treating active status as proof of full-time or contractor classification.")
        if key == "INC-OPS-04":
            row.update(starting_record="R01Incident(scope, incident_key)",
                       required_evidence="A source for each mitigation option and the recorded action taken.",
                       pack_assessment="Incident narrative can mention actions. The pack lacks a structured mitigation-options log.",
                       forbidden_evidence="A linked release alone does not establish the options considered or the action taken.")
        row["whole_job_hosted_verification"] = "unverified"
        row["runtime_default"] = "discovery only; no automatic route activation"
        row["review_decisions"] = [decision["id"] for decision in amendments["dispositions"]
                                   if key in decision["target_ids"] or row.get("parent") in decision["target_ids"]]
        if key in {"HR-EMP-06", "HR-EMP-09a", "HR-EMP-10"}:
            row["restricted_evidence"] = {
                "HR-EMP-06": "Exclude the cause or private details of involuntary termination.",
                "HR-EMP-09a": "Exclude medical reasons for leave.",
                "HR-EMP-10": "Exclude sensitive work-authorization documents.",
            }[key]
        if key == "SEC-ACC-13":
            row["cross_domain_dependency"] = "Requires authorized, precise HR termination time and linked grant revocation; a date alone cannot establish a sub-day SLA."
        row["provenance"] = "Synthetic domain discovery and review"
        row["owner_validation"] = "pending"
        # Keep discovery wording while separating whole-job disposition from partial evidence.
        row["discovery_coverage"] = row["coverage"]
        row["coverage"] = {"direct": "direct record lookup", "clarify": "clarification"}.get(row["coverage"], "unsupported")
        if row["discovery_coverage"] == "handoff":
            row["handoff_status"] = "Destination authority, access and ability to answer require verification."
        row["required_evidence"] = (row["required_evidence"] if isinstance(row["required_evidence"], list)
                                    else [row["required_evidence"]])
        row.setdefault("starting_record", None)
        row["consumer_pack"] = pack
        row["bundle_digest"] = manifest["bundle"]
        if key == "SWD-REL-13":
            row["pack_assessment"] = "The Deployment type lacks a deployer actor. Service, release and deployment evidence cannot establish who deployed it."
        if key == "INC-OPS-02":
            row["entry_variants"] = [
                {"start": "R01Incident(scope, incident_key)", "partial_route": "incops:deployment_history",
                 "limit": "Only the explicitly associated deployment."},
                {"start": "Component by service", "status": "proposed; no hosted check for a complete 24-hour history"},
            ]
        row["business_owner_candidate"] = {
            "HR-EMP-02b": "Finance budget owner", "HR-EMP-09b": "Procurement delegation owner",
            "SEC-ACC-04b": "Incident Operations owner", "SLS-DL-09b": "Incident Operations owner",
            "SLS-DL-09c": "Support escalation owner", "SUP-TKT-14": "Contract administration; confirm with tenant",
        }.get(key, pack)
        row["caller_scope"] = "Tenant-bound authorized caller; cross-pack evidence requires separate permission for the relationship, target and citation."
        if key == "SLS-DL-09c":
            row["related_job"] = "SUP-TKT-07"
            row["handoff_status"] = "Sales entry into the same Support-owned escalation question. Target coverage is unsupported."
        result.append(row)
    assert len(result) == 132
    return result


if __name__ == "__main__":
    print(json.dumps(assemble(), indent=2, ensure_ascii=False))
