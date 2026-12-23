"""Artifact queries over ontology pack types (ADR-0018 phase 2).

``POST /v1/query/artifacts`` answers questions about the artifacts packs
add (PDLC: tickets, changes, requirements, decisions, incidents, ...)
with ``ArtifactRetriever``: intent from the pack keywords (or given),
seeds from keys in the question (or given node ids), bounded traversal
over the intent's weighted edges, the packs' admission rules, and set
differences for completeness questions. Responses use the Atlas pattern.
"""

from __future__ import annotations

import asyncio
import time
from typing import TYPE_CHECKING, Literal

from fastapi import APIRouter, Request
from fastapi.responses import ORJSONResponse
from pydantic import BaseModel, ConfigDict, Field

from context_graph.domain.ontology import OPEN_PACKS
from context_graph.ports.deadlines import read_budget, remaining_read_seconds
from context_graph.retrieval.artifacts import (
    AmbiguousSeedError,
    ArtifactQuery,
    PendingIntentError,
    UnresolvedSeedsError,
)

if TYPE_CHECKING:
    from context_graph.domain.ontology import OntologyRegistry
    from context_graph.retrieval.artifacts import ArtifactRetriever
    from context_graph.settings import Settings

router = APIRouter(tags=["query"])


class ArtifactQueryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query: str = Field(min_length=1)
    seed_node_ids: list[str] = Field(default_factory=list)
    seed_mode: Literal["discover", "explicit"] = "discover"
    intent: str | None = None
    # A curated task id from a pack's ``retrieval.tasks``, in place of ``intent``
    task: str | None = None
    # Domain packs this question is about; the others' intents, tasks and edge
    # weights are not used. Omitted: every active pack
    selected_packs: list[str] | None = Field(default=None, min_length=1)
    max_depth: int | None = Field(default=None, ge=1)
    max_nodes: int | None = Field(default=None, ge=1)
    # Untrusted items without trusted corroboration, marked ``untrusted``
    include_untrusted: bool = False


def _invalid(detail: str) -> ORJSONResponse:
    return ORJSONResponse(status_code=422, content={"detail": detail})


def _timed_out(timeout_ms: int) -> ORJSONResponse:
    return ORJSONResponse(status_code=504, content={"detail": f"query exceeded {timeout_ms} ms"})


def _need(registry: OntologyRegistry, chosen: str | None, pack: str) -> str:
    own = chosen is not None and registry.intents[chosen].pack == pack
    return f"{'belongs to' if own else 'needs'} pack {pack!r}"


