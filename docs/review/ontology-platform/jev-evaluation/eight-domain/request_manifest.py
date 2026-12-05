"""Freeze identical authorized input views and their provider-specific wire hashes."""
import hashlib
import json

from comparison_schedule import comparison_schedule
from provider_observation import encode_request
from question_views import question_views


def freeze_requests(families, predicates, *, profile, catalogue_sha256):
    """Return reproducible schedule rows for one vetted catalogue and access profile."""
    schedule = comparison_schedule(families)
    views = {
        (row["family_id"], variant, "with_history" if use_history else "question_only"): text
        for row in families for variant, use_history, text in question_views(row)
    }
    options = json.dumps(predicates, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    rows = []
    for slot in schedule:
        _, family, variant, mode, _, candidate = slot
        text = views[family, variant, mode]
        row = {"slot": slot, "text_sha256": hashlib.sha256(text.encode()).hexdigest()}
        if candidate != "engram":
            _, row["request_sha256"] = encode_request(candidate, text, predicates)
        rows.append(row)
    return {
        "profile": profile, "catalogue_sha256": catalogue_sha256,
        "choices_sha256": hashlib.sha256(options.encode()).hexdigest(), "rows": rows,
    }
