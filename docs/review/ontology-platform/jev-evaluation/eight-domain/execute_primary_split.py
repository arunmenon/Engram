"""Run the approved primary study split using its shared, persistent spending ledger."""
import argparse
import json
from pathlib import Path

from run_provider_split import run_split
from study_inputs import ROOT, study_inputs


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("split", choices=("dev", "holdout"))
    parser.add_argument("ledger", type=Path)
    args = parser.parse_args()
    rows, predicates, manifest = study_inputs()
    pin = json.loads((ROOT / "primary-schedule-receipt.json").read_text())
    cap = json.loads((ROOT / "provider-budget.json").read_text())["combined_cap_microdollars"]
    if cap != 5_000_000:
        raise ValueError("Budget differs from authorized study amount")
    states = run_split(manifest, pin["manifest_sha256"], rows, predicates, split=args.split,
                       ledger_path=args.ledger, run_limit_microdollars=cap,
                       per_call_microdollars={"jev": 800, "openai": 2500}, timeout_s=30)
    print(json.dumps(states))


if __name__ == "__main__":
    main()
