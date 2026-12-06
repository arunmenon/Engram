"""Exercise ordinary questions with a same-type distractor for each original event."""
import argparse
import asyncio
import json
import tempfile
import uuid
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
FIXTURE = HERE.parent / "eight-domain"
sys.path.insert(0, str(FIXTURE))
import run_topology_control as harness

QUESTIONS = {
    "procure": "For APR-42, can you find the employee who signed off?",
    "finance": "Can you trace INV-42 back to the order we bought against?",
    "security": "For GRT-42, whose employee record is connected to that grant?",
    "sales": "Which shipment of our software fulfilled CMT-42?",
    "incops": "Show me the rollout linked to INC-42 in the example scope.",
    "support": "Which production incident was TKT-42 handed over to?",
}


def substitute(value):
    if isinstance(value, dict):
        return {key: substitute(item) for key, item in value.items()}
    if isinstance(value, list):
        return [substitute(item) for item in value]
    if isinstance(value, str):
        for old, new in (("-42", "-420"), ("EMP-21", "EMP-210"), ("example/payments", "example/other"), ("1.2.0", "1.2.1")):
            value = value.replace(old, new)
        return value
    return value


async def main(original_wording, original_data):
    events = json.loads((FIXTURE / "topology-control-events.json").read_text())
    alternate = []
    for event in events:
        other = dict(event)
        other["event_id"] = str(uuid.uuid5(uuid.NAMESPACE_URL, "engram:taxonomy-near-miss:" + event["event_id"]))
        other["payload"] = substitute(event["payload"])
        alternate.append(other)
    questions = json.loads((FIXTURE / "topology-search-controls.json").read_text())
    if not original_wording:
        for control in questions:
            control["query"] = QUESTIONS[control["pack"]]
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        for pattern in ("*.pack.yaml", "*.eval.yaml", "manifest.json"):
            for path in FIXTURE.glob(pattern):
                (folder / path.name).symlink_to(path)
        (folder / "topology-control-events.json").write_text(json.dumps(events if original_data else events + alternate))
        (folder / "topology-search-controls.json").write_text(json.dumps(questions))
        harness.root = folder
        await harness.main()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--original-wording", action="store_true")
    parser.add_argument("--original-data", action="store_true")
    args = parser.parse_args()
    asyncio.run(main(args.original_wording, args.original_data))
