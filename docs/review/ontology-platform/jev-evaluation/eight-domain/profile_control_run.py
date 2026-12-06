"""Replay synthetic permission controls with the primary experiment's spending ledger."""
import argparse
import json
from pathlib import Path
from provider_observation import encode_request, observe_reserved
from route_decision import route_decision

ROOT = Path(__file__).resolve().parent
CASES = (
    ("buyer", "Who approved this purchase order?", "procurement approval"),
    ("buyer", "Which invoice belongs to this payment?", "finance unavailable"),
    ("pending-finance", "Which invoice belongs to this payment?", "finance pending"),
    ("empty", "Who approved this purchase order?", "no eligible domain"),
)


def planned():
    options = json.loads((ROOT / "profile-options-check.json").read_text())
    full = json.loads((ROOT / "full-profile-catalogue.json").read_text())["questions"]
    rows = []
    for profile, question, case in CASES:
        choices = {key: full[key] for key in options[profile]}
        for provider in ("jev", "openai"):
            rows.append(dict(profile=profile, question=question, case=case, provider=provider,
                             choices=list(choices), request_sha256=encode_request(provider, question, choices)[1]))
    return rows


def run(ledger):
    from sqlite3 import connect
    rows = planned()
    if rows != json.loads((ROOT / "profile-control-manifest.json").read_text()):
        raise ValueError("Control manifest changed")
    pin = json.loads((ROOT / "primary-schedule-receipt.json").read_text())["manifest_sha256"]
    full = json.loads((ROOT / "full-profile-catalogue.json").read_text())["questions"]
    receipts = []
    for row in rows:
        provider = row["provider"]
        choices = {key: full[key] for key in row["choices"]}
        slot = ("profile_control", row["profile"], row["case"], "question_only", 0, provider)
        result = observe_reserved(provider, row["question"], choices, observation=slot, ledger_path=ledger,
                                  manifest_digest=pin, frozen_requests={slot: row["request_sha256"]},
                                  max_microdollars={"jev":800,"openai":2500}[provider],
                                  run_limit_microdollars=5000000, timeout_s=30)
        if result["state"] not in {"finished","recorded"}:
            raise RuntimeError(result["state"])
        with connect(ledger) as db:
            receipt = json.loads(db.execute("select receipt from attempts where key=?",
                                    (json.dumps(slot,separators=(",",":")),)).fetchone()[0])
        decision = route_decision(receipt["scores"], choices) if "scores" in receipt else None
        receipts.append(dict(**row, decision=decision, receipt=receipt))
    return receipts


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--ledger", type=Path)
    args = parser.parse_args()
    print(json.dumps(run(args.ledger) if args.ledger else planned(), indent=2))
