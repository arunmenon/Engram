"""Reconcile reported usage and unresolved cost against the single experiment ledger."""
import json
import sqlite3
import sys
from pathlib import Path
from provider_metrics import provider_metrics

ROOT = Path(__file__).resolve().parent


def settle(path):
    rows = []
    unpriced_reservations = 0
    reserved = 0
    with sqlite3.connect(Path(path).resolve().as_uri()+"?mode=ro", uri=True) as db:
        db.execute("BEGIN")
        digest, cap = db.execute("select manifest,budget from run").fetchone()
        for key, charge, body in db.execute("select key,reserved,receipt from attempts"):
            reserved += charge
            r = json.loads(body) if body else {}
            if "input_tokens" not in (r.get("usage") or {}):
                unpriced_reservations += charge
            if body:
                rows.append(dict(slot=json.loads(key),receipt=r))
    rates = json.loads((ROOT/"provider-budget.json").read_text())
    if reserved > cap or cap != rates["combined_cap_microdollars"]:
        raise ValueError("Spend reservation exceeds authorized budget")
    costs = provider_metrics(rows, rates)
    estimated = sum(r["estimated_standard_usd_for_reported_usage"] for r in costs)
    return dict(manifest=digest, recorded_calls=len(rows), reserved_usd=reserved/1e6,
                authorized_usd=cap/1e6, estimated_usd_for_reported_usage=round(estimated,8),
                reservation_usd_for_missing_usage=unpriced_reservations/1e6,
                estimated_usd_including_full_missing_usage_reservations=round(estimated+unpriced_reservations/1e6,8),
                by_provider_and_history=costs)


if __name__ == "__main__":
    print(json.dumps(settle(sys.argv[1]),indent=2))
