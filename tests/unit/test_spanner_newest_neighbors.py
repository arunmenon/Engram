"""Spanner picks a node's newest neighbour itself and returns one row per node (#170)."""

from __future__ import annotations

from contextlib import contextmanager
from unittest.mock import AsyncMock

from context_graph.adapters.spanner.graph import SpannerGraphStore
from context_graph.adapters.spanner.log import json_param
from context_graph.ports.pack_graph import NodeRef

RECORD = ("Supplier", "Supplier:us|ACME")


class _Snapshot:
    """Answers the newest-neighbour query from its parameters.

    It does not read the statement, so these tests cover what is sent and how
    rows are decoded. The statement itself runs in the backend conformance
    tests (Spanner emulator) and in the hosted probe.
    """

    def __init__(self, database):
        self.database = database

    def execute_sql(self, sql, params=None, param_types=None):
        self.database.queries.append((sql, params))
        incoming = "FORCE_INDEX=GraphEdgesByTarget" in sql
        rows = []
        for index, label in enumerate(params["node_labels"]):
            node = (label, params["node_ids"][index])
            linked = sorted(
                (
                    edge
                    for edge in self.database.edges
                    if ((edge[3], edge[4]) if incoming else (edge[0], edge[1])) == node
                    and edge[2] == params["edge_type"]
                    and (edge[0] if incoming else edge[3]) == params["neighbor_label"]
                ),
                key=lambda edge: edge[1] if incoming else edge[4],
            )
            if not linked:
                continue
            candidates = []
            for edge in linked[: params["scan_limit"]]:
                far = (edge[0], edge[1]) if incoming else (edge[3], edge[4])
                neighbor = self.database.nodes.get(far)
                if neighbor is None or edge[5].get("link_status") == "rejected":
                    continue
                value = neighbor.get("occurred_at")
                candidates.append((value if isinstance(value, str) else "", far[1], edge, neighbor))
            counted = min(len(linked), params["one_more"])
            if not candidates:
                rows.append([index, counted, *[None] * 8])
                continue
            greatest = max(text for text, _id, _edge, _neighbor in candidates)
            _text, _id, edge, neighbor = min(
                (c for c in candidates if c[0] == greatest), key=lambda c: c[1]
            )
            rows.append(
                [
                    index,
                    counted,
                    *edge[:5],
                    json_param(edge[5]).serialize(),
                    json_param(neighbor).serialize(),
                    None,
                ]
            )
        return rows


class _Database:
    def __init__(self, edges, nodes):
        self.edges, self.nodes, self.queries = edges, nodes, []

    @contextmanager
    def snapshot(self, **_kwargs):
        yield _Snapshot(self)


def _record(count: int, newest_at: int):
    """A record with ``count`` source events; the event at ``newest_at`` is the newest."""
    edges, nodes = [], {}
    for n in range(count):
        event = ("Event", f"event-{n:04d}")
        moment = "2026-12-31T00:00:00+00:00" if n == newest_at else f"2026-01-01T00:{n % 60:02d}:00"
        nodes[event] = {"event_id": event[1], "occurred_at": moment, "weight": 0.5}
        edges.append([*RECORD, "DERIVED_FROM", *event, {}])
    return edges, nodes


async def test_one_query_returns_one_row_however_many_events_the_record_has():
    database = _Database(*_record(count=3000, newest_at=1234))
    store = SpannerGraphStore(database)
    rows = await store.newest_neighbors(
        [NodeRef(*RECORD)], "DERIVED_FROM", "out", "Event", "occurred_at", 5000
    )
    (row,) = rows
    assert row["target_key"] == "event-1234" and row["complete"] is True
    # The neighbour's decimal comes back as a number, not its stored form
    assert row["node"] == {
        "event_id": "event-1234",
        "occurred_at": "2026-12-31T00:00:00+00:00",
        "weight": 0.5,
    }
    ((sql, params),) = database.queries
    assert params == {
        "node_labels": ["Supplier"],
        "node_ids": ["Supplier:us|ACME"],
        "edge_type": "DERIVED_FROM",
        "neighbor_label": "Event",
        "scan_limit": 5000,
        "one_more": 5001,
    }
    assert "FORCE_INDEX=_BASE_TABLE" in sql and "ORDER BY g.dst_id LIMIT @one_more" in sql
    assert sql.count("FROM GraphEdges") == 1 and "position < @scan_limit" in sql
    assert "'$.occurred_at'" in sql and "LEFT JOIN UNNEST" in sql
    assert sql.endswith("WHERE c.src_label IS NOT NULL OR ARRAY_LENGTH(s.links) > @scan_limit")


