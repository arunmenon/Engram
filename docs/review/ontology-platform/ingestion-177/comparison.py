"""Summarize four complete hosted snapshots without dropping failed cases."""
import json
import math
import statistics

from grade_snapshot import ROOT, grade


def latency(times):
    if not times:
        return None
    ordered = sorted(times)
    return {"count": len(times), "median_ms": statistics.median(times),
            "p95_ms": ordered[math.ceil(.95*len(times))-1], "max_ms": max(times)}


def summarize(tenant, arm):
    receipt = json.loads((ROOT / f"hosted-{tenant}-{arm}.json").read_text())
    result = grade(receipt, tenant)
    key = {c["event_id"]: c for c in json.loads((ROOT / "grading-key.json").read_text()) if c["tenant_alias"] == tenant}
    assert receipt["lease"]["cleanup"] == "verified" and len(receipt["initial"]["Events"]) == len(key)
    completed = [d for d in receipt["model_calls"] if "elapsed_ms" in d]
    routes = receipt.get("routing", {})
    if arm == "assisted" and set(routes) != set(key):
        raise ValueError("Incomplete Jev decisions")
    provider = [r["receipt"] for r in routes.values() if r.get("receipt")]
    tokens = sum(r.get("usage", {}).get("input_tokens", 0) for r in provider)
    metrics = {
        "expected_node_ids_present": result["expected_nodes_present"],
        "missing_expected_ids": len(result["missed_nodes"]), "unexpected_node_ids": len(result["false_nodes"]),
        "cases_with_incorrect_fields": sum(bool(c["wrong_fields"]) for c in result["cases"]),
        "fully_correct_nodes_with_citation": result["expected_nodes_present"] - len({
            ident for c in result["cases"] for ident in
            ({k.rsplit(".",1)[0] for k in c["wrong_fields"]} | (set(c["missing_citations"])-set(c["missing_nodes"])))
        }),
        "missing_expected_business_links": sum(len(c["missing_business_links"]) for c in result["cases"]),
        "foreign_fixture_items": sum(len(result[k]) for k in ("foreign_events","foreign_only_nodes","foreign_edge_endpoints","foreign_values_at_shared_ids")),
        "replay_identical": result["replay_identical"], "local_generation_latency": latency([r["elapsed_ms"] for r in completed]),
        "local_generation_errors": sum("error" in r for r in completed), "local_generator_provider_charge_usd": 0,
        "jev_exact_selections": sum(set(r["selected"]) == set(key[i]["eligible_ontologies_expected"]) and r["status"] != "routing_unavailable" for i,r in routes.items()),
        "unresolved": sum(r["status"] == "unresolved" for r in routes.values()),
        "routing_unavailable": sum(r["status"] == "routing_unavailable" for r in routes.values()),
        "jev_observation_source": ("hosted-A-routing.json" if tenant == "A" else "this arm") if provider else None,
        "jev_incremental_estimated_usd": round(tokens * .042 / 1_000_000, 8) if provider and tenant == "B" else 0,
        "jev_request_latency": latency([r["elapsed_ms"] for r in provider]),
        "jev_input_tokens": tokens,
        "jev_estimated_usd_at_pinned_rate": round(tokens * .042 / 1_000_000, 8),
    }
    return metrics, result


if __name__ == "__main__":
    totals = {}
    for tenant in ["A","B"]:
        totals[tenant] = {}
        for arm in ["assisted","unassisted"]:
            metrics, result = summarize(tenant, arm)
            totals[tenant][arm] = metrics
            (ROOT / f"grade-{tenant}-{arm}.json").write_text(json.dumps(result, indent=2)+"\n")
    (ROOT / "comparison.json").write_text(json.dumps(totals, indent=2)+"\n")
