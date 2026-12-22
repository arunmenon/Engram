"""RetrievalEngine over in-memory ports (ADR-0019 C3, C4).

The engine imports no backend: these tests run it on plain-Python fakes of
GraphReads, KeywordIndex and VectorIndex.
"""

from __future__ import annotations

import base64
from datetime import UTC, datetime, timedelta
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest

from context_graph.adapters.search import EventStoreKeywordIndex, GraphVectorIndex
from context_graph.domain.models import LineageQuery, SubgraphQuery
from context_graph.domain.pagination import encode_cursor
from context_graph.ports.search import SearchHit
from context_graph.retrieval import RetrievalEngine
from context_graph.settings import DecaySettings


def _event(event_id: str, minutes_ago: int = 0, session_id: str = "s1") -> dict[str, Any]:
    occurred = datetime.now(UTC) - timedelta(minutes=minutes_ago)
    return {
        "event_id": event_id,
        "event_type": "tool.execute",
        "occurred_at": occurred.isoformat(),
        "session_id": session_id,
        "agent_id": "agent-1",
        "trace_id": "trace-1",
        "global_position": f"{minutes_ago}-0",
        "importance_score": 5,
    }


class FakeGraphReads:
    """In-memory GraphReads."""

    def __init__(self, events: list[dict[str, Any]]) -> None:
        self.events = {e["event_id"]: e for e in events}
        self.edges: list[tuple[str, str, str]] = []
        self.seed_calls: list[str] = []
        self.accessed: list[str] = []

    async def seed_events(self, strategy, session_id, limit, *, timeout_s=None):
        self.seed_calls.append(strategy)
        if strategy != "general":
            return []
        ordered = sorted(self.events.values(), key=lambda e: e["occurred_at"], reverse=True)
        return [e for e in ordered if e["session_id"] == session_id][:limit]

    async def get_event_nodes(self, event_ids, *, timeout_s=None):
        return [self.events[i] for i in event_ids if i in self.events]

    async def cross_session_entity_events(self, session_id, limit, *, timeout_s=None):
        return []

    async def event_neighbors(self, event_ids, neighbor_limit, *, timeout_s=None):
        rows = []
        for source, target, edge_type in self.edges:
            if source in event_ids:
                rows.append(
                    {
                        "seed_event_id": source,
                        "rel_type": edge_type,
                        "rel_props": {},
                        "neighbor_labels": ["Event"],
                        "neighbor_props": self.events[target],
                        "neighbor_event_id": target,
                        "neighbor_entity_id": None,
                        "neighbor_summary_id": None,
                    }
                )
        return rows[:neighbor_limit]

    async def session_events_page(self, session_id, limit, *, after=None, timeout_s=None):
        session = [e for e in self.events.values() if e["session_id"] == session_id]
        if after is None:
            return sorted(session, key=lambda e: e["occurred_at"], reverse=True)[:limit]
        ordered = sorted(session, key=lambda e: (e["occurred_at"], e["event_id"]))
        return [e for e in ordered if (e["occurred_at"], e["event_id"]) > after][:limit]

    async def session_edges(self, session_id, event_ids, *, timeout_s=None):
        return [
            {"source": s, "target": t, "edge_type": k, "props": {}}
            for s, t, k in self.edges
            if s in event_ids and t in event_ids
        ]

    async def lineage_chains(self, node_id, max_depth, max_nodes, *, timeout_s=None):
        chains = []
        for source, target, edge_type in self.edges:
            if source == node_id and edge_type == "CAUSED_BY":
                chains.append(
                    {
                        "nodes": [self.events[source], self.events[target]],
                        "edges": [{"source": source, "target": target, "properties": {}}],
                    }
                )
        return chains[:max_nodes]

    async def record_access(self, event_ids, accessed_at):
        self.accessed.extend(event_ids)


class FakeKeywordIndex:
    def __init__(self, ids: list[str]) -> None:
        self.ids = ids

    @property
    def scores_are_native(self) -> bool:
        return False

    async def search(self, text, *, session_id=None, limit=50):
        return [SearchHit(id=i, rank=r, score=1.0 / (r + 1)) for r, i in enumerate(self.ids)]


def _engine(graph: FakeGraphReads, **kwargs: Any) -> RetrievalEngine:
    return RetrievalEngine(graph, decay=DecaySettings(), **kwargs)


