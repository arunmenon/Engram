"""Optional prompt trials on synthetic Workbench questions only. Never installed by the API."""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING, Any

from context_graph.domain.query_expansion import build_hyde_prompt, expand_query
from context_graph.ports.errors import RuntimeFencedError
from context_graph.prompt_audit import (
    PromptAuthority,
    PromptDispatch,
    PromptOutcome,
    authorized_dispatch,
    dispatch_scope,
)
from context_graph.retrieval.engine import RetrievalEngine
from context_graph.tenancy import TenantAuthorizationError

if TYPE_CHECKING:
    from context_graph.domain.models import SubgraphQuery
    from context_graph.domain.prompt_revision import PromptRevision
    from context_graph.ports.graph_reads import GraphReads
    from context_graph.ports.intent import IntentClassifier
    from context_graph.ports.llm import LLMClient


class SandboxRetrieval(RetrievalEngine):
    def __init__(
        self,
        graph: GraphReads,
        *,
        intent_classifier: IntentClassifier | None,
        llm_client: LLMClient | None,
        prompt_revision: PromptRevision | None,
        prompt_authority: PromptAuthority,
        hyde_hot_path_timeout: float,
        **kwargs: Any,
    ) -> None:
        super().__init__(graph, **kwargs)
        self._prompt_revision = prompt_revision
        self._prompt_authority = prompt_authority
        self._hyde_hot_path_timeout = hyde_hot_path_timeout
        self._intent_classifier = intent_classifier
        self._llm_client = llm_client

    async def _prepare_query(
        self, query: SubgraphQuery
    ) -> tuple[dict[str, float], list[float] | None, dict[str, str]]:
        # HyDE query expansion (L6) — with configurable timeout
        hot_path_timeout = self._hyde_hot_path_timeout
        query_text_for_embedding = query.query
        generated_passage = False
        if query.use_hyde and self._llm_client is not None:
            try:
                hyde_prompt = build_hyde_prompt(query.query)
                if self._prompt_revision is not None:
                    hyde_prompt = self._prompt_revision.render("hyde", hyde_prompt)
                dispatch = PromptDispatch("hyde", self._prompt_digest)
                if self._prompt_authority:
                    await self._prompt_authority.require(dispatch)
                with dispatch_scope(dispatch):
                    hyde_response = await asyncio.wait_for(
                        self._llm_client.generate_text(hyde_prompt),
                        timeout=hot_path_timeout,
                    )
                if self._prompt_authority:
                    await self._prompt_authority.require(dispatch)
                if hyde_response and hyde_response.strip():
                    query_text_for_embedding = expand_query(query.query, hyde_response)
                    generated_passage = True
                else:
                    PromptOutcome("hyde", "fallback", "no_response", self._prompt_digest).emit()
            except (TenantAuthorizationError, RuntimeFencedError):
                raise
            except TimeoutError:
                PromptOutcome("hyde", "fallback", "timeout", self._prompt_digest).emit()
            except Exception:
                PromptOutcome("hyde", "fallback", "request_failed", self._prompt_digest).emit()
        else:
            reason = "not_requested" if not query.use_hyde else "disabled_or_unavailable"
            PromptOutcome("hyde", "skipped", reason, self._prompt_digest).emit()

        # Embed query text for relevance scoring
        query_embedding = await self._embed_query(query_text_for_embedding)

        if generated_passage:
            reason = "expanded" if query_embedding else "not_applied_no_embedding"
            PromptOutcome("hyde", "generated", reason, self._prompt_digest).emit()

        # Classify intent from the query text — with configurable timeout
        if self._intent_classifier is not None:
            dispatch = PromptDispatch("intent", self._prompt_digest)
            async with authorized_dispatch(self._prompt_authority, dispatch):
                try:
                    inferred_intents = await asyncio.wait_for(
                        self._intent_classifier.classify(query.query),
                        timeout=hot_path_timeout,
                    )
                except TimeoutError:
                    PromptOutcome("intent", "fallback", "outer_timeout", self._prompt_digest).emit()
                    inferred_intents = self._classify(query.query)
        else:
            PromptOutcome("intent", "skipped", "disabled", self._prompt_digest).emit()
            inferred_intents = self._classify(query.query)
        return inferred_intents, query_embedding, {}
