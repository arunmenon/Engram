"""Spanner neighbour reads: one query, a seek and at most one page per (node, type) (#169)."""

from __future__ import annotations

from contextlib import contextmanager

import pytest

from context_graph.adapters.spanner.graph import SpannerGraphStore
from context_graph.adapters.spanner.log import json_param
from context_graph.ports.pack_graph import NodeRef

HUB = ("Supplier", "us|VEN-1")


class _Snapshot:
    """Answers the paged edge query from its parameters; plain reads return nodes."""

    def __init__(self, database):
        self.database = database

    def execute_sql(self, sql, params=None, param_types=None):
        self.database.queries.append((sql, params))
        incoming = "FORCE_INDEX=GraphEdgesByTarget" in sql
        rows = []
        for index, label in enumerate(params["node_labels"]):
            node = (label, params["node_ids"][index])
            after = (params["after_labels"][index], params["after_ids"][index])
            matched = sorted(
                (
                    edge
                    for edge in self.database.edges
                    if ((edge[3], edge[4]) if incoming else (edge[0], edge[1])) == node
                    and edge[2] == params["edge_types"][index]
                ),
                key=lambda edge: (edge[0], edge[1]) if incoming else (edge[3], edge[4]),
            )
            far = [(e[0], e[1]) if incoming else (e[3], e[4]) for e in matched]
            same = [
                e for e, end in zip(matched, far, strict=True) if end[0] == after[0] and end > after
            ]
            later = [e for e, end in zip(matched, far, strict=True) if end[0] > after[0]]
            for edge in same[: params["page"]] + later[: params["page"]]:
                rows.append([index, *edge[:5], json_param(edge[5]).serialize()])
        return rows

    def read(self, table, columns, keyset, index=""):
        assert table == "GraphNodes", "edges must come from the paged query"
        return [[label, node_id, {"node_id": node_id}, None] for label, node_id in keyset.keys]


class _Database:
    def __init__(self, edges):
        self.edges, self.queries = edges, []

    @contextmanager
    def snapshot(self, **_kwargs):
        yield _Snapshot(self)


def _edges(wanted: int, other: int):
    rows = [["PurchaseOrder", f"us|PO-{n:05d}", "ORDERED_FROM", *HUB, {}] for n in range(wanted)]
    rows += [["Audit", f"us|AU-{n:05d}", "AUDITED_BY", *HUB, {}] for n in range(other)]
    return rows


@pytest.mark.asyncio
async def test_one_query_names_node_type_and_page():
    database = _Database(_edges(wanted=500, other=5000))
    rows = await SpannerGraphStore(database).neighbors([NodeRef(*HUB)], ["ORDERED_FROM"], "in", 50)
    assert [r["source_key"] for r in rows] == [f"us|PO-{n:05d}" for n in range(50)]
    ((sql, params),) = database.queries
    assert params == {
        "node_labels": ["Supplier"],
        "node_ids": ["us|VEN-1"],
        "edge_types": ["ORDERED_FROM"],
        "after_labels": [""],
        "after_ids": [""],
        "page": 50,
    }
    assert sql.count("LIMIT @page") == 2 and "g.dst_id = @node_ids[OFFSET(i)]" in sql


@pytest.mark.asyncio
async def test_many_nodes_and_types_are_still_one_query_per_direction():
    database = _Database(_edges(wanted=5, other=5))
    refs = [NodeRef(*HUB)] + [NodeRef("Supplier", f"eu|VEN-{n}") for n in range(40)]
    store = SpannerGraphStore(database)
    rows = await store.neighbors(refs, ["ORDERED_FROM", "AUDITED_BY"], "both", 3)
    assert [r["edge_type"] for r in rows] == ["AUDITED_BY"] * 3
    assert len(database.queries) == 2
    out_sql, in_sql = (sql for sql, _params in database.queries)
    assert "FORCE_INDEX=_BASE_TABLE" in out_sql and "g.src_id = @node_ids[OFFSET(i)]" in out_sql
    assert "FORCE_INDEX=GraphEdgesByTarget" in in_sql
    assert all(len(params["node_ids"]) == 82 for _sql, params in database.queries)


@pytest.mark.asyncio
async def test_outgoing_edges_are_cut_in_target_order():
    edges = [["Supplier", "us|VEN-1", "SUPPLIES", "Part", f"P-{n:03d}", {"n": n}] for n in range(9)]
    database = _Database(edges)
    rows = await SpannerGraphStore(database).neighbors([NodeRef(*HUB)], ["SUPPLIES"], "out", 4)
    assert [(r["target_key"], r["properties"]) for r in rows] == [
        (f"P-{n:03d}", {"n": n}) for n in range(4)
    ]


@pytest.mark.asyncio
async def test_a_page_resumes_after_the_given_endpoint_across_labels():
    edges = _edges(wanted=6, other=0) + [["Return", "us|R-1", "ORDERED_FROM", *HUB, {}]]
    store = SpannerGraphStore(_Database(edges))
    ((first, second),) = [
        await store.read_neighbor_edge_pages(
            [
                (HUB, "ORDERED_FROM", ("PurchaseOrder", "us|PO-00003")),
                (HUB, "ORDERED_FROM", ("Return", "us|R-1")),
            ],
            "in",
            2,
        )
    ]
    assert [key[0] for key, _props in first] == [
        ("PurchaseOrder", "us|PO-00004"),
        ("PurchaseOrder", "us|PO-00005"),
    ]
    assert second == []
    tail = await store.read_neighbor_edge_pages(
        [(HUB, "ORDERED_FROM", ("PurchaseOrder", "us|PO-00004"))], "in", 5
    )
    assert [key[0][1] for key, _props in tail[0]] == ["us|PO-00005", "us|R-1"]


@pytest.mark.asyncio
async def test_nothing_is_read_without_types_limit_or_tenant_access():
    database = _Database(_edges(wanted=5, other=5))
    store = SpannerGraphStore(database)
    assert await store.neighbors([NodeRef(*HUB)], [], "in", 5) == []
    assert await store.neighbors([NodeRef(*HUB)], ["ORDERED_FROM"], "in", 0) == []

    class _Refusing:
        def check_database(self, _database):
            return None

        def check(self, _snapshot, *, operation):
            raise PermissionError("tenant is not active")

    fenced = SpannerGraphStore(database, tenant_fence=_Refusing())
    with pytest.raises(PermissionError):
        await fenced.neighbors([NodeRef(*HUB)], ["ORDERED_FROM"], "in", 5)
    assert database.queries == []


@pytest.mark.asyncio
async def test_edge_properties_come_back_as_they_were_written():
    """Decimals and marker-shaped objects are stored encoded; the paged read must decode them."""
    properties = {"confidence": 1.0, "weights": [0.25, 2], "raw": {"$float": "literal"}}
    edges = [["PurchaseOrder", "us|PO-1", "ORDERED_FROM", *HUB, properties]]
    store = SpannerGraphStore(_Database(edges))
    (row,) = await store.neighbors([NodeRef(*HUB)], ["ORDERED_FROM"], "in", 5)
    assert row["properties"] == properties
    assert isinstance(row["properties"]["confidence"], float)
