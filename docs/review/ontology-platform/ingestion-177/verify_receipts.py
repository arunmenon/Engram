"""Check experiment coverage and receipt integrity independently of product success."""
import json
from pathlib import Path

from comparison import summarize
from grade_snapshot import grade as grade_snapshot
from recovery_result import result

ROOT = Path(__file__).resolve().parent


def load(name):
    return json.loads((ROOT / name).read_text())


def verify():
    pins = load("runtime-pins.json")
    key = load("grading-key.json")
    inputs = load("input-traces.json")
    assert len(key) == len(inputs) == 20
    expected_slots = {(x["tenant_alias"], x["event"]["event_id"]) for x in inputs}
    assert len(expected_slots) == 20
    assert expected_slots == {(x["tenant_alias"],x["event_id"]) for x in key}
    assert expected_slots == {(r["slot"][1],r["slot"][2]) for r in load("jev-inputs.json")}
    databases = load("hosted-starting-state.json")["databases"]
    resources = {}
    checks = []
    for tenant in ["A", "B"]:
        fixture_ids = {event for t,event in expected_slots if t == tenant}
        for arm in ["assisted","unassisted"]:
            receipt = load(f"hosted-{tenant}-{arm}.json")
            grade = load(f"grade-{tenant}-{arm}.json")
            metrics, rebuilt = summarize(tenant, arm)
            assert json.loads(json.dumps(rebuilt)) == grade
            assert metrics == load("comparison.json")[tenant][arm]
            assert receipt["bundle"] == pins["configs"]["configured"]["bundle"]
            assert receipt["lease"]["cleanup"] == "verified"
            resource = receipt["lease"]["resource"]
            assert receipt["tenant"] == databases[resource.split("/")[-1]]["owner"]["tenant_id"]
            assert resource == resources.setdefault(tenant, resource)
            assert {e[0] for e in receipt["initial"]["Events"]} == fixture_ids
            assert {c["model_digest"] for c in receipt["model_calls"]} == {pins["model_digest"]}
            assert all(b["accepted"]==10 and b["rejected"]==0 for b in receipt["batches"])
            if arm == "assisted":
                assert set(receipt["routing"]) == fixture_ids
                for decision in receipt["routing"].values():
                    assert len(decision["receipt"]["scores"]) == 8
            checks.append(f"{tenant}/{arm}")
    for tenant in ["A","B"]:
        receipt = load(f"hosted-{tenant}-as-is-workers.json")
        assert receipt["bundle"] == pins["configs"]["as_is"]["bundle"]
        assert receipt["lease"]["cleanup"] == "verified"
        assert json.loads(json.dumps(grade_snapshot(receipt, tenant))) == load(f"grade-{tenant}-as-is.json")
    final = load("hosted-final-state.json")["databases"]
    assert set(final) == set(databases)
    for name, initial in databases.items():
        assert all(value == 0 for value in final[name]["table_counts"].values())
        assert final[name]["owner"]["tenant_id"] == initial["owner"]["tenant_id"]
        assert final[name]["owner"]["serving_state"] == initial["owner"]["serving_state"]
    assert resources["A"] != resources["B"]
    assert result(load("hosted-A-recovery.json")) == load("recovery-result.json")
    return checks


if __name__ == "__main__":
    print(verify())
