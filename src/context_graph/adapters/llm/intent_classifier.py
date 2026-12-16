"""LLM-based intent classifier with keyword fallback.

Uses litellm for multi-provider LLM routing. On any error (timeout,
parse failure, API error), falls back to the keyword-based
classify_intent() function from domain.intent.

Source: ADR-0009 amendment (LLM intent classification)
"""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING, Any

import orjson
import structlog

from context_graph.domain.intent import classify_intent
from context_graph.domain.intent_prompt import build_intent_prompt
from context_graph.domain.models import IntentType
from context_graph.ports.errors import RuntimeFencedError
from context_graph.prompt_audit import PromptDispatch, PromptOutcome
from context_graph.tenancy import TenantAuthorizationError

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable

    from context_graph.domain.prompt_revision import PromptRevision

logger = structlog.get_logger(__name__)

# All valid intent type values for validation
_VALID_INTENTS: set[str] = {
    IntentType.WHY,
    IntentType.WHEN,
    IntentType.WHAT,
    IntentType.RELATED,
    IntentType.GENERAL,
    IntentType.WHO_IS,
    IntentType.HOW_DOES,
    IntentType.PERSONALIZE,
}


class LLMIntentClassifier:
    """LLM-based intent classifier conforming to IntentClassifier protocol.

    On any error, falls back to keyword-based classification.
    """

    def __init__(
        self,
        model_id: str = "gpt-5.2-2025-12-11",
        timeout_seconds: int = 5,
        fallback_on_error: bool = True,
        report_failure: bool = False,
        *,
        prompt_revision: PromptRevision | None = None,
        prompt_digest: str | None = None,
        sandbox_completion: Callable[..., Awaitable[str]] | None = None,
    ) -> None:
        self._sandbox_completion = sandbox_completion
        self._prompt_revision = prompt_revision
        self._prompt_digest = prompt_digest
        self._model_id = model_id
        self._timeout_seconds = timeout_seconds
        self._fallback_on_error = fallback_on_error
        self._report_failure = report_failure

    async def classify(self, query: str) -> dict[str, float]:
        """Classify query intent using LLM with keyword fallback."""
        if not query or not query.strip():
            PromptOutcome("intent", "skipped", "empty_query", self._prompt_digest).emit()
            return {IntentType.GENERAL: 0.5}

        try:
            return await asyncio.wait_for(
                self._classify_with_llm(query),
                timeout=self._timeout_seconds,
            )
        except (TenantAuthorizationError, RuntimeFencedError):
            raise
        except TimeoutError:
            PromptOutcome("intent", "fallback", "timeout", self._prompt_digest).emit()
            if self._report_failure:
                raise
            logger.warning(
                "llm_intent_timeout",
                query_length=len(query),
                timeout=self._timeout_seconds,
            )
            if self._fallback_on_error:
                return classify_intent(query)
            return {IntentType.GENERAL: 0.5}
        except Exception:
            PromptOutcome(
                "intent", "fallback", "request_or_parse_failed", self._prompt_digest
            ).emit()
            if self._report_failure:
                raise
            if self._fallback_on_error:
                return classify_intent(query)
            return {IntentType.GENERAL: 0.5}

    async def _classify_with_llm(self, query: str) -> dict[str, float]:
        """Call the LLM and parse the intent classification response."""
        prompt = build_intent_prompt(query)

        if self._prompt_revision is not None:
            prompt = self._prompt_revision.render("intent", prompt)
        raw_text = await self._complete(prompt)
        if not raw_text:
            PromptOutcome("intent", "fallback", "empty_response", self._prompt_digest).emit()
            if self._report_failure:
                raise ValueError("No usable provider classification")
            return classify_intent(query)

        return self._parse_response(raw_text, query)

    async def _complete(self, prompt: str) -> str | None:

        PromptDispatch("intent", self._prompt_digest).emit(prompt)
        options: dict[str, Any] = dict(
            model=self._model_id,
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"},
            temperature=0.0,
            max_tokens=256,
            timeout=self._timeout_seconds,
        )
        if self._sandbox_completion is not None:
            return await self._sandbox_completion(**options)
        import litellm

        response = await litellm.acompletion(num_retries=0, **options)

        text = response.choices[0].message.content
        return text if isinstance(text, str) else None

    def _parse_response(self, raw_text: str, query: str) -> dict[str, float]:
        """Parse and validate the LLM JSON response."""
        parsed: Any = orjson.loads(raw_text)
        if not isinstance(parsed, dict):
            PromptOutcome("intent", "fallback", "invalid_shape", self._prompt_digest).emit()
            if self._report_failure:
                raise ValueError("No usable provider classification")
            logger.warning("llm_intent_not_dict", response_length=len(raw_text))
            if self._fallback_on_error:
                return classify_intent(query)
            return {IntentType.GENERAL: 0.5}

        # Filter to valid intents with numeric scores
        result: dict[str, float] = {}
        for key, value in parsed.items():
            if (
                key in _VALID_INTENTS
                and isinstance(value, (int, float))
                and not isinstance(value, bool)
                and 0.1 < value <= 1
            ):
                result[key] = float(value)

        if not result:
            PromptOutcome("intent", "fallback", "no_valid_intent", self._prompt_digest).emit()
            if self._report_failure:
                raise ValueError("No usable provider classification")
            return classify_intent(query)

        # Normalize so max confidence = 1.0
        PromptOutcome("intent", "generated", "validated", self._prompt_digest).emit()
        return _normalize_scores(result)


def _normalize_scores(scores: dict[str, float]) -> dict[str, float]:
    """Normalize confidence scores so the maximum is 1.0."""
    if not scores:
        return scores
    max_score = max(scores.values())
    if max_score <= 0:
        return scores
    return {k: round(v / max_score, 4) for k, v in scores.items()}
