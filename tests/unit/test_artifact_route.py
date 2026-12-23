"""``POST /v1/query/artifacts`` request checks and timeout (ADR-0018 phase 2 review)."""

from __future__ import annotations

import asyncio
from typing import Any

import httpx
import pytest
from fastapi import FastAPI

from context_graph.api.routes.artifacts import router
from context_graph.domain.models import AtlasResponse
from context_graph.ontology import load_registry
from context_graph.settings import Settings


class SlowRetriever:
    intents = ["trace", "completeness"]

    def __init__(self, delay_s: float) -> None:
        self.delay_s = delay_s
        self.queries: list[Any] = []

    async def retrieve(self, query: Any) -> AtlasResponse:
        self.queries.append(query)
        await asyncio.sleep(self.delay_s)
        return AtlasResponse()


def _app(
    monkeypatch: pytest.MonkeyPatch, delay_s: float, timeout_ms: int = 50
) -> tuple[FastAPI, SlowRetriever]:
    monkeypatch.setenv("CG_QUERY_DEFAULT_TIMEOUT_MS", str(timeout_ms))
    app = FastAPI()
    app.include_router(router, prefix="/v1")
    retriever = SlowRetriever(delay_s)
    app.state.artifacts = retriever
    app.state.settings = Settings()
    app.state.ontology = load_registry(["pdlc"])
    app.state.eval_pending = _Pending(frozenset())
    return app, retriever


class _Pending:
    def __init__(self, packs: frozenset[str], delay_s: float = 0.0) -> None:
        self._packs = packs
        self._delay_s = delay_s

    async def packs(self) -> frozenset[str]:
        await asyncio.sleep(self._delay_s)
        return self._packs


async def _post(app: FastAPI, body: dict[str, Any]) -> httpx.Response:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        return await client.post("/v1/query/artifacts", json=body)


async def test_timeout_is_504(monkeypatch: pytest.MonkeyPatch) -> None:
    app, _retriever = _app(monkeypatch, delay_s=1.0)
    response = await _post(app, {"query": "trace PAY-1"})
    assert response.status_code == 504


