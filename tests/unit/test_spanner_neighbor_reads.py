"""Spanner neighbour reads name the edge type in the key range and bound each range (#169)."""

from __future__ import annotations

from contextlib import contextmanager

import pytest

from context_graph.adapters.spanner import graph as spanner_graph
from context_graph.adapters.spanner.graph import SpannerGraphStore
from context_graph.ports.pack_graph import NodeRef

HUB = ("Supplier", "us|VEN-1")


class _Snapshot:
    def __init__(self, edges):
        self.edges = edges
        self.reads = []

    def read(self, table, columns, keyset, index="", limit=0):
        prefixes = [list(r.start_closed) for r in keyset.ranges] or [list(k) for k in keyset.keys]
        self.reads.append({"table": table, "prefixes": prefixes, "index": index, "limit": limit})
        if table == "GraphNodes":
            return [[label, node_id, {"node_id": node_id}] for label, node_id in prefixes]

        def ordered(edge):
            src_label, src_id, edge_type, dst_label, dst_id, _props = edge
            if index == "GraphEdgesByTarget":
                return (dst_label, dst_id, edge_type, src_label, src_id)
            return (src_label, src_id, edge_type, dst_label, dst_id)

        rows = []
        for prefix in prefixes:
            matched = sorted(
                (e for e in self.edges if list(ordered(e)[: len(prefix)]) == prefix), key=ordered
            )
            rows += matched[:limit] if limit else matched
        return rows


class _Database:
    def __init__(self, edges):
        self.snapshots = []
        self._edges = edges

    @contextmanager
    def _open(self):
        snapshot = _Snapshot(self._edges)
        self.snapshots.append(snapshot)
        yield snapshot

    def snapshot(self, **_kwargs):
        return self._open()


def _edges(wanted: int, other: int):
    rows = [["PurchaseOrder", f"us|PO-{n:05d}", "ORDERED_FROM", *HUB, {}] for n in range(wanted)]
    rows += [["Audit", f"us|AU-{n:05d}", "AUDITED_BY", *HUB, {}] for n in range(other)]
    return rows


def _edge_reads(database):
    return [r for s in database.snapshots for r in s.reads if r["table"] == "GraphEdges"]


@pytest.mark.asyncio
async def test_unrelated_edge_types_and_rows_beyond_the_limit_are_not_read():
    database = _Database(_edges(wanted=500, other=5000))
    store = SpannerGraphStore(database)
    rows = await store.neighbors([NodeRef(*HUB)], ["ORDERED_FROM"], "in", 50)
    assert [r["source_key"] for r in rows] == [f"us|PO-{n:05d}" for n in range(50)]
    (read,) = _edge_reads(database)
    assert read == {
        "table": "GraphEdges",
        "prefixes": [[*HUB, "ORDERED_FROM"]],
        "index": "GraphEdgesByTarget",
        "limit": 50,
    }


@pytest.mark.asyncio
async def test_each_node_and_type_gets_its_own_bounded_range_in_one_snapshot():
    database = _Database(_edges(wanted=5, other=5))
    store = SpannerGraphStore(database)
    refs = [NodeRef(*HUB), NodeRef("Supplier", "eu|VEN-1")]
    rows = await store.neighbors(refs, ["ORDERED_FROM", "AUDITED_BY"], "in", 3)
    assert [r["edge_type"] for r in rows] == ["AUDITED_BY"] * 3
    reads = _edge_reads(database)
    assert len(reads) == 4 and all(r["limit"] == 3 and len(r["prefixes"]) == 1 for r in reads)
    assert (
        sum(1 for s in database.snapshots if any(r["table"] == "GraphEdges" for r in s.reads)) == 1
    )


@pytest.mark.asyncio
async def test_many_ranges_fall_back_to_one_typed_read(monkeypatch):
    monkeypatch.setattr(spanner_graph, "NEIGHBOR_BOUNDED_RANGES", 2)
    database = _Database(_edges(wanted=4, other=4))
    store = SpannerGraphStore(database)
    refs = [NodeRef(*HUB), NodeRef("Supplier", "eu|VEN-1"), NodeRef("Supplier", "uk|VEN-1")]
    rows = await store.neighbors(refs, ["ORDERED_FROM"], "in", 2)
    assert [r["source_key"] for r in rows] == ["us|PO-00000", "us|PO-00001"]
    (read,) = _edge_reads(database)
    assert read["limit"] == 0 and len(read["prefixes"]) == 3
    assert all(prefix[-1] == "ORDERED_FROM" for prefix in read["prefixes"])


@pytest.mark.asyncio
async def test_untyped_request_bounds_the_whole_node_range():
    database = _Database(_edges(wanted=30, other=30))
    store = SpannerGraphStore(database)
    rows = await store.neighbors([NodeRef(*HUB)], None, "in", 40)
    assert [r["edge_type"] for r in rows] == ["AUDITED_BY"] * 30 + ["ORDERED_FROM"] * 10
    (read,) = _edge_reads(database)
    assert read["prefixes"] == [list(HUB)] and read["limit"] == 40
