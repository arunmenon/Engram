"""Join reviewer route proposals to the original business jobs without changing the discovery wording."""
import json
from pathlib import Path

from verify_catalogue import ALIASES, ROOT, check_bindings, inventory


def load_review_rows(pack):
    path = ROOT / "reviews" / f"ground-{pack}.jsonl"
    records = []
    for line in path.read_text().splitlines():
        if not line.strip() or line.strip().startswith("```"):
            continue
        record = json.loads(line)
        assert record["pack"] == pack and all(k in record for k in ("id", "status", "intent", "seed", "proof", "wrong", "gap"))
        records.append(record)
    return records


def build():
    jobs = inventory()
    bindings = check_bindings(jobs)
    rows = {}
    for pack in ALIASES.values():
        for review in load_review_rows(pack):
            key = review["id"]
            assert key not in rows and jobs[key]["pack"] == pack
            assert review["status"] in {"direct", "declared", "proposed", "clarify", "handoff", "unsupported"}
            assert review["proof"] and review["wrong"]
            slices = [name for name, binding in bindings.items() if key in binding["discovery_jobs"]]
            rows[key] = dict(jobs[key], disposition=review["status"], proposed_intent=review["intent"],
                             starting_record=review["seed"], required_evidence=review["proof"],
                             forbidden_evidence=review["wrong"], limitations=review["gap"],
                             declared_subtasks=slices, owner_validation="pending")
    assert rows.keys() == jobs.keys(), jobs.keys() - rows.keys()
    return [rows[key] for key in jobs]


if __name__ == "__main__":
    print(json.dumps(build(), indent=2, ensure_ascii=False))
