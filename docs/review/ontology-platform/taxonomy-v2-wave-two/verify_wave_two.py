"""Verify identities, pinned inputs, assessment coverage and reverse references."""
import hashlib
import json
from pathlib import Path

from build_reverse import build
from lookup_paths import lookup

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
    for task in tasks:
        if task["verification"] in {"supported", "partial"}:
            assert task.get("lookups"), task["task"]
            for path in task["lookups"]:
                assert path["full_key"] and path["field_writers"] and path["element_refs"]
                assert path["answerable"] and path["time_meaning"]
    missing = {t["task"] for t in tasks if t["verification"] != "supported"}
    assert missing == {t["task_id"] for t in load(HERE / "ontology-expansion-backlog.json")["tasks"]}
    definitions = load(HERE / "pack-index.json")["definitions"]
    packs = {v["pack"]["name"]: v for v in definitions.values()}
    for task in tasks:
        for path in task.get("lookups", []):
            edge = path.get("edge", {}).get("name")
            canonical = lookup(packs, path["ontology"], path["start_type"], list(path["field_writers"]), edge)
            for key, value in canonical.items():
                assert path[key] == value, (task["task"], key)
    for row in load(HERE / "starting-inventory.json")["assignments"]:
        tenant = load(HERE / (row["tenant"] + "-manifest.json"))
        for file, digest in tenant["artifact_sha256"].items():
            assert hashlib.sha256((HERE.parent / file).read_bytes()).hexdigest() == digest
        core = tenant["shared_core"]
        assert hashlib.sha256((ROOT / core["source"]).read_bytes()).hexdigest() == core["sha256"]
        name = row["ontology"]
        digest = row["ontology_sha256"]
        assert hashlib.sha256((ROOT / row["pack_file"]).read_bytes()).hexdigest() == digest
        assert hashlib.sha256((one / row["taxonomy_source"]).read_bytes()).hexdigest() == row["taxonomy_sha256"]
        assert tenant["ontologies"][name]["definition"] == digest
        assert tenant["settings"]["declared_retrieval_by_ontology"][name] == definitions[digest]["retrieval"]
    by_id = {task["task"]: task for task in tasks}
    listed = []
    for domain, definition in load(HERE / "hierarchy.json").items():
        for area, branch in definition["subdomains"].items():
            assert branch["proposed_business_sources"]
            for capability, spec in branch["capabilities"].items():
                for item in spec["lookups"]:
                    task = by_id[item["task_id"]]
                    assert task["tree"] == [domain, area, capability, item["activity"]]
                    assert task["verification"] == item["pinned_pack_assessment"]
                    assert task["pinned_source"] == definition["pinned_file"]
                    listed.append(item["task_id"])
    assert len(listed) == len(set(listed)) and set(listed) == expected
    reverse = load(HERE / "reverse-projection-index.json")
    assert reverse == build()
    assert all(set(item.get("mapped_task_ids", [])) <= expected for pack in reverse.values() for item in pack.values())
    print(f"Verified {len(tasks)} task identities and assessments, {len(definitions)} definitions, tenant pins, backlog and reverse index.")


if __name__ == "__main__":
    main()
