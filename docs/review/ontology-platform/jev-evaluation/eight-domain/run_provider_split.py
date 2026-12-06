"""Execute one explicitly selected split of a pinned provider schedule."""
import hashlib
import json
from collections import Counter

from provider_observation import observe_reserved
from question_views import question_views


def run_split(manifest_bytes, expected_sha256, families, predicates, *, split, ledger_path,
              run_limit_microdollars, per_call_microdollars, timeout_s, **transport):
    digest = hashlib.sha256(manifest_bytes).hexdigest()
    if digest != expected_sha256 or split not in {"dev", "holdout"}:
        raise ValueError("Incorrect pinned manifest or split")
    manifest = json.loads(manifest_bytes)
    options = json.dumps(predicates, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    if hashlib.sha256(options.encode()).hexdigest() != manifest["choices_sha256"]:
        raise ValueError("Decision catalogue differs from pinned manifest")
    texts = {(r["family_id"], variant, "with_history" if hist else "question_only"): text
             for r in families for variant, hist, text in question_views(r)}
    rows = [r for r in manifest["rows"] if r["slot"][0] == split and r["slot"][-1] != "engram"]
    requests = {tuple(r["slot"]): r["request_sha256"] for r in rows}
    if not rows or len(requests) != len(rows):
        raise ValueError("Missing or duplicate scheduled observations")
    states = Counter()
    consecutive_errors = Counter()
    for row in rows:
        slot = tuple(row["slot"])
        _, family, variant, mode, _, provider = slot
        text = texts[family, variant, mode]
        if hashlib.sha256(text.encode()).hexdigest() != row["text_sha256"]:
            raise ValueError("Question differs from frozen manifest")
        result = observe_reserved(provider, text, predicates, observation=slot, ledger_path=ledger_path,
                                  manifest_digest=digest, frozen_requests=requests,
                                  max_microdollars=per_call_microdollars[provider],
                                  run_limit_microdollars=run_limit_microdollars, timeout_s=timeout_s,
                                  **transport)
        states[result["state"]] += 1
        if result["state"] == "finished":
            receipt = result["receipt"]
            if "error" in receipt:
                consecutive_errors[provider] += 1
                if receipt.get("http_status") in {400, 401, 402, 403, 404} or consecutive_errors[provider] >= 3:
                    states["provider_needs_check"] += 1
                    break
            else:
                consecutive_errors[provider] = 0
        if result["state"] in {"budget_exhausted", "unresolved"}:
            break
    return dict(states)
