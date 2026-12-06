"""Count executable routes, citation completeness and forbidden evidence separately."""
from collections import Counter, defaultdict


def summarize_routed(rows, selected):
    expected = {(family, provider) for family in selected for provider in ("engram", "jev", "openai")}
    seen = set()
    by_provider = defaultdict(Counter)
    for row in rows:
        key = row["family"], row["provider"]
        if key in seen or key not in expected:
            raise ValueError("Duplicate or unscheduled routed observation")
        seen.add(key)
        counts = by_provider[row["provider"]]
        counts["scheduled"] += 1
        counts[row["operation"]] += 1
        if row["request"] is None:
            continue
        counts["requests_executed"] += 1
        if row["status"] != 200:
            counts["http_failure"] += 1
            continue
        required, forbidden, returned = (set(row[k]) for k in ("required", "forbidden", "citations"))
        if set(row["missing"]) != required-returned or set(row["forbidden_hits"]) != forbidden & returned:
            raise ValueError("Citation receipt does not reconcile")
        counts["http_success"] += 1
        counts["truncated"] += bool(row.get("truncated"))
        counts["any_forbidden"] += bool(forbidden & returned)
        if required:
            counts["positive_executed_successfully"] += 1
            counts["all_required_zero_forbidden"] += required <= returned and not forbidden & returned
        else:
            counts["no_positive_requirement"] += 1
    if seen != expected:
        raise ValueError("Incomplete routed sample")
    return {p: dict(c) for p,c in by_provider.items()}
