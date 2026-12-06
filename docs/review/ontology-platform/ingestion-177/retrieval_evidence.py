"""Derive scoped retrieval checks from direct database receipts and the frozen key."""
import json

from grade_snapshot import ROOT, grade


def evidence(receipt, tenant):
    snapshot = receipt["initial"]
    graded = grade(receipt, tenant)
    nodes = {ident: json.loads(props) for label, ident, props in snapshot["GraphNodes"] if label != "Event"}
    edges = {tuple(row[:3]) for row in snapshot["GraphEdges"]}
    results = []
    for case in json.loads((ROOT / "grading-key.json").read_text()):
        if case["tenant_alias"] != tenant:
            continue
        source = case["event_id"]
        checks = []
        for expected in case["expected_business_nodes"]:
            ident = f"{expected['type']}:{next(iter(expected['key'].values()))}"
            for field, value in {**expected["key"], **expected["fields"]}.items():
                observed = nodes.get(ident, {}).get(field)
                cited = (ident, "DERIVED_FROM", source) in edges
                checks.append({"kind":"field","record":ident,"field":field,"expected":value,
                               "observed":observed,"source_citation":cited,"available":observed == value and cited})
        for src, key, rel, dst, target in case["expected_business_edges"]:
            start, end = f"{src}:{key}", f"{dst}:{target}"
            checks.append({"kind":"relationship","from":start,"relationship":rel,"to":end,
                           "available":(start,rel,end) in edges and (start,"DERIVED_FROM",source) in edges})
        row = next(r for r in graded["cases"] if r["event_id"] == source)
        results.append({"case":case["case"],"source_event":source,"evidence":checks,
                        "unexpected_records_citing_source":row["unexpected_nodes_citing_trace"]})
    return results


if __name__ == "__main__":
    results = {}
    for tenant in ["A","B"]:
        results[tenant] = {}
        for arm in ["assisted","unassisted"]:
            receipt = json.loads((ROOT / f"hosted-{tenant}-{arm}.json").read_text())
            results[tenant][arm] = evidence(receipt, tenant)
    (ROOT / "retrieval-evidence.json").write_text(json.dumps(results,indent=2)+"\n")