async def test_slow_eligibility_lookup_is_504_and_retrieval_never_starts(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    app, retriever = _app(monkeypatch, delay_s=0.0)
    app.state.eval_pending = _Pending(frozenset(), delay_s=1.0)
    response = await _post(app, {"query": "trace PAY-1"})
    assert response.status_code == 504
    assert retriever.queries == []


async def test_eligibility_and_retrieval_share_one_budget(monkeypatch: pytest.MonkeyPatch) -> None:
    # Each step alone fits the 600 ms limit with room to spare; together they do not.
    app, retriever = _app(monkeypatch, delay_s=0.4, timeout_ms=600)
    app.state.eval_pending = _Pending(frozenset(), delay_s=0.4)
    response = await _post(app, {"query": "trace PAY-1"})
    assert response.status_code == 504
    assert len(retriever.queries) == 1  # retrieval did start, then ran out of the shared budget


@pytest.mark.parametrize(
    "body",
    [
        {"query": "   "},
        {"query": "trace", "seed_nodes": ["Change:a|1"]},  # unknown field
        {"query": "x" * 3000},
        {"query": "trace", "seed_node_ids": [f"Change:a|{n}" for n in range(51)]},
        {"query": "trace", "intent": "nonsense"},
    ],
)
async def test_invalid_requests_are_422(
    monkeypatch: pytest.MonkeyPatch, body: dict[str, Any]
) -> None:
    app, retriever = _app(monkeypatch, delay_s=0.0)
    assert (await _post(app, body)).status_code == 422
    assert retriever.queries == []


async def test_query_is_stripped(monkeypatch: pytest.MonkeyPatch) -> None:
    app, retriever = _app(monkeypatch, delay_s=0.0)
    assert (await _post(app, {"query": "  trace PAY-1 "})).status_code == 200
    assert retriever.queries[0].query == "trace PAY-1"


async def test_a_pending_packs_weights_are_not_used(monkeypatch: pytest.MonkeyPatch) -> None:
    """Decision 10: until its evaluation set passes, a pack's intents are refused or skipped."""
    app, retriever = _app(monkeypatch, delay_s=0)
    app.state.eval_pending = _Pending(frozenset({"pdlc"}))
    asked = await _post(app, {"query": "trace PAY-1", "intent": "trace"})
    assert asked.status_code == 409
    assert "evaluate --record" in asked.json()["detail"]
    assert (await _post(app, {"query": "trace PAY-1"})).status_code == 200
    assert retriever.queries[-1].exclude_packs == frozenset({"pdlc"})

    monkeypatch.setenv("CG_ONTOLOGY_SERVE_UNEVALUATED", "true")
    app.state.settings = Settings()
    assert (await _post(app, {"query": "trace PAY-1", "intent": "trace"})).status_code == 200
    assert retriever.queries[-1].exclude_packs == frozenset()


async def test_explicit_empty_selection_fails_before_retrieval(monkeypatch):
    app, retriever = _app(monkeypatch, delay_s=0)
    response = await _post(app, {"query": "trace", "seed_mode": "explicit"})
    assert response.status_code == 422
    assert response.json()["reason"] == "empty"
    assert not retriever.queries


async def test_seed_mode_forwarded_and_resolution_error_is_typed(monkeypatch):
    from context_graph.retrieval.artifacts import UnresolvedSeedsError

    app, retriever = _app(monkeypatch, delay_s=0)
    assert (await _post(app, {"query": "trace"})).status_code == 200
    assert retriever.queries[-1].seed_mode == "discover"
    body = {"query": "trace", "seed_mode": "explicit", "seed_node_ids": ["Change:absent|9"]}
    assert (await _post(app, body)).status_code == 200
    assert retriever.queries[-1].seed_mode == "explicit"

    async def fail(query):
        raise UnresolvedSeedsError(list(query.seed_node_ids), "missing")

    monkeypatch.setattr(retriever, "retrieve", fail)
    response = await _post(app, body)
    assert response.status_code == 422
    assert response.json()["unresolved_seed_ids"] == body["seed_node_ids"]
    assert response.json()["reason"] == "missing"
    assert (await _post(app, dict(body, seed_mode="strict"))).status_code == 422


async def test_real_retriever_route_preserves_discovery_and_rejects_missing_explicit(monkeypatch):
    from tests.unit.test_resolved_artifact_seeds import retriever as real_retriever

    app, _ = _app(monkeypatch, delay_s=0)
    app.state.artifacts = await real_retriever()
    # Enough time for the actual traversal; this is not the timeout test.
    monkeypatch.setenv("CG_QUERY_DEFAULT_TIMEOUT_MS", "5000")
    app.state.settings = Settings()
    body = {"query": "trace APP-42", "seed_node_ids": ["Change:absent|9"]}
    legacy = await _post(app, body)
    assert legacy.status_code == 200
    assert legacy.json()["meta"]["seed_strategy"] == "artifact_seeds"
    assert "WorkItem:jira|APP-42" in legacy.json()["nodes"]
    strict = await _post(app, dict(body, seed_mode="explicit"))
    assert strict.status_code == 422
    assert strict.json()["unresolved_seed_ids"] == body["seed_node_ids"]


async def test_pending_pack_does_not_discover_its_own_key():
    from context_graph.retrieval.artifacts import ArtifactQuery
    from tests.unit.test_resolved_artifact_seeds import retriever

    service = await retriever()
    query = dict(query="APP-42", max_nodes=20)
    eligible = await service.retrieve(ArtifactQuery(**query))
    pending = await service.retrieve(ArtifactQuery(**query, exclude_packs=frozenset({"pdlc"})))
    assert "WorkItem:jira|APP-42" in eligible.nodes
    assert "WorkItem:jira|APP-42" not in pending.nodes


async def test_pending_explicit_intent_is_refused_by_service():
    from context_graph.retrieval.artifacts import ArtifactQuery
    from tests.unit.test_resolved_artifact_seeds import retriever

    service = await retriever()
    with pytest.raises(ValueError, match="pending"):
        await service.retrieve(
            ArtifactQuery(query="APP-42", intent="trace", exclude_packs=frozenset({"pdlc"}))
        )


async def test_pending_contribution_to_another_packs_edge(monkeypatch):
    from context_graph.domain.ontology import OntologyRegistry, Pack
    from context_graph.retrieval.artifacts import ArtifactQuery, ArtifactRetriever
    from tests.unit.test_resolved_artifact_seeds import retriever

    stable = await retriever()
    extra = Pack.model_validate(
        {
            "pack": {"name": "pending", "version": "1.0.0", "requires": ["pdlc>=1.0"]},
            "retrieval": {
                "core_intent_weights": {"why": {"OWNED_BY": 71}},
                "intents": {
                    "extra": {
                        "keywords": ["novel", "second", "third"],
                        "weights": {"IMPLEMENTS": 99},
                    }
                },
            },
        }
    )
    registry = OntologyRegistry([*stable._registry.packs, extra])
    service = ArtifactRetriever(
        stable._graph,
        registry,
        default_max_depth=5,
        seed_limit=20,
        neighbor_limit=100,
        provenance_source="memory",
    )
    original = service._traverse
    observed = []

    async def capture(result, weights, direction, depth, max_nodes, second_hop=None):
        observed.append(weights.copy())
        await original(result, weights, direction, depth, max_nodes, second_hop)

    monkeypatch.setattr(service, "_traverse", capture)
    for text in ("novel APP-42", "why novel second third APP-42"):
        control = await stable.retrieve(ArtifactQuery(query=text))
        actual = await service.retrieve(
            ArtifactQuery(query=text, exclude_packs=frozenset({"pending"}))
        )
        assert actual.meta.inferred_intents == control.meta.inferred_intents
        assert set(actual.nodes) == set(control.nodes)
        assert "Change:acme/payments|7" in actual.nodes
        names = control.meta.inferred_intents or dict.fromkeys(stable.intents, 1.0)
        assert observed[-1]["IMPLEMENTS"] == stable._intents.edge_weights(names)["IMPLEMENTS"]
        assert observed[-1].get("OWNED_BY") == stable._intents.edge_weights(names).get("OWNED_BY")


async def test_explicit_core_intent_without_eligible_artifact_contribution(monkeypatch):
    from tests.unit.test_resolved_artifact_seeds import retriever

    app, _ = _app(monkeypatch, delay_s=0)
    app.state.artifacts = await retriever()
    app.state.eval_pending = _Pending(frozenset({"pdlc"}))
    result = await _post(app, {"query": "why APP-42", "intent": "why"})
    assert result.status_code == 409
    assert "pending" in result.json()["detail"]


async def test_pending_pack_explicit_lookup_still_applies_admission():
    from context_graph.ports.pack_graph import NodeRef, NodeWrite
    from context_graph.retrieval.artifacts import ArtifactQuery
    from tests.unit.test_resolved_artifact_seeds import retriever

    service = await retriever()
    ident = "Change:acme/payments|7"
    params = dict(
        query="lookup",
        seed_node_ids=(ident,),
        seed_mode="explicit",
        exclude_packs=frozenset({"pdlc"}),
        include_untrusted=True,
    )
    assert ident in (await service.retrieve(ArtifactQuery(**params))).nodes
    await service._graph.upsert_nodes(
        [NodeWrite(NodeRef("Change", ident), {"source_trust": "untrusted"})]
    )
    assert (await service.retrieve(ArtifactQuery(**params))).nodes[
        ident
    ].retrieval_reason == "untrusted"
