"""Run the frozen wording-only pilot against OpenAI Decisions, retaining receipts."""
import json
import math
import os
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path

root = Path(__file__).resolve().parent
subprocess.run(["shasum", "-a", "256", "-c", "reviewed-inputs.sha256"], cwd=root, check=True)
contract = json.loads((root / "decision-contract.json").read_text())
questions = [{"type": "predicate", "name": name, "instructions": item["instructions"]}
             for name, item in contract["questions"].items()]
cases = [json.loads(line) for line in (root / "reviewed-routing-key.jsonl").read_text().splitlines()]
assert len(cases) == len({case["id"] for case in cases}) == 44
with (root / "openai-baseline-observations.jsonl").open("x") as out:
    for case in cases:
        payload = {"model": "gpt-6-luna", "input": case["question"], "questions": questions}
        req = urllib.request.Request("https://api.openai.com/v1/decisions", data=json.dumps(payload).encode(),
            headers={"Authorization": "Bearer " + os.environ["OPENAI_API_KEY"], "Content-Type": "application/json"})
        start = time.monotonic()
        try:
            with urllib.request.urlopen(req, timeout=30) as response:
                body = json.load(response)
            scores = {a["name"]: a["probability"] for a in body["answers"] if a["type"] == "predicate"}
            if scores.keys() != contract["questions"].keys() or not all(math.isfinite(v) and 0 <= v <= 1 for v in scores.values()):
                raise ValueError("Incomplete decision result")
            row = {"id": case["id"], "model": body.get("model"), "scores": scores, "usage": body.get("usage")}
        except urllib.error.HTTPError as err:
            raise SystemExit(f"Stopped on HTTP {err.code} at {case['id']}") from None
        row["elapsed_ms"] = round((time.monotonic() - start) * 1000, 2)
        out.write(json.dumps(row) + "\n")
        out.flush()
