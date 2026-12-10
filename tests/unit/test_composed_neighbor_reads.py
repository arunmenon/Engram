"""The composed read view pages neighbour edges and gives the same answer as a full read (#169)."""

from __future__ import annotations

import pytest

from context_graph.adapters.composed_reads import ComposedReadView, ReadScope
from context_graph.adapters.graph_ops import GraphOperations
from context_graph.adapters.memory.graph import MemoryGraphStore
from context_graph.domain.pack_bundle import resolve_bundle
from context_graph.ontology.loader import load_registry
from context_graph.ports.pack_graph import NodeRef


def _scope() -> ReadScope:
    return ReadScope.from_bundle(resolve_bundle(load_registry(["pdlc"], builtin_packs=[])))


def _pair(scope: ReadScope) -> tuple[str, str, str]:
    """An in-scope (source type, edge, target type) between two different pack types."""
    return sorted(t for t in scope.edges if t[0] != t[2] and t[1] not in ("DERIVED_FROM",))[0]


async def _graph(scope: ReadScope, total: int, hidden_every: int = 0, hidden_head: int = 0):
    source_type, edge, target_type = _pair(scope)
    hub = (target_type, "hub")
    graph = MemoryGraphStore()
    nodes = [(hub, {scope.key_field(target_type): "hub"})]
    edges = []
    for n in range(total):
        key = (source_type, f"s-{n:04d}")
        hide = n < hidden_head or (hidden_every and n % hidden_every == 0)
        kind = 1 + n % 2 if hide else 0
        nodes.append((key, {scope.key_field(source_type): key[1]}))
        edges.append(((key, edge, hub), {"link_status": "rejected"} if kind == 1 else {}))
        if kind == 2:  # an edge from a type outside the selection sorts before this one
            stranger = ("NotInScope", f"s-{n:04d}")
            nodes.append((stranger, {"node_id": stranger[1]}))
            edges[-1] = ((stranger, edge, hub), {})
    await graph._upsert_nodes(nodes)
    await graph._upsert_edges(edges)
    return graph, NodeRef(*hub, scope.key_field(target_type)), edge


class _Counting(ComposedReadView):
    pages: list[int]

    async def _neighbor_edges(self, keys, edge_types, side, limit):
        inner = self._graph.read_neighbor_edge_pages
        self.pages = []

        async def counted(ranges, side, page):
            self.pages.append(page)
            return await inner(ranges, side, page)

        self._graph.read_neighbor_edge_pages = counted
        try:
            return await super()._neighbor_edges(keys, edge_types, side, limit)
        finally:
            self._graph.read_neighbor_edge_pages = inner


class _FullRead(ComposedReadView):
    """The previous behaviour: every edge at the node, filtered, then cut."""

    _neighbor_edges = GraphOperations._neighbor_edges


@pytest.mark.asyncio
@pytest.mark.parametrize(("hidden_every", "hidden_head"), [(0, 0), (2, 0), (0, 25), (4, 7)])
@pytest.mark.parametrize("limit", [1, 5, 40, 200])
@pytest.mark.parametrize("direction", ["in", "out", "both"])
async def test_paged_answer_equals_full_read(hidden_every, hidden_head, limit, direction):
    scope = _scope()
    graph, hub, edge = await _graph(scope, 60, hidden_every, hidden_head)
    other = NodeRef(_pair(scope)[0], "s-0059", scope.key_field(_pair(scope)[0]))
    for refs, types in (([hub], [edge]), ([hub, other], None), ([hub], [edge, "NO_SUCH_EDGE"])):
        paged = await ComposedReadView(graph, scope).neighbors(refs, types, direction, limit)
        full = await _FullRead(graph, scope).neighbors(refs, types, direction, limit)
        assert paged == full


@pytest.mark.asyncio
async def test_a_large_visible_node_costs_one_page_of_the_limit():
    scope = _scope()
    graph, hub, edge = await _graph(scope, 300)
    view = _Counting(graph, scope)
    rows = await view.neighbors([hub], [edge], "in", 5)
    assert [r["source_key"] for r in rows] == [f"s-{n:04d}" for n in range(5)]
    assert view.pages == [5]


@pytest.mark.asyncio
async def test_hidden_edges_do_not_use_up_the_limit_and_pages_double():
    scope = _scope()
    graph, hub, edge = await _graph(scope, 300, hidden_head=25)
    view = _Counting(graph, scope)
    rows = await view.neighbors([hub], [edge], "in", 5)
    assert [r["source_key"] for r in rows] == [f"s-{n:04d}" for n in range(25, 30)]
    assert view.pages == [5, 10, 20]


@pytest.mark.asyncio
async def test_a_node_outside_the_selection_is_not_read_at_all():
    scope = _scope()
    graph, _hub, edge = await _graph(scope, 5)
    view = _Counting(graph, scope)
    assert await view.neighbors([NodeRef("NotInScope", "s-0002")], [edge], "out", 5) == []
    assert view.pages == []


@pytest.mark.asyncio
async def test_a_direction_the_selection_does_not_allow_is_not_read():
    """Leftover edges the wrong way round must not be paged through."""
    scope = _scope()
    graph, hub, edge = await _graph(scope, 5)
    source_type, _edge, target_type = _pair(scope)
    assert (target_type, edge, source_type) not in scope.edges
    await graph._upsert_edges(
        [(((target_type, "hub"), edge, (source_type, f"s-{n:04d}")), {}) for n in range(5)]
    )
    view = _Counting(graph, scope)
    assert await view.neighbors([hub], [edge], "out", 2) == []
    assert view.pages == []
    assert len(await view.neighbors([hub], [edge], "both", 2)) == 2
    assert view.pages == [2]


@pytest.mark.asyncio
async def test_a_starting_record_the_view_cannot_see_stops_after_one_page():
    scope = _scope()
    graph, hub, edge = await _graph(scope, 300)
    await graph._upsert_nodes([((hub.label, "ghost"), {})])
    graph.nodes[(hub.label, "ghost")].pop(scope.key_field(hub.label), None)
    source_type = _pair(scope)[0]
    await graph._upsert_edges(
        [(((source_type, f"s-{n:04d}"), edge, (hub.label, "ghost")), {}) for n in range(300)]
    )
    view = _Counting(graph, scope)
    ghost = NodeRef(hub.label, "ghost", hub.key_property)
    full = await _FullRead(graph, scope).neighbors([ghost], [edge], "in", 5)
    assert await view.neighbors([ghost], [edge], "in", 5) == full
    assert view.pages == [5]


@pytest.mark.asyncio
async def test_pages_stop_growing_at_the_page_limit(monkeypatch):
    from context_graph.adapters import composed_reads

    monkeypatch.setattr(composed_reads, "NEIGHBOR_PAGE_LIMIT", 8)
    scope = _scope()
    graph, hub, edge = await _graph(scope, 60, hidden_head=40)
    view = _Counting(graph, scope)
    rows = await view.neighbors([hub], [edge], "in", 3)
    assert [r["source_key"] for r in rows] == [f"s-{n:04d}" for n in range(40, 43)]
    assert view.pages[:3] == [3, 6, 8] and set(view.pages[2:]) == {8}
