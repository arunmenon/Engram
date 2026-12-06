"""Freeze Jev inputs independently of the grading key and score accepted ledger records."""
import hashlib
import json
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parent
EIGHT = ROOT.parent / "jev-evaluation/eight-domain"
sys.path.insert(0, str(EIGHT))
from provider_observation import encode_request, observe_reserved

SELECT = 0.70
UNCERTAIN = 0.30
PER_CALL_MICRODOLLARS = 1500


def predicates(registry):
    descriptions = json.loads((EIGHT / "full-profile-catalogue.json").read_text())["domains"]
    eligible = sorted(p.name for p in registry.packs if p.name != "core")
    return {name: "Does this trace concern this business area? " + descriptions[name] for name in eligible}


def state(document):
    return json.dumps({k: document[k] for k in ("event_type", "payload")}, sort_keys=True,
                      separators=(",", ":"), ensure_ascii=False)


def slot(tenant, event_id):
    return ("ingestion-177", tenant, event_id, "jev")


def freeze():
    from experiment_registry import experiment_registry
    choices = predicates(experiment_registry(configured=True))
    manifest = []
    for row in json.loads((ROOT / "input-traces.json").read_text()):
        event = row["event"]
        _, digest = encode_request("jev", state(event), choices)
        manifest.append({"slot": slot(row["tenant_alias"], event["event_id"]), "sha256": digest})
    (ROOT / "jev-inputs.json").write_text(json.dumps(manifest, indent=2) + "\n")


def score(tenant, accepted_record, registry, ledger_path):
    document = accepted_record.document
    schedule = (ROOT / "jev-inputs.json").read_bytes()
    requests = {tuple(r["slot"]): r["sha256"] for r in json.loads(schedule)}
    result = observe_reserved(
        "jev", state(document), predicates(registry), observation=slot(tenant, document["event_id"]),
        ledger_path=ledger_path, manifest_digest=hashlib.sha256(schedule).hexdigest(),
        frozen_requests=requests, max_microdollars=PER_CALL_MICRODOLLARS,
        run_limit_microdollars=len(requests) * PER_CALL_MICRODOLLARS, timeout_s=20,
    )
    if result["state"] == "recorded":
        key = json.dumps(slot(tenant, document["event_id"]), separators=(",", ":"))
        with closing(sqlite3.connect(ledger_path)) as db:
            stored = db.execute("SELECT receipt FROM attempts WHERE key=?", (key,)).fetchone()
        result["receipt"] = json.loads(stored[0])
    receipt = result.get("receipt", {})
    scores = receipt.get("scores")
    if scores is None:
        return {**result, "status": "routing_unavailable", "selected": []}
    selected = sorted(pack for pack, probability in scores.items() if probability >= SELECT)
    status = "selected" if selected else "unresolved" if max(scores.values()) >= UNCERTAIN else "no_match"
    return {**result, "status": status, "selected": selected}


if __name__ == "__main__":
    freeze()
