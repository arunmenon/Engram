"""Link the revised business leaves to proposed evidence and strictly scoped experiment routes."""
import csv
import json

from build_job_matrix import build
from revised_tree import revised_jobs
from verify_catalogue import ROOT


def assemble():
    ground = {r["id"]: r for r in build()}
    leaves = revised_jobs()
    amendments = json.loads((ROOT / "reviews/neon-amendments.json").read_text())
    additions = {r["id"]: r for r in amendments["additions"]}
    with (ROOT / "split-evidence.tsv").open() as f:
        splits = {r["id"]:r for r in csv.DictReader(f,delimiter="\t")}
    result = []
    for key, leaf in sorted(leaves.items()):
        row = dict(leaf)
        if key in splits:
            patch = splits[key]
            row.update(coverage=patch["coverage"], required_evidence=leaf["evidence_needed"],
                       pack_assessment=patch["available_or_required_difference"],
                       forbidden_evidence=patch["forbidden_evidence"])
            row.pop("question", None)  # Parent wording is compound; never grade a child on its siblings.
        elif key in additions:
            add = additions[key]
            row.update(coverage="whole-job gap",required_evidence=add["required_evidence"],
                       pack_assessment="See the keyed evidence and exclusions in owner-review-additions.md.",
                       exclusions=add["exclusions"])
        else:
            proposal = ground[key]
            row.update(coverage=proposal["disposition"],required_evidence=proposal["required_evidence"],
                       starting_record=proposal["starting_record"],pack_assessment=proposal["limitations"],
                       forbidden_evidence=proposal["forbidden_evidence"])
        row["owner_validation"] = "pending"
        result.append(row)
    assert len(result) == 128
    return result


if __name__ == "__main__":
    print(json.dumps(assemble(), indent=2, ensure_ascii=False))
