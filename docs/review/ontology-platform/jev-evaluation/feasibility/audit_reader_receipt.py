"""Check the Procurement/HR feasibility responses saved by run_reader_check.py."""
import json
import sys
from pathlib import Path


def audit(receipt):
    full, buyer, denied, repeated = receipt["credential_reads"]
    limited = buyer["body"]
    approved = next(e for e in receipt["input"] if e["payload"].get("approval_id") == "APR-42")
    hr = [e for e in receipt["input"] if e["event_type"] == "hr.employment.recorded"]
    forbidden = {e["event_id"] for e in hr} | {e["payload"]["employee_id"] for e in hr}
    forbidden.add("departed")
    assert approved["payload"]["employee_id"] in forbidden
    assert full["status"] == buyer["status"] == repeated["status"] == 200
    assert denied["status"] == 403
    assert set(limited["nodes"]) == {"Approval:APR-42"} and not limited["edges"]
    node = limited["nodes"]["Approval:APR-42"]
    assert node["provenance"]["event_id"] == approved["event_id"]
    assert set(node["attributes"]) == {
        "approval_id", "approved_on", "po_id", "node_id", "node_type", "ontology_version", "updated_at"
    }
    for read in (buyer, denied):
        encoded = json.dumps(read["body"])
        assert all(token not in encoded for token in forbidden)
        assert all(key not in encoded for key in ('"payload"', '"employee_id"', '"employment_status"'))
    for read in (full, repeated):
        assert "Employee:EMP-21" in read["body"]["nodes"]
        assert hr[1]["event_id"] in json.dumps(read["body"])
    return {
        "route": "/v1/query/artifacts", "backend": receipt["storage"]["backend"],
        "visible_buyer_attributes": sorted(node["attributes"]),
        "visible_provenance_fields": sorted(node["provenance"]),
        "response_sections_checked": sorted(limited),
        "forbidden_hr_event_ids_checked": len(hr),
        "buyer_has_procurement_citation": True, "buyer_has_hr_identifier_or_citation": False,
        "explicit_employee_lookup_status": denied["status"],
        "full_access_positive_control": True,
        "scope": "Synthetic fixture only. Raw source event contains employee_id.",
    }


if __name__ == "__main__":
    print(json.dumps(audit(json.loads(Path(sys.argv[1]).read_text())), indent=2))
