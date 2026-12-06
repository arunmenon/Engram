"""Pinned local text generator shared by both ingestion arms."""

import hashlib
import time

import httpx

MODEL = "qwen2.5:7b-instruct-q4_K_M"
ENDPOINT = "http://127.0.0.1:11777"


class LocalExtractionModel:
    def __init__(self):
        self.calls = []
        self.digest = None

    async def pin(self):
        async with httpx.AsyncClient(trust_env=False) as client:
            response = await client.get(ENDPOINT + "/api/tags")
            response.raise_for_status()
            self.digest = next(row["digest"] for row in response.json()["models"] if row["name"] == MODEL)

    async def generate_text(self, prompt: str) -> str:
        if self.digest is None:
            raise RuntimeError("Pin the extraction model before running a worker")
        start = time.monotonic()
        call = {"model_digest": self.digest, "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest()}
        self.calls.append(call)
        try:
            async with httpx.AsyncClient(timeout=90, trust_env=False) as client:
                result = await client.post(ENDPOINT + "/api/generate", json={
                    "model": MODEL, "prompt": prompt, "stream": False, "format": "json",
                    "options": {"temperature": 0, "seed": 177, "num_predict": 1000},
                })
                result.raise_for_status()
                body = result.json()
                call.update(answer=body["response"], input_tokens=body.get("prompt_eval_count"),
                            output_tokens=body.get("eval_count"), finish=body.get("done_reason"))
                return body["response"]
        except Exception as exc:
            call["error"] = type(exc).__name__
            raise
        finally:
            call["elapsed_ms"] = round((time.monotonic() - start) * 1000)