class TestSubgraph:
    @pytest.mark.asyncio()
    async def test_fuses_graph_and_keyword_seeds_and_expands(self) -> None:
        graph = FakeGraphReads([_event("evt-1", 1), _event("evt-2", 2), _event("evt-3", 3)])
        graph.edges.append(("evt-1", "evt-3", "FOLLOWS"))
        engine = _engine(graph, keyword_index=FakeKeywordIndex(["evt-2"]))

        response = await engine.get_subgraph(
            SubgraphQuery(query="what happened", session_id="s1", agent_id="a1")
        )

        assert set(response.nodes) == {"evt-1", "evt-2", "evt-3"}
        assert response.meta.retrieval_channels == {"graph": 3, "vector": 0, "bm25": 1}
        assert response.nodes["evt-3"].retrieval_reason in {"direct", "proactive"}
        assert sorted(graph.accessed) == ["evt-1", "evt-2", "evt-3"]

    @pytest.mark.asyncio()
    async def test_uuid_events_record_access_only_on_returned_page(self) -> None:
        first = "b3904ad4-50ea-4544-9091-3425362a25ba"
        second = "a62cf989-512a-439c-8af9-4399063899ea"
        graph = FakeGraphReads([_event(first), _event(second, 2), _event("outside", 0, "other")])
        graph.edges.append((first, second, "FOLLOWS"))
        engine = _engine(graph)
        query = SubgraphQuery(query="what happened", session_id="s1", agent_id="a1", max_nodes=1)
        response = await engine.get_subgraph(query)
        assert set(response.nodes) == {second}
        assert graph.accessed == [second]
        await engine.get_subgraph(query)
        assert graph.accessed == [second, second]
        assert response.pagination.cursor is not None
        await engine.get_subgraph(query.model_copy(update={"cursor": response.pagination.cursor}))
        assert graph.accessed == [second, second, first]

    @pytest.mark.asyncio()
    async def test_event_vector_channel_seeds_the_nearest_events(self) -> None:
        graph = FakeGraphReads([_event("evt-1", 1), _event("evt-elsewhere", 2, session_id="s2")])
        embedder = MagicMock()
        embedder.embed_text = AsyncMock(return_value=[1.0, 0.0])
        event_vectors = MagicMock()
        event_vectors.nearest = AsyncMock(
            return_value=[SearchHit(id="evt-elsewhere", rank=0, score=0.9)]
        )
        engine = _engine(
            graph,
            embedding_service=embedder,
            event_vector_index=event_vectors,
            event_vector_threshold=0.7,
        )

        response = await engine.get_subgraph(
            SubgraphQuery(query="what happened", session_id="s1", agent_id="a1")
        )

        assert "evt-elsewhere" in response.nodes
        assert response.meta.retrieval_channels["event_vector"] == 1
        event_vectors.nearest.assert_awaited_once_with(
            [1.0, 0.0], session_id="s1", top_k=10, threshold=0.7
        )

    @pytest.mark.asyncio()
    async def test_event_vector_channel_needs_a_query_embedding(self) -> None:
        graph = FakeGraphReads([_event("evt-1")])
        event_vectors = MagicMock()
        event_vectors.nearest = AsyncMock(return_value=[])
        engine = _engine(graph, event_vector_index=event_vectors)

        response = await engine.get_subgraph(
            SubgraphQuery(query="what happened", session_id="s1", agent_id="a1")
        )

        assert response.meta.retrieval_channels["event_vector"] == 0
        event_vectors.nearest.assert_not_awaited()

    @pytest.mark.asyncio()
    async def test_strategy_without_results_falls_back_to_general(self) -> None:
        graph = FakeGraphReads([_event("evt-1")])
        engine = _engine(graph)
        await engine.get_subgraph(
            SubgraphQuery(query="why did it fail", session_id="s1", agent_id="a1")
        )
        assert graph.seed_calls[-1] == "general"
        assert len(graph.seed_calls) == 2

    @pytest.mark.asyncio()
    async def test_failing_keyword_channel_is_skipped(self) -> None:
        graph = FakeGraphReads([_event("evt-1")])
        broken = MagicMock()
        broken.search = AsyncMock(side_effect=RuntimeError("index down"))
        engine = _engine(graph, keyword_index=broken)
        response = await engine.get_subgraph(
            SubgraphQuery(query="anything", session_id="s1", agent_id="a1")
        )
        assert "evt-1" in response.nodes
        assert response.meta.retrieval_channels["bm25"] == 0

    @pytest.mark.asyncio()
    async def test_provenance_names_event_log_backend(self) -> None:
        graph = FakeGraphReads([_event("evt-1")])
        engine = _engine(graph, provenance_source="spanner")
        response = await engine.get_subgraph(
            SubgraphQuery(query="anything", session_id="s1", agent_id="a1")
        )
        assert response.nodes["evt-1"].provenance.source == "spanner"


class TestContext:
    @pytest.mark.asyncio()
    async def test_pages_with_keyset_cursor(self) -> None:
        events = [_event(f"evt-{i}", minutes_ago=10 - i) for i in range(5)]
        graph = FakeGraphReads(events)
        graph.edges.append(("evt-3", "evt-4", "FOLLOWS"))
        engine = _engine(graph)

        first = await engine.get_context("s1", max_nodes=2)
        assert len(first.nodes) == 2
        assert first.pagination.has_more is True
        assert first.pagination.cursor is not None

        cursor = encode_cursor(events[1]["occurred_at"], "evt-1")
        second = await engine.get_context("s1", max_nodes=10, cursor=cursor)
        assert set(second.nodes) == {"evt-2", "evt-3", "evt-4"}
        assert [(e.source, e.target) for e in second.edges] == [("evt-3", "evt-4")]


