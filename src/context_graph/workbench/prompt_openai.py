"""Explicit, isolated OpenAI transport for sandbox comparison only."""

from __future__ import annotations

import hashlib
from typing import TYPE_CHECKING, Any

import httpx
from openai import AsyncOpenAI

if TYPE_CHECKING:
    from collections.abc import Callable

MODEL = "gpt-5.2-2025-12-11"


class OpenAISandbox:
    def __init__(self, key: str, *, transport: httpx.MockTransport | None = None):
        if not key.strip():
            raise ValueError("Missing sandbox credential")
        self.mode = "simulated-openai" if transport is not None else "openai"
        self.check_authority: Callable[[], None] | None = None
        self.before_call: Callable[[], None] | None = None
        self.attempts = 0
        self.receipts: list[dict[str, Any]] = []
        self.client = AsyncOpenAI(
            api_key=key,
            base_url="https://api.openai.com/v1",
            max_retries=0,
            http_client=httpx.AsyncClient(
                trust_env=False, follow_redirects=False, transport=transport
            ),
        )

    async def __aenter__(self) -> OpenAISandbox:
        return self

    async def __aexit__(self, *args: Any) -> None:
        await self.client.close()

    async def complete(
        self,
        *,
        model: str,
        messages: list[dict[str, str]],
        max_tokens: int,
        temperature: float,
        timeout: float,
        response_format: dict[str, str] | None = None,
    ) -> str:
        if model != MODEL:
            raise ValueError("Unexpected sandbox model")
        options: dict[str, Any] = dict(
            model=model,
            messages=messages,
            max_completion_tokens=max_tokens,
            temperature=temperature,
            timeout=timeout,
            store=False,
            reasoning_effort="none",
        )
        if response_format:
            options["response_format"] = response_format
        if self.before_call:
            self.before_call()
        self.attempts += 1
        response = await self.client.chat.completions.create(**options)
        if (
            response.model != model
            or not response.id
            or len(response.choices) != 1
            or response.choices[0].finish_reason != "stop"
            or not response.choices[0].message.content
            or response.choices[0].message.refusal
            or not response.usage
        ):
            raise ValueError("Unverified or incomplete completion")
        content: str = response.choices[0].message.content
        self.receipts.append(
            dict(
                model=model,
                request_digest="sha256:"
                + hashlib.sha256(messages[0]["content"].encode()).hexdigest(),
                completion_digest=hashlib.sha256(response.id.encode()).hexdigest(),
                output_digest=hashlib.sha256(content.encode()).hexdigest(),
                prompt_tokens=response.usage.prompt_tokens,
                completion_tokens=response.usage.completion_tokens,
            )
        )
        return content
