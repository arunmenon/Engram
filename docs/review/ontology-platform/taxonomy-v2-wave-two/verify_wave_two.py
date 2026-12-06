"""Verify identities, pinned inputs, assessment coverage and reverse references."""
import hashlib
import json
from pathlib import Path

from build_reverse import build

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]


def load(path):
    return json.loads(path.read_text())


def main():
    one = HERE.parent / "taxonomy-v2-wave-one"
    expected = {t["task_id"] for t in load(one / "catalogue.json")}
    tasks = load(HERE / "ontology-bindings-v2.json")["tasks"]
    assert len(tasks) == len(expected) and {t["task"] for t in tasks} == expected
    assert all(t["verification"] in {"supported", "partial", "unavailable"} for t in tasks)
    assert all(t["remaining_condition"] for t in tasks)
    missing = {t["task"] for t in tasks if t["verification"] != "supported"}
    assert missing == {t["task_id"] for t in load(HERE / "ontology-expansion-backlog.json")["tasks"]}
    definitions = load(HERE / "pack-index.json")["definitions"]
    for row in load(HERE / "starting-inventory.json")["assignments"]:
        tenant = load(HERE / (row["tenant"] + "-manifest.json"))
        name = row["ontology"]
        digest = row["ontology_sha256"]
        assert hashlib.sha256((ROOT / row["pack_file"]).read_bytes()).hexdigest() == digest
        assert hashlib.sha256((one / row["taxonomy_source"]).read_bytes()).hexdigest() == row["taxonomy_sha256"]
        assert tenant["ontologies"][name]["definition"] == digest
        assert tenant["settings"]["declared_retrieval_by_ontology"][name] == definitions[digest]["retrieval"]
    reverse = load(HERE / "reverse-projection-index.json")
    assert reverse == build()
    assert all(set(item.get("mapped_task_ids", [])) <= expected for pack in reverse.values() for item in pack.values())
    print(f"Verified {len(tasks)} task identities and assessments, {len(definitions)} definitions, tenant pins, backlog and reverse index.")


if __name__ == "__main__":
    main()
