"""Load the four reviewed study splits and build the paired full-profile request manifest."""
from pathlib import Path
import hashlib
import json

from decision_payloads import eligible_predicates
from request_manifest import freeze_requests

ROOT = Path(__file__).resolve().parent


def study_inputs():
    sources = {
        ("everyday", "dev"): "everyday-authoring/dev-final.json",
        ("everyday", "holdout"): "everyday-authoring/holdout-final.json",
        ("challenging", "dev"): "challenge-authoring/proposed-dev-v5.json",
        ("challenging", "holdout"): "challenge-authoring/holdout-response.txt",
    }
    rows = []
    for (stratum, split), source in sources.items():
        raw = (ROOT / source).read_text()
        cases, _ = json.JSONDecoder().raw_decode(raw[raw.index("["):])
        rows.extend(dict(case, family_id=case["id"], stratum=stratum, split=split) for case in cases)
    data = (ROOT / "full-profile-catalogue.json").read_bytes()
    catalogue = json.loads(data)
    choices = eligible_predicates(catalogue, eligible_domains=catalogue["domains"],
                                  eligible_intents=catalogue["intents"])
    manifest = freeze_requests(rows, choices, profile="full",
                               catalogue_sha256=hashlib.sha256(data).hexdigest())
    return rows, choices, json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode()
