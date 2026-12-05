"""Run a frozen synthetic evaluation once, using server-side credentials."""
import http.client
import json
import os
from pathlib import Path
import subprocess
import time

root = Path(__file__).resolve().parent
subprocess.run(["shasum", "-a", "256", "-c", "reviewed-inputs.sha256"], cwd=root, check=True)
contract = json.loads((root / "decision-contract.json").read_text())
cases = [json.loads(line) for line in (root / "reviewed-routing-key.jsonl").read_text().splitlines()]
assert len(cases) == 44 and len({case["id"] for case in cases}) == 44
assert len(cases) * 65536 * .042 / 1_000_000 < 1
key = os.environ["TYPESAFE_API_KEY"]
with (root / "jev-observations.jsonl").open("x") as out:
    for case in sorted(cases, key=lambda row: row["split"]):
        payload = dict(model=contract["model"], state=case["question"], questions=contract["questions"])
        connection = http.client.HTTPSConnection("api.typesafe.ai", timeout=30)
        start = time.monotonic()
        try:
            connection.request("POST", "/v1/systemone", body=json.dumps(payload), headers={
                "Authorization": "Bearer " + key, "Content-Type": "application/json",
            })
            response = connection.getresponse()
            if response.status != 200:
                raise RuntimeError(f"Provider HTTP {response.status}")
            body = json.loads(response.read())
            assert body["model"] == contract["model"]
            assert body["answers"].keys() == contract["questions"].keys()
            scores = {name: item["noul"] for name, item in body["answers"].items()}
            assert all(0 <= score <= 1 for score in scores.values())
            result = dict(id=case["id"], model=body["model"], scores=scores, usage=body["usage"])
        except Exception as exc:
            result = dict(id=case["id"], error=type(exc).__name__)
            if isinstance(exc, RuntimeError):
                result["reason"] = str(exc)
            print("Stopped on", result, flush=True)
            raise
        finally:
            connection.close()
            result["elapsed_ms"] = round(1000 * (time.monotonic() - start), 2)
            out.write(json.dumps(result) + "\n")
            out.flush()
