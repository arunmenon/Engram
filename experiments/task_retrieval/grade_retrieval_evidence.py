"""Score ranked evidence against a frozen retrieval answer key."""

import argparse
import json
from math import log2
from pathlib import Path
from statistics import mean

CUTOFF = 5


def dcg(grades):
    return sum((2**grade - 1) / log2(rank + 2) for rank, grade in enumerate(grades))


def grade_question(key, response):
    ranked = list(dict.fromkeys(response["ranked_evidence_ids"]))
    top = ranked[:CUTOFF]
    grades = key["relevance"]
    groups = [set(group) for group in key["required_evidence_groups"]]
    if any(not group or any(grades.get(evidence) != 2 for evidence in group) for group in groups):
        raise ValueError("Required evidence groups must name one or more direct sources")
    if any(type(grade) is not int or grade not in {0, 1, 2} for grade in grades.values()):
        raise ValueError("Invalid frozen relevance grade")
    if any(
        evidence in grades and grades[evidence] > 0 for evidence in key["forbidden_evidence_ids"]
    ):
        raise ValueError("Forbidden evidence cannot earn relevance credit")
    top_ids = set(top)
    proven = sum(bool(top_ids & group) for group in groups)
    citations = set(response["citation_ids"])
    unauthorized = set(response["unauthorized_evidence_ids"])
    unexpected_citations = sorted(
        evidence for evidence in citations if grades.get(evidence, 0) == 0
    )
    ideal = dcg(sorted(grades.values(), reverse=True)[:CUTOFF])
    answerable = key["expected_outcome"] == "answer"
    if answerable and (not ideal or not groups):
        raise ValueError("Answerable questions require graded direct evidence")
    score = dcg(grades.get(evidence, 0) for evidence in top) / ideal if answerable else None
    return {
        "ndcg_at_5": score,
        "required_evidence_recall_at_5": proven / len(groups) if groups else None,
        "all_required_evidence_at_5": proven == len(groups) if groups else None,
        "outcome_matches": response["outcome"] == key["expected_outcome"],
        "unexpected_citations": unexpected_citations,
        "forbidden_returns": sorted((set(ranked) | citations) & set(key["forbidden_evidence_ids"])),
        "unauthorized_returns": sorted(unauthorized),
    }


def summarize(results):
    fields = (
        "ndcg_at_5",
        "required_evidence_recall_at_5",
        "all_required_evidence_at_5",
        "outcome_matches",
    )
    counts = {"questions": len(results)}
    for field in fields:
        values = [row[field] for row in results if row[field] is not None]
        counts[field] = mean(values) if values else None
        counts[f"{field}_scored"] = len(values)
    for field in ("unexpected_citations", "forbidden_returns", "unauthorized_returns"):
        counts[f"questions_with_{field}"] = sum(bool(row[field]) for row in results)
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "key", type=Path, help="Frozen JSON mapping of question IDs to evidence keys"
    )
    parser.add_argument(
        "response", type=Path, help="JSON mapping of the same question IDs to ranked evidence"
    )
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    keys = json.loads(args.key.read_text())
    responses = json.loads(args.response.read_text())
    if keys.keys() != responses.keys():
        parser.error("The response must cover exactly the frozen questions")
    details = {key: grade_question(expected, responses[key]) for key, expected in keys.items()}
    groups = {"all": summarize(list(details.values()))}
    for slice_name in {expected["ontology_scope"] for expected in keys.values()}:
        groups[slice_name] = summarize(
            [detail for key, detail in details.items() if keys[key]["ontology_scope"] == slice_name]
        )
    args.out.write_text(json.dumps({"summary": groups, "per_question": details}, indent=2) + "\n")


if __name__ == "__main__":
    main()
