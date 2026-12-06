"""Associate exact hosted observations with declarations by pack AND edge."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RECEIPTS = ["hosted-controls.json", "hosted-reworded-only.json",
            "hosted-distractors-only.json", "hosted-near-miss.json"]


def route_observations():
    routes = json.loads((ROOT / "declared-routes.json").read_text())
    outputs = {route: {} for route in routes}
    binding = {(route.split(":")[0], spec["edge"]): route for route, spec in routes.items() if "edge" in spec}
    for filename in RECEIPTS:
        run = json.loads((ROOT / filename).read_text())
        assert run["cleanup"] == "verified"
        for item in run["results"]:
            route = binding[item["pack"], item["expected_edge"]]
            assert filename not in outputs[route]
            outputs[route][filename] = {"passed": item["passed"], "missing": item["missing"],
                                        "forbidden_hits": item["forbidden_hits"], "truncated": item["truncated"]}
    for obs in outputs.values():
        assert len(obs) in (0, len(RECEIPTS))
    extra = "hosted-additional.json"
    for obs in json.loads((ROOT / extra).read_text()):
        route = obs["route"]
        row = obs["observed"]
        edge, target = {
            "sales:dealchange": ("LINKED_CHANGE", "Change:taxonomy/target|7"),
            "pdlc:trace": ("REFINES", "Spec:g02/workbench-baseline-v1-reset|1"),
            "pdlc:status": ("SUPERSEDES", "DesignElement:g02/workbench-baseline-v1-hld|tokens|1"),
        }[route]
        found = any(e["edge_type"] == edge and e["target"] == target for e in row["edges"])
        assert obs["cleanup"] == "verified" and len(obs["required"]) >= 2 and obs["forbidden"]
        passed = (row["status"] == 200 and row["found_target"] and found and not row["missing_citations"]
                  and not obs["forbidden_hits"] and not row["truncated"])
        outputs[route][extra] = dict(passed=passed, missing=row["missing_citations"],
                                      forbidden_hits=obs["forbidden_hits"], truncated=row["truncated"])
    explicit = "hosted-explicit.json"
    run = json.loads((ROOT / explicit).read_text())
    assert run["cleanup"] == "verified" and len(run["cases"]) == 3
    for case in run["cases"]:
        spec, response = case["expected"], case["response"]
        route = "pdlc:" + spec["intent"]
        nodes, meta = response["nodes"], response["meta"]
        citations = {(n.get("provenance") or {}).get("event_id") for n in nodes.values()}
        missing = sorted(set(spec["req"]) - citations)
        forbidden = sorted(set(spec["neg"]) & citations)
        target = spec["target"]
        if spec["edge"] is None:
            counts = meta["retrieval_channels"]
            valid = (set(nodes) == {target} and counts.get("completeness.REVIEWS.no_link") == 1
                     and counts.get("completeness.REVIEWS.confirmed") == 1)
        else:
            valid = any(e["edge_type"] == spec["edge"] and target in (e["source"], e["target"])
                        for e in response["edges"])
        passed = (case["status"] == 200 and meta["intent_override"] == spec["intent"] and valid
                  and target in nodes and not missing and not forbidden and not meta["truncated"])
        outputs[route][explicit] = dict(passed=passed, missing=missing, forbidden_hits=forbidden,
                                         truncated=meta["truncated"], mode="explicit seeds and intent")
    return outputs


if __name__ == "__main__":
    print(json.dumps(route_observations(), indent=2))
