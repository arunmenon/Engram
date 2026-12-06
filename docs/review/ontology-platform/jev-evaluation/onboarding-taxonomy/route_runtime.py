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
    return outputs


if __name__ == "__main__":
    print(json.dumps(route_observations(), indent=2))
