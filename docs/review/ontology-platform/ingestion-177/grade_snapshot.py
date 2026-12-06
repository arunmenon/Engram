"""Compare hosted business nodes, fields, citations and links with the frozen key."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def grade(receipt, tenant):
    all_cases = json.loads((ROOT / "grading-key.json").read_text())
    cases = [r for r in all_cases if r["tenant_alias"] == tenant]
    other = [r for r in all_cases if r["tenant_alias"] != tenant]
    snapshot = receipt["initial"]
    nodes = {ident: json.loads(props) for label, ident, props in snapshot["GraphNodes"] if label != "Event"}
    edges = {tuple(row[:3]) for row in snapshot["GraphEdges"]}
    expected_nodes = set()
    expected_edges = set()
    findings = []
    for case in cases:
        event = case["event_id"]
        missing, wrong = [], {}
        case_nodes, case_edges = set(), set()
        for node in case["expected_business_nodes"]:
            key, = node["key"].values()
            ident = f"{node['type']}:{key}"
            case_nodes.add(ident)
            expected_nodes.add(ident)
            expected_edges.add((ident, "DERIVED_FROM", event))
            if ident not in nodes:
                missing.append(ident)
                continue
            for field, value in {**node["key"], **node["fields"]}.items():
                if nodes[ident].get(field) != value:
                    wrong[f"{ident}.{field}"] = {"expected": value, "actual": nodes[ident].get(field)}
        for src, key, kind, dst, target in case["expected_business_edges"]:
            edge = (f"{src}:{key}", kind, f"{dst}:{target}")
            expected_edges.add(edge)
            case_edges.add(edge)
        cited_nodes = {src for src, kind, dst in edges if kind == "DERIVED_FROM" and dst == event}
        findings.append({"case": case["case"], "event_id": event, "missing_nodes": missing, "wrong_fields": wrong,
                         "unexpected_nodes_citing_trace": sorted(cited_nodes - case_nodes),
                         "missing_citations": sorted(case_nodes - cited_nodes),
                         "missing_business_links": sorted(case_edges - edges)})
    expected_events = {case["event_id"] for case in cases}
    actual_events = {r[0] for r in snapshot["Events"]}
    # Paired tenants deliberately share business identifiers. Only distinct facts
    # and original event IDs can expose a tenant mix-up at those identifiers.
    other_ids = {r["event_id"] for r in other}
    def business_fields(selected):
        return {f"{n['type']}:{next(iter(n['key'].values()))}": n["fields"]
                for case in selected for n in case["expected_business_nodes"]}
    ours, theirs = business_fields(cases), business_fields(other)
    foreign_fields = [(ident, field, value) for ident, fields in theirs.items()
                      if ident in ours for field, value in fields.items()
                      if ours[ident].get(field) != value and nodes.get(ident, {}).get(field) == value]
    foreign_only = theirs.keys() - ours.keys()
    foreign_evidence = other_ids | foreign_only
    return {
        "foreign_events": sorted(actual_events & other_ids),
        "foreign_only_nodes": sorted(nodes.keys() & foreign_only),
        "foreign_edge_endpoints": sorted(edge for edge in edges if {edge[0],edge[2]} & foreign_evidence),
        "foreign_values_at_shared_ids": sorted(foreign_fields),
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