class TestLineage:
    @pytest.mark.asyncio()
    async def test_follows_caused_by_chains(self) -> None:
        graph = FakeGraphReads([_event("evt-1"), _event("evt-0", 5)])
        graph.edges.append(("evt-1", "evt-0", "CAUSED_BY"))
        engine = _engine(graph)

        response = await engine.get_lineage(LineageQuery(node_id="evt-1", max_depth=3))
        assert set(response.nodes) == {"evt-1", "evt-0"}
        assert response.edges[0].edge_type == "CAUSED_BY"

    @pytest.mark.asyncio()
    async def test_offset_cursor_skips_chains(self) -> None:
        graph = FakeGraphReads([_event("evt-1"), _event("evt-0", 5)])
        graph.edges.append(("evt-1", "evt-0", "CAUSED_BY"))
        engine = _engine(graph)
        cursor = base64.urlsafe_b64encode(b"1").decode()
        response = await engine.get_lineage(
            LineageQuery(node_id="evt-1", max_depth=3, cursor=cursor)
        )
        assert response.nodes == {}


class TestSearchAdapters:
    @pytest.mark.asyncio()
    async def test_keyword_index_rank_scores_in_unit_range(self) -> None:
        store = AsyncMock()
        store.search_bm25.return_value = [MagicMock(event_id="a"), MagicMock(event_id="b")]
        index = EventStoreKeywordIndex(store)
        hits = await index.search("q", session_id="s1", limit=5)
        store.search_bm25.assert_awaited_once_with("q", session_id="s1", limit=5)
        assert [(h.id, h.rank, h.score) for h in hits] == [("a", 0, 1.0), ("b", 1, 0.5)]
        assert index.scores_are_native is False

    @pytest.mark.asyncio()
    async def test_vector_index_clamps_and_keeps_fields(self) -> None:
        graph = AsyncMock()
        graph.search_similar_entities.return_value = [
            {"entity_id": "e1", "name": "n", "entity_type": "tool", "score": 1.2},
            {"entity_id": "e2", "name": "m", "entity_type": "tool", "score": 0.6},
        ]
        index = GraphVectorIndex(graph)
        hits = await index.nearest([0.1], top_k=2, threshold=0.5)
        graph.search_similar_entities.assert_awaited_once_with([0.1], top_k=2, threshold=0.5)
        assert [(h.id, h.score) for h in hits] == [("e1", 1.0), ("e2", 0.6)]
        assert hits[0].fields == {"name": "n", "entity_type": "tool"}


@pytest.mark.parametrize("depth", [1, 3, 10])
async def test_effective_depth_on_event_chain(depth):
    graph = FakeGraphReads(
        [_event("a"), _event("b", session_id="other"), _event("c", session_id="other")]
    )
    graph.edges = [("a", "b", "CAUSED_BY"), ("b", "c", "CAUSED_BY")]
    engine = RetrievalEngine(graph, decay=DecaySettings())
    subgraph = await engine.get_subgraph(
        SubgraphQuery(query="find", session_id="s1", agent_id="a", max_depth=depth)
    )
    assert set(subgraph.nodes) == {"a", "b"}
    assert subgraph.meta.capacity.max_depth == 1
    assert subgraph.meta.capacity.requested_max_depth == depth
    context = await engine.get_context("s1", 10, None, depth)
    assert set(context.nodes) == {"a"}
    assert context.meta.capacity.max_depth == 0
    assert context.meta.capacity.requested_max_depth == depth


async def test_lineage_api_validates_intent_and_passes_depth_to_storage():
    import httpx
    from fastapi import FastAPI

    from context_graph.api.routes.lineage import router

    graph = FakeGraphReads([_event("a"), _event("b")])
    graph.lineage_chains = AsyncMock(wraps=graph.lineage_chains)
    app = FastAPI()
    app.include_router(router, prefix="/v1")
    app.state.retrieval = RetrievalEngine(graph, decay=DecaySettings())
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as api:
        url = "/v1/nodes/a/lineage"
        for depth in (1, 5, 10):
            result = await api.get(url, params={"max_depth": depth, "intent": "why"})
            assert result.status_code == 200
            cap = result.json()["meta"]["capacity"]
            assert cap["requested_max_depth"] == cap["max_depth"] == depth
            assert graph.lineage_chains.call_args.args[1] == depth
        for invalid in (
            {"intent": "when"},
            {"intent": "unknown"},
            {"max_depth": 0},
            {"max_depth": 11},
        ):
            assert (await api.get(url, params=invalid)).status_code == 422
        assert graph.lineage_chains.call_count == 3


async def test_lineage_service_refuses_other_intents_before_reading():
    from context_graph.domain.pack_intents import UnsupportedIntentError

    engine = RetrievalEngine(FakeGraphReads([]), decay=DecaySettings())
    with pytest.raises(UnsupportedIntentError, match="why intent"):
        await engine.get_lineage(LineageQuery(node_id="a", intent="when"))
