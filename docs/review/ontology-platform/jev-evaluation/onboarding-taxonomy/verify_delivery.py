"""Verify that the published candidate inventory and graph evidence remain reproducible."""
import json
from collections import Counter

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
        assert all(row.get(key) for key in (
            "capability", "question", "pack_sha256", "required_evidence",
            "forbidden_evidence", "pack_assessment", "title",
        )), row["id"]
        assert row["owner_validation"] == "pending", row["id"]
        assert row["whole_job_hosted_verification"] == "unverified", row["id"]
        assert all(route in routes and row["route_receipts"][route] for route in row["partial_routes"]), row["id"]
    for route, binding in routes.items():
        assert set(binding["jobs"]) == {r["id"] for r in published if route in r["partial_routes"]}, route
    assert len(seen) == 128
    print(dict(Counter(row["pack"] for row in published)))
    print("Verified reviewed catalogue reproduction, evidence fields and narrower route references.")


if __name__ == "__main__":
    main()