@router.post("/query/artifacts")
async def query_artifacts(body: ArtifactQueryRequest, request: Request) -> ORJSONResponse:
    retriever: ArtifactRetriever = request.app.state.artifacts
    settings: Settings = request.app.state.settings
    limits = settings.query
    ontology = settings.ontology
    if body.seed_mode == "explicit" and not body.seed_node_ids:
        error = UnresolvedSeedsError([], "empty")
        return ORJSONResponse(
            status_code=422,
            content={
                "detail": str(error),
                "reason": error.reason,
                "unresolved_seed_ids": [],
            },
        )
    query = body.query.strip()
    if not query:
        return _invalid("query is empty")
    if len(query) > ontology.retrieval_max_query_length:
        return _invalid(f"query is at most {ontology.retrieval_max_query_length} characters")
    if len(body.seed_node_ids) > ontology.retrieval_max_seed_ids:
        return _invalid(f"seed_node_ids has at most {ontology.retrieval_max_seed_ids} ids")
    if body.intent is not None and body.intent not in retriever.intents:
        return _invalid(f"intent must be one of {sorted(retriever.intents)}")
    if body.task is not None and body.intent is not None:
        return _invalid("give an intent or a task, not both")
    if body.task is not None and body.task not in retriever.tasks:
        return _invalid(f"task must be one of {sorted(retriever.tasks)}")
    registry: OntologyRegistry = request.app.state.ontology
    domain_packs = {pack.name for pack in registry.packs if pack.name not in OPEN_PACKS}
    unselected: frozenset[str] = frozenset()
    if body.selected_packs is not None:
        unknown = sorted(set(body.selected_packs) - domain_packs)
        if unknown:
            return _invalid(
                f"selected_packs names {unknown}; the active domain packs are "
                f"{sorted(domain_packs)}"
            )
        unselected = frozenset(domain_packs - set(body.selected_packs))
    chosen = body.task if body.task is not None else body.intent
    kind = "task" if body.task is not None else "intent"
    # A task may start at, or follow links of, another pack: without that pack it
    # could only answer "nothing found", so it is refused like its own pack's absence
    needed: list[str] = []
    if body.task is not None:
        needed = sorted(registry.packs_of_task(body.task))
    elif chosen is not None:
        needed = [registry.intents[chosen].pack]
    left_out = next((pack for pack in needed if pack in unselected), None)
    if left_out is not None:
        return _invalid(
            f"{kind} {chosen!r} {_need(registry, chosen, left_out)}, "
            "which selected_packs leaves out"
        )
    # Decision 10: packs whose evaluation set has not passed on this graph
    # One budget for the whole request: this lookup reads graph state on a cache miss,
    # so it counts against the same limit as the retrieval below (#32).
    budget_seconds = limits.default_timeout_ms / 1000.0
    request_started = time.monotonic()
    pending: frozenset[str] = frozenset()
    if not ontology.serve_unevaluated:
        try:
            with read_budget(budget_seconds, "artifact_eligibility"):
                # The time left, so a shorter budget set around this route still applies.
                pending = await asyncio.wait_for(
                    request.app.state.eval_pending.packs(), remaining_read_seconds()
                )
        except TimeoutError:
            return _timed_out(limits.default_timeout_ms)
    waiting = next((pack for pack in needed if pack in pending), None)
    if waiting is not None:
        readiness = getattr(request.app.state.eval_pending, "readiness", None)
        remedy = (
            readiness["next_action"]
            if readiness
            else (
                "run python -m context_graph.ontology evaluate --record "
                "(or set CG_ONTOLOGY_SERVE_UNEVALUATED=true in development)"
            )
        )
        return ORJSONResponse(
            status_code=409,
            content={
                "detail": f"{kind} {chosen!r} {_need(registry, chosen, waiting)}, whose evaluation "
                f"set is not eligible on this graph; {remedy}"
            },
        )
    if body.max_depth is not None and body.max_depth > limits.max_max_depth:
        return _invalid(f"max_depth is at most {limits.max_max_depth}")
    if body.max_nodes is not None and body.max_nodes > limits.max_max_nodes:
        return _invalid(f"max_nodes is at most {limits.max_max_nodes}")
    try:
        # The same budget reaches the storage client, so a read still running when
        # the request gives up is ended by the backend instead of left to finish (#32).
        remaining_seconds = budget_seconds - (time.monotonic() - request_started)
        if remaining_seconds <= 0:
            return _timed_out(limits.default_timeout_ms)
        with read_budget(remaining_seconds, "artifact_retrieve"):
            response = await asyncio.wait_for(
                retriever.retrieve(
                    ArtifactQuery(
                        query=query,
                        seed_node_ids=tuple(body.seed_node_ids),
                        seed_mode=body.seed_mode,
                        intent=body.intent,
                        task=body.task,
                        unselected_packs=unselected,
                        max_depth=body.max_depth,
                        max_nodes=body.max_nodes or limits.default_max_nodes,
                        include_untrusted=body.include_untrusted,
                        exclude_packs=pending,
                    )
                ),
                timeout=remaining_read_seconds(),
            )
    except PendingIntentError as exc:
        return ORJSONResponse(status_code=409, content={"detail": str(exc)})
    except AmbiguousSeedError as exc:
        return ORJSONResponse(
            status_code=422,
            content={
                "detail": str(exc),
                "reason": "ambiguous",
                "unresolved_seed_ids": [],
                "candidate_ids": exc.candidates,
                "candidates_truncated": exc.candidates_truncated,
            },
        )
    except UnresolvedSeedsError as exc:
        return ORJSONResponse(
            status_code=422,
            content={
                "detail": str(exc),
                "reason": exc.reason,
                "unresolved_seed_ids": exc.unresolved,
            },
        )
    except TimeoutError:
        return _timed_out(limits.default_timeout_ms)
    return ORJSONResponse(content=response.model_dump(mode="json"))
