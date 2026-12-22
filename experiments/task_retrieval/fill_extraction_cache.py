"""Fill ``cache/extraction-responses.jsonl`` with the model's answers (needs OPENAI_API_KEY).

A first pass runs the whole pipeline with a model stand-in that records each
prompt the extraction worker sends. Prompts that are not cached yet are then
sent to the model, several at a time, and the answers are saved. Run it again
after changing the events, the packs or the extraction proposals; with nothing
changed it makes no call.

Run: ``python experiments/task_retrieval/fill_extraction_cache.py [--concurrency 16]``
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys

import httpx

os.environ["EXPERIMENT_BACKEND"] = "memory"  # prompts are collected off any real store

from pipeline import MODEL_CONFIG, ExtractionCache, PromptCollector, experiment  # noqa: E402


def answer_text(result: dict) -> str:
    if result.get("model") != MODEL_CONFIG["model"] or result.get("status") != "completed":
        raise RuntimeError("response is incomplete or from another model")
    text = "".join(
        content["text"]
        for item in result["output"]
        for content in item.get("content", [])
        if content["type"] == "output_text"
    )
    proposal = json.loads(text)
    if not all(isinstance(proposal.get(name), list) for name in ("nodes", "links")):
        raise RuntimeError("answer is not an extraction proposal")
    return text


async def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--concurrency", type=int, default=16)
    parser.add_argument("--dry-run", action="store_true", help="count missing prompts only")
    args = parser.parse_args()

    collector = PromptCollector()
    async with experiment(collector):
        pass
    cache = ExtractionCache()
    missing = {key: prompt for key, prompt in collector.prompts.items() if key not in cache.answers}
    stale = sorted(set(cache.answers) - set(collector.prompts))
    print(
        json.dumps(
            {
                "prompts": len(collector.prompts),
                "cached": len(collector.prompts) - len(missing),
                "missing": len(missing),
                "cached_but_unused": len(stale),
                "prompt_bytes_missing": sum(len(p.encode()) for p in missing.values()),
            }
        )
    )
    if args.dry_run or not missing:
        return 0
    if "OPENAI_API_KEY" not in os.environ:
        print("OPENAI_API_KEY is not set", file=sys.stderr)
        return 1

    usage = {"input_tokens": 0, "output_tokens": 0, "calls": 0, "failed": 0}
    gate = asyncio.Semaphore(args.concurrency)
    body = {key: value for key, value in MODEL_CONFIG.items() if key != "endpoint"}

    async with httpx.AsyncClient(
        headers={"Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}"},
        timeout=90,
        trust_env=False,
    ) as client:

        async def fetch(key: str, prompt: str) -> None:
            async with gate:
                for attempt in range(4):
                    if usage.get("out_of_credit"):
                        return
                    try:
                        response = await client.post(
                            MODEL_CONFIG["endpoint"], json=body | {"input": prompt}
                        )
                        if response.status_code == 429 and "insufficient_quota" in response.text:
                            # no credit left: retrying cannot help, keep what is cached
                            usage["out_of_credit"] = 1
                            return
                        if response.status_code in (429, 500, 502, 503, 504):
                            raise RuntimeError(f"HTTP {response.status_code}")
                        response.raise_for_status()
                        result = response.json()
                        cache.answers[key] = answer_text(result)
                        usage["calls"] += 1
                        usage["input_tokens"] += result.get("usage", {}).get("input_tokens", 0)
                        usage["output_tokens"] += result.get("usage", {}).get("output_tokens", 0)
                        return
                    except Exception as error:  # noqa: BLE001 - retried, then counted
                        last = error
                        await asyncio.sleep(2 * (attempt + 1))
                usage["failed"] += 1
                print(
                    f"failed {key[:12]}: {type(last).__name__}: {str(last)[:120]}", file=sys.stderr
                )

        pending = list(missing.items())
        for start in range(0, len(pending), 500):
            await asyncio.gather(
                *(fetch(key, prompt) for key, prompt in pending[start : start + 500])
            )
            cache.save()
            if usage.get("out_of_credit"):
                print("stopped: the account has no credit left", file=sys.stderr)
                break
            print(
                json.dumps({"done": min(start + 500, len(pending)), "of": len(pending), **usage}),
                flush=True,
            )
    for key in stale:
        cache.answers.pop(key, None)
    cache.save()
    return 1 if usage["failed"] else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
