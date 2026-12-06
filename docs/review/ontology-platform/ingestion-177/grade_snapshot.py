"""Compare hosted business nodes, fields, citations and links with the frozen key."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def grade(receipt, tenant):
    cases = [r for r in json.loads((ROOT / "grading-key.json").read_text()) if r["tenant_alias"] == tenant]
    snapshot = receipt["initial"]
    nodes = {ident: json.loads(props) for label, ident, props in snapshot["GraphNodes"] if label != "Event"}
    edges = {tuple(row[:3]) for row in snapshot["GraphEdges"]}
    expected_nodes = set()
    expected_edges = set()
    findings = []
    for case in cases:
        event = case["event_id"]
        missing, wrong = [], {}
        for node in case["expected_business_nodes"]:
            key, = node["key"].values()
            ident = f"{node['type']}:{key}"
            expected_nodes.add(ident)
            expected_edges.add((ident, "DERIVED_FROM", event))
            if ident not in nodes:
                missing.append(ident)
                continue
            for field, value in {**node["key"], **node["fields"]}.items():
                if nodes[ident].get(field) != value:
                    wrong[f"{ident}.{field}"] = {"expected": value, "actual": nodes[ident].get(field)}
        for src, key, kind, dst, target in case["expected_business_edges"]:
            expected_edges.add((f"{src}:{key}", kind, f"{dst}:{target}"))
        findings.append({"case": case["case"], "event_id": event, "missing_nodes": missing, "wrong_fields": wrong})
    expected_events = {case["event_id"] for case in cases}
    actual_events = {r[0] for r in snapshot["Events"]}
    return {
        "tenant": receipt["tenant"], "missing_events": sorted(expected_events - actual_events),
        "unexpected_events": sorted(actual_events - expected_events),
        "expected_nodes_present": len(expected_nodes & nodes.keys()),
        "missed_nodes": sorted(expected_nodes - nodes.keys()), "false_nodes": sorted(nodes.keys() - expected_nodes),
        "missing_edges": sorted(expected_edges - edges), "unexpected_edges": sorted(edges - expected_edges),
        "cases": findings, "replay_identical": snapshot == receipt.get("replay"),
        "cleanup": receipt["lease"]["cleanup"],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipt", type=Path)
    parser.add_argument("tenant", choices=["A", "B"])
    args = parser.parse_args()
    print(json.dumps(grade(json.loads(args.receipt.read_text()), args.tenant), indent=2))
