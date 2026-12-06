"""Durable per-observation reservations for a resumable, spend-limited experiment."""

import json
import sqlite3
from contextlib import closing


def reserve(path, *, manifest_digest, observation, request_digest, max_microdollars,
            run_limit_microdollars):
    """Reserve a verified worst-case charge before sending; a crash keeps it reserved."""
    if not manifest_digest or not request_digest or not observation:
        raise ValueError("Missing experiment identity")
    for value in (max_microdollars, run_limit_microdollars):
        if type(value) is not int or value < 0:
            raise ValueError("Charge bounds must be nonnegative integer microdollars")
    key = json.dumps(observation, separators=(",", ":"))
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("CREATE TABLE IF NOT EXISTS run (id INTEGER PRIMARY KEY CHECK(id=1), "
                   "manifest TEXT NOT NULL, budget INTEGER NOT NULL)")
        db.execute("CREATE TABLE IF NOT EXISTS attempts (key TEXT PRIMARY KEY, "
                   "request TEXT NOT NULL, reserved INTEGER NOT NULL, receipt TEXT)")
        db.execute("INSERT OR IGNORE INTO run VALUES (1, ?, ?)",
                   (manifest_digest, run_limit_microdollars))
        if db.execute("SELECT manifest, budget FROM run").fetchone() != (
                manifest_digest, run_limit_microdollars):
            raise ValueError("Manifest or budget differs from the original run")
        prior = db.execute("SELECT request, receipt FROM attempts WHERE key=?", (key,)).fetchone()
        if prior:
            if prior[0] != request_digest:
                raise ValueError("Scheduled observation has a different request")
            return "recorded" if prior[1] is not None else "unresolved"
        used, = db.execute("SELECT COALESCE(SUM(reserved), 0) FROM attempts").fetchone()
        if used + max_microdollars > run_limit_microdollars:
            return "budget_exhausted"
        db.execute("INSERT INTO attempts VALUES (?, ?, ?, NULL)",
                   (key, request_digest, max_microdollars))
        return "reserved"


def finish(path, observation, receipt):
    """Accept only a receipt for this observation's reserved request."""
    key = json.dumps(observation, separators=(",", ":"))
    with closing(sqlite3.connect(path)) as db, db:
        result = db.execute("UPDATE attempts SET receipt=? WHERE key=? AND request=? "
                            "AND receipt IS NULL",
                            (json.dumps(receipt, allow_nan=False), key, receipt["request_sha256"]))
        if result.rowcount != 1:
            raise ValueError("Missing, mismatched or already finalized reservation")


def scored_receipts(path, *, manifest_digest, eligible_choices):
    """Read stored observations without issuing or retrying provider calls."""
    from pathlib import Path
    from route_decision import route_decision

    uri = Path(path).resolve().as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as db:
        db.execute("BEGIN")
        if db.execute("SELECT manifest FROM run WHERE id=1").fetchone() != (manifest_digest,):
            raise ValueError("Unexpected run manifest")
        for key, request, body in db.execute("SELECT key, request, receipt FROM attempts ORDER BY key"):
            slot = json.loads(key)
            if slot[0] == "profile_control":
                continue  # Restricted catalogues are scored by their own control manifest.
            if body is None:
                yield {"slot": slot, "state": "unresolved", "prediction": None}
                continue
            receipt = json.loads(body)
            if receipt["request_sha256"] != request or receipt["provider"] != slot[-1]:
                raise ValueError("Receipt identity mismatch")
            ok = receipt.get("http_status") == 200 and "error" not in receipt
            yield {"slot": slot, "state": "scored" if ok else "failed",
                   "prediction": route_decision(receipt["scores"], eligible_choices) if ok else None,
                   "receipt": receipt}
