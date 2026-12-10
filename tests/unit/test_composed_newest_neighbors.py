"""The pack selection view keeps the graph's newest neighbour only where it can see it (#170)."""

from __future__ import annotations

from unittest.mock import AsyncMock

from context_graph.adapters.composed_reads import ComposedReadView, ReadScope
from context_graph.adapters.memory.graph import MemoryGraphStore
from context_graph.ports.pack_graph import NodeRef

RECORD = ("Supplier", "Supplier:us|ACME")
SCOPE = ReadScope(
    "newest-neighbour-test",
    frozenset({"Supplier", "Event"}),
    frozenset({("Supplier", "DERIVED_FROM", "Event")}),
    (("Supplier", "node_id"), ("Event", "event_id")),
)


async def _graph(events: dict[str, dict]) -> MemoryGraphStore:
    graph = MemoryGraphStore()
    await graph._upsert_nodes(
        [
            (RECORD, {"node_id": RECORD[1]}),
            *[(("Event", key), props) for key, props in events.items()],
        ]
    )
    await graph._upsert_edges([((RECORD, "DERIVED_FROM", ("Event", key)), {}) for key in events])
    return graph


async def _newest(view: ComposedReadView, **overrides) -> list[dict]:
    arguments = {
        "refs": [NodeRef(*RECORD)],
        "edge_type": "DERIVED_FROM",
        "direction": "out",
        "neighbor_label": "Event",
        "order_by": "occurred_at",
        "scan_limit": 100,
        **overrides,
    }
    return await view.newest_neighbors(**arguments)


async def test_the_graphs_choice_is_returned_as_the_view_reads_it():
    graph = await _graph(
        {
            "a": {"event_id": "a", "occurred_at": "2026-01-01"},
            "b": {"event_id": "b", "occurred_at": "2026-03-01"},
            "c": {"event_id": "c", "occurred_at": "2026-02-01"},
        }
    )
    (row,) = await _newest(ComposedReadView(graph, SCOPE))
    assert (row["target_key"], row["node"]["occurred_at"], row["complete"]) == (
        "b",
        "2026-03-01",
        True,
    )


async def test_a_choice_the_view_cannot_see_is_made_again_from_visible_links():
    # "z" is the newest in the graph, but its stored key does not match where it sits,
    # so the view treats it as absent, exactly as its other reads do.
    graph = await _graph(
        {
            "a": {"event_id": "a", "occurred_at": "2026-01-01"},
            "b": {"event_id": "b", "occurred_at": "2026-03-01"},
            "z": {"event_id": "somewhere-else", "occurred_at": "2026-09-01"},
        }
    )
    assert (
        await graph.newest_neighbors(
            [NodeRef(*RECORD)], "DERIVED_FROM", "out", "Event", "occurred_at", 100
        )
    )[0]["target_key"] == "z"
    (row,) = await _newest(ComposedReadView(graph, SCOPE))
    assert row["target_key"] == "b"


async def test_links_and_records_outside_the_selection_are_never_read():
    graph = await _graph({"a": {"event_id": "a", "occurred_at": "2026-01-01"}})
    graph.read_newest_neighbors = AsyncMock()  # type: ignore[method-assign]
    view = ComposedReadView(graph, SCOPE)
    assert await _newest(view, edge_type="CAUSED_BY") == []
    assert await _newest(view, direction="in") == []
    assert await _newest(view, neighbor_label="Supplier") == []
    assert await _newest(view, refs=[NodeRef("PurchaseOrder", "PurchaseOrder:us|1")]) == []
    graph.read_newest_neighbors.assert_not_awaited()


async def test_a_record_the_view_cannot_see_gets_no_row():
    graph = await _graph({"a": {"event_id": "a", "occurred_at": "2026-01-01"}})
    await graph._upsert_nodes([(RECORD, {"node_id": "renamed"})])
    assert await _newest(ComposedReadView(graph, SCOPE)) == []


async def test_the_scan_limit_is_reported_through_the_view_and_its_fallback():
    events = {
        "a": {"event_id": "a", "occurred_at": "2026-01-01"},
        "b": {"event_id": "b", "occurred_at": "2026-03-01"},
        "c": {"event_id": "c", "occurred_at": "2026-02-01"},
        "z": {"event_id": "somewhere-else", "occurred_at": "2026-09-01"},
    }
    view = ComposedReadView(await _graph(events), SCOPE)
    # Hidden "z" is the graph's choice once it is among the links looked at.
    (row,) = await _newest(view, scan_limit=4)
    assert (row["target_key"], row["complete"]) == ("b", True)
    (row,) = await _newest(view, scan_limit=2)
    assert (row["target_key"], row["complete"]) == ("b", False)


async def test_choosing_again_after_a_hidden_choice_counts_only_visible_links():
    # The graph's first link is to an event the view cannot see. The view then
    # chooses among the links it can see, so the one visible event is found.
    events = {
        "a": {"event_id": "not-a", "occurred_at": "2026-01-01"},
        "b": {"event_id": "not-b", "occurred_at": "2026-03-01"},
        "c": {"event_id": "c", "occurred_at": "2026-02-01"},
    }
    view = ComposedReadView(await _graph(events), SCOPE)
    for scan_limit in (1, 3):
        (row,) = await _newest(view, scan_limit=scan_limit)
        assert (row["target_key"], row["complete"]) == ("c", True)


async def test_a_record_over_the_limit_with_only_rejected_links_is_reported():
    graph = await _graph(
        {
            "a": {"event_id": "a", "occurred_at": "2026-01-01"},
            "b": {"event_id": "b", "occurred_at": "2026-03-01"},
        }
    )
    await graph._upsert_edges(
        [((RECORD, "DERIVED_FROM", ("Event", "a")), {"link_status": "rejected"})]
    )
    (row,) = await _newest(ComposedReadView(graph, SCOPE), scan_limit=1)
    assert row["node"] is None and row["complete"] is False
    assert (row["source_key"], row["target_key"]) == (RECORD[1], None)
