"""Reproduce the local schema, writer and retrieval inventory for both tenants."""
import hashlib
import json
from pathlib import Path

import yaml


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]


def main():
    assignments = json.loads((HERE / "starting-inventory.json").read_text())["assignments"]
    definitions = {}
    tenants = {}
    for row in assignments:
        tenant = tenants.setdefault(row["tenant"], {})
        name = row["ontology"]
        assert name not in tenant
        raw = (ROOT / row["pack_file"]).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == row["ontology_sha256"]
        pack = yaml.safe_load(raw)
        assert pack["pack"]["name"] == name
        digest = row["ontology_sha256"]
        tenant[name] = {"definition": digest, "taxonomy_id": row["taxonomy_id"],
                        "taxonomy_sha256": row["taxonomy_sha256"]}
        definitions[digest] = {
            "source": row["pack_file"],
            "pack": pack["pack"],
            "types": pack["types"],
            "event_writers": pack.get("projection", []),
            "extraction": pack.get("extraction", {}),
            "retrieval": pack.get("retrieval", {}),
            "events": pack.get("events", {}),
            "additional_sections": {key: value for key, value in pack.items()
                                    if key not in {"pack", "types", "projection", "extraction",
                                                   "retrieval", "events"}},
        }
    assert len(tenants) == 2 and all(len(entries) == 8 for entries in tenants.values())
    out = {"scope": "Pinned local declarations; runtime defaults and hosted state require separate evidence.",
           "tenants": tenants, "definitions": definitions}
    (HERE / "pack-index.json").write_text(json.dumps(out, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
