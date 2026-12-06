"""Capture the declarations and writers behind the frozen experiment catalogue."""
import hashlib
import json
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
FIXTURE = HERE.parent / "eight-domain"
ROOT = HERE.parents[4]
SHARED = ROOT / "src/context_graph/workbench/fixtures/pdlc"


def inspect(path, expected):
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != expected:
        raise ValueError(f"Unexpected pack revision for {path.name}")
    pack = yaml.safe_load(raw)
    projection = pack.get("projection", [])
    schemas = pack.get("types", {})
    retrieval = pack.get("retrieval", {})
    return {
        "sha256": digest,
        "version": pack["pack"]["version"],
        "seed_types": retrieval.get("seed_types", []),
        "intents": retrieval.get("intents", {}),
        "nodes": {
            name: {"key": node.get("key"), "properties": node.get("properties", {}),
                   "upserts": [rule["event"] for rule in projection
                               if any(item.get("type") == name for item in rule.get("upsert", []))]}
            for name, node in schemas.get("nodes", {}).items()
        },
        "edges": {
            name: {"definition": edge,
                   "writers": [{"event": rule["event"], "condition": rule.get("when"), "edge": item}
                               for rule in projection for item in rule.get("edges", [])
                               if item.get("type") == name]}
            for name, edge in schemas.get("edges", {}).items()
        },
        "extraction": pack.get("extraction", {}),
    }


def main():
    manifest = json.loads((FIXTURE / "manifest.json").read_text())
    packs = {}
    for filename, expected in manifest["file_sha256"].items():
        path = FIXTURE / filename
        if not path.exists():
            path = SHARED / filename
        packs[filename.split(".")[0]] = inspect(path, expected)
    print(json.dumps({"bundle": manifest["bundle"], "packs": packs}, indent=2))


if __name__ == "__main__":
    main()
