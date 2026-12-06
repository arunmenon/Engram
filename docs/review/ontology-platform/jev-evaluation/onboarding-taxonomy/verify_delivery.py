"""Verify that the published candidate inventory and graph evidence remain reproducible."""
import json
from collections import Counter

import yaml

from leaf_catalogue import assemble
from verify_catalogue import ROOT, check_bindings, inventory


def main():
    published = json.loads((ROOT / "catalogue.json").read_text())
    assert published == assemble(), "Regenerate catalogue.json from the reviewed inputs"
    routes = check_bindings(inventory())
    seen = set()
    for row in published:
        assert row["id"] not in seen, row["id"]
        seen.add(row["id"])
        if row["coverage"] == "direct record lookup":
            spec = row["direct_binding"]
            pack = yaml.safe_load((ROOT.parent / "eight-domain" / (row["pack"] + ".pack.yaml")).read_text())
            node = pack["types"]["nodes"][spec["record_type"]]
            assert node["key"] == spec["complete_key"] and set(spec["fields"]) <= node["properties"].keys()
            assert any(rule["event"] == spec["source_event"] and
                       any(item["type"] == spec["record_type"] and set(item["key"]) == set(spec["complete_key"])
                           and all(item.get("set", {}).get(prop) == "$." + prop for prop in spec["fields"])
                           for item in rule.get("upsert", []))
                       for rule in pack["projection"]), row["id"]
        assert all(row.get(key) for key in (
            "capability", "question", "pack_sha256", "required_evidence",
            "forbidden_evidence", "pack_assessment", "title",
        )), row["id"]
        assert row["owner_validation"] == "pending", row["id"]
        assert row["whole_job_hosted_verification"] == "unverified", row["id"]
        assert all(route in routes and row["route_receipts"][route] for route in row["partial_routes"]), row["id"]
    for route, binding in routes.items():
        assert set(binding["jobs"]) == {r["id"] for r in published if route in r["partial_routes"]}, route
    assert len(seen) == 132
    print(dict(Counter(row["pack"] for row in published)))
    print("Verified reviewed catalogue reproduction, evidence fields and narrower route references.")


if __name__ == "__main__":
    main()
