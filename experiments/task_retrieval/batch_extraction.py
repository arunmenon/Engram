"""Fill the extraction cache through OpenAI's Batch API (half price, up to 24 hours).

Same prompts and model settings as ``fill_extraction_cache.py``; only the
transport differs. State is kept in ``<dataset>/cache/batch/state.json`` so the
three steps can run hours apart.

  submit   collect the prompts that are not cached, write request files, upload
           them and create one batch per file
  status   print each batch's state and request counts
  collect  download finished results into ``cache/extraction-responses.jsonl``

Run: ``python experiments/task_retrieval/batch_extraction.py submit|status|collect``
Needs OPENAI_API_KEY. Honours EXPERIMENT_DATASET and EXPERIMENT_PACK_SELECTION.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
from typing import Any

import httpx

os.environ["EXPERIMENT_BACKEND"] = "memory"  # prompts are collected off any real store

from fill_extraction_cache import answer_text  # noqa: E402
from pipeline import HERE, MODEL_CONFIG, ExtractionCache, PromptCollector, experiment  # noqa: E402

API = "https://api.openai.com/v1"
BATCH_DIRECTORY = HERE / "cache" / "batch"
STATE = BATCH_DIRECTORY / "state.json"
# The API takes files up to 200 MB; stay well under, and keep batches modest
FILE_BYTES = 150_000_000
FILE_REQUESTS = 40_000


def client() -> httpx.Client:
    if "OPENAI_API_KEY" not in os.environ:
        sys.exit("OPENAI_API_KEY is not set")
    return httpx.Client(
        headers={"Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}"},
        timeout=600,
        trust_env=False,
    )


def load_state() -> dict[str, Any]:
    return json.loads(STATE.read_text()) if STATE.exists() else {"batches": []}


def save_state(state: dict[str, Any]) -> None:
    BATCH_DIRECTORY.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(state, indent=1) + "\n")


async def missing_prompts() -> dict[str, str]:
    collector = PromptCollector()
    async with experiment(collector):
        pass
    cached = ExtractionCache().answers
    return {key: prompt for key, prompt in collector.prompts.items() if key not in cached}


def submit() -> None:
    state = load_state()
    open_batches = [b for b in state["batches"] if not b.get("collected")]
    if open_batches:
        sys.exit(f"{len(open_batches)} batches are not collected yet; run status or collect")
    missing = asyncio.run(missing_prompts())
    print(json.dumps({"missing_prompts": len(missing)}))
    if not missing:
        return
    BATCH_DIRECTORY.mkdir(parents=True, exist_ok=True)
    body = {key: value for key, value in MODEL_CONFIG.items() if key != "endpoint"}
    files: list[tuple[str, int]] = []
    handle, size, count = None, 0, 0
    for key, prompt in missing.items():
        line = (
            json.dumps(
                {
                    "custom_id": key,
                    "method": "POST",
                    "url": "/v1/responses",
                    "body": body | {"input": prompt},
                }
            )
            + "\n"
        )
        encoded = len(line.encode())
        if handle is None or size + encoded > FILE_BYTES or count >= FILE_REQUESTS:
            if handle is not None:
                handle.close()
                files[-1] = (files[-1][0], count)
            path = BATCH_DIRECTORY / f"requests-{len(state['batches']) + len(files):03d}.jsonl"
            handle, size, count = path.open("w"), 0, 0
            files.append((str(path), 0))
        handle.write(line)
        size += encoded
        count += 1
    if handle is not None:
        handle.close()
        files[-1] = (files[-1][0], count)
    with client() as http:
        for path, requests in files:
            with open(path, "rb") as content:
                uploaded = http.post(
                    f"{API}/files", data={"purpose": "batch"}, files={"file": content}
                )
            uploaded.raise_for_status()
            created = http.post(
                f"{API}/batches",
                json={
                    "input_file_id": uploaded.json()["id"],
                    "endpoint": "/v1/responses",
                    "completion_window": "24h",
                },
            )
            if created.status_code != 200:
                print(f"batch not created for {path}: {created.text[:300]}", file=sys.stderr)
                save_state(state)
                sys.exit(1)
            batch = created.json()
            state["batches"].append(
                {"id": batch["id"], "file": path, "requests": requests, "status": batch["status"]}
            )
            save_state(state)
            print(json.dumps({"batch": batch["id"], "requests": requests}))


def status() -> None:
    state = load_state()
    with client() as http:
        for entry in state["batches"]:
            if entry.get("collected"):
                continue
            batch = http.get(f"{API}/batches/{entry['id']}").json()
            entry["status"] = batch.get("status")
            entry["counts"] = batch.get("request_counts")
            entry["output_file_id"] = batch.get("output_file_id")
            entry["error_file_id"] = batch.get("error_file_id")
            entry["errors"] = batch.get("errors")
    save_state(state)
    for entry in state["batches"]:
        shown = ("id", "requests", "status", "counts", "errors", "collected")
        print(json.dumps({name: entry.get(name) for name in shown}))


def collect() -> None:
    status()
    state = load_state()
    cache = ExtractionCache()
    totals = {"saved": 0, "failed": 0, "input_tokens": 0, "output_tokens": 0}
    with client() as http:
        for entry in state["batches"]:
            finished = entry.get("status") in ("completed", "expired", "cancelled")
            if entry.get("collected") or not finished or not entry.get("output_file_id"):
                continue
            content = http.get(f"{API}/files/{entry['output_file_id']}/content")
            content.raise_for_status()
            for line in content.text.splitlines():
                if not line.strip():
                    continue
                item = json.loads(line)
                response = item.get("response") or {}
                try:
                    if response.get("status_code") != 200:
                        raise RuntimeError(f"HTTP {response.get('status_code')}")
                    cache.answers[item["custom_id"]] = answer_text(response["body"])
                    usage = response["body"].get("usage", {})
                    totals["input_tokens"] += usage.get("input_tokens", 0)
                    totals["output_tokens"] += usage.get("output_tokens", 0)
                    totals["saved"] += 1
                except Exception:  # noqa: BLE001 - counted; the prompt stays missing
                    totals["failed"] += 1
            cache.save()
            entry["collected"] = True
            save_state(state)
    print(json.dumps(totals))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("step", choices=("submit", "status", "collect"))
    step = parser.parse_args().step
    {"submit": submit, "status": status, "collect": collect}[step]()


if __name__ == "__main__":
    main()