async def test_more_links_than_the_scan_limit_is_reported():
    database = _Database(*_record(count=12, newest_at=11))
    store = SpannerGraphStore(database)
    (row,) = await store.newest_neighbors(
        [NodeRef(*RECORD)], "DERIVED_FROM", "out", "Event", "occurred_at", 10
    )
    assert row["target_key"] == "event-0009" and row["complete"] is False
    (row,) = await store.newest_neighbors(
        [NodeRef(*RECORD)], "DERIVED_FROM", "out", "Event", "occurred_at", 12
    )
    assert row["target_key"] == "event-0011" and row["complete"] is True


async def test_incoming_links_use_the_target_index_and_many_nodes_share_one_query():
    edges = [
        ["Change", f"Change:{n}", "IMPLEMENTS", "WorkItem", f"WorkItem:{n % 3}", {}]
        for n in range(9)
    ]
    nodes = {("Change", f"Change:{n}"): {"occurred_at": f"2026-02-{n + 1:02d}"} for n in range(9)}
    database = _Database(edges, nodes)
    refs = [NodeRef("WorkItem", f"WorkItem:{n}") for n in (2, 0, 1, 7)]
    rows = await SpannerGraphStore(database).newest_neighbors(
        refs, "IMPLEMENTS", "in", "Change", "occurred_at", 100
    )
    assert [(r["target_key"], r["source_key"]) for r in rows] == [
        ("WorkItem:0", "Change:6"),
        ("WorkItem:1", "Change:7"),
        ("WorkItem:2", "Change:8"),
    ]
    ((sql, params),) = database.queries
    assert "FORCE_INDEX=GraphEdgesByTarget" in sql and "ORDER BY g.src_id" in sql
    assert params["node_ids"] == ["WorkItem:0", "WorkItem:1", "WorkItem:2", "WorkItem:7"]


async def test_a_property_name_that_cannot_be_written_into_sql_is_chosen_in_python():
    database = _Database([], {})
    store = SpannerGraphStore(database)
    store._neighbor_edge_pages = AsyncMock(return_value=[[]])  # type: ignore[method-assign]
    rows = await store.newest_neighbors(
        [NodeRef(*RECORD)], "DERIVED_FROM", "out", "Event", "occurred at') OR TRUE --", 10
    )
    assert rows == [] and database.queries == []
    store._neighbor_edge_pages.assert_awaited_once()


async def test_nothing_is_read_for_no_nodes_or_no_scan():
    database = _Database(*_record(count=3, newest_at=0))
    store = SpannerGraphStore(database)
    assert await store.newest_neighbors([], "DERIVED_FROM", "out", "Event", "occurred_at", 5) == []
    assert (
        await store.newest_neighbors(
            [NodeRef(*RECORD)], "DERIVED_FROM", "out", "Event", "occurred_at", 0
        )
        == []
    )
    assert database.queries == []


async def test_a_record_over_the_limit_with_no_usable_event_is_still_reported():
    edges, nodes = _record(count=12, newest_at=11)
    for edge in edges[:10]:
        edge[5]["link_status"] = "rejected"
    store = SpannerGraphStore(_Database(edges, nodes))
    (row,) = await store.newest_neighbors(
        [NodeRef(*RECORD)], "DERIVED_FROM", "out", "Event", "occurred_at", 10
    )
    assert row["node"] is None and row["complete"] is False
    assert (row["source_label"], row["source_key"]) == RECORD
    assert (row["target_label"], row["target_key"]) == ("Event", None)
    # With every link in view, the same record has an answer and nothing is left out
    (row,) = await store.newest_neighbors(
        [NodeRef(*RECORD)], "DERIVED_FROM", "out", "Event", "occurred_at", 12
    )
    assert row["target_key"] == "event-0011" and row["complete"] is True


async def test_a_record_whose_links_are_all_unusable_and_all_seen_gets_no_row():
    edges, nodes = _record(count=3, newest_at=0)
    store = SpannerGraphStore(_Database(edges, {}))
    assert (
        await store.newest_neighbors(
            [NodeRef(*RECORD)], "DERIVED_FROM", "out", "Event", "occurred_at", 10
        )
        == []
    )


async def test_many_nodes_are_sent_in_batches():
    database = _Database(*_record(count=2, newest_at=1))
    refs = [NodeRef(*RECORD)] + [NodeRef("Supplier", f"Supplier:eu|{n:03d}") for n in range(119)]
    rows = await SpannerGraphStore(database).newest_neighbors(
        refs, "DERIVED_FROM", "out", "Event", "occurred_at", 10
    )
    assert [row["target_key"] for row in rows] == ["event-0001"]
    assert [len(params["node_ids"]) for _sql, params in database.queries] == [50, 50, 20]
