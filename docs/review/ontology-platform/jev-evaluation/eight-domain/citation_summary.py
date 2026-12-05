"""Aggregate hosted discovery by evidence scope and count failed requests explicitly."""
from collections import Counter


def summarize(discovery, proposals):
    expected = {row["family_id"]: row for row in proposals}
    if len(expected) != len(proposals) or sorted(row["id"] for row in discovery) != sorted(expected):
        raise ValueError("Discovery must cover every unique proposed family exactly once")
    counts = Counter()
    for row in discovery:
        if row["status"] != 200:
            counts["request_failed"] += 1
            continue
        required, forbidden, citations = (set(row[k]) for k in ("required", "forbidden", "citations"))
        hits = citations & forbidden
        if hits:
            counts["families_with_forbidden_citations"] += 1
        if not required:
            counts["without_positive_citation_requirement"] += 1
            continue
        counts["with_positive_citation_requirement"] += 1
        if required <= citations and not hits:
            counts["all_required_and_zero_forbidden"] += 1
            counts["covered_" + expected[row["id"]]["evidence_scope"]] += 1
        elif required & citations:
            counts["some_required_or_forbidden_present"] += 1
        else:
            counts["zero_required_returned"] += 1
    return dict(counts)
