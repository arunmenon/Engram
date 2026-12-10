"""Spanner returns only the rows that may hold a search term, not the whole type (#168)."""

from __future__ import annotations

import re
from contextlib import contextmanager

from context_graph.adapters.graph_ops import score_node_matches
from context_graph.adapters.spanner.graph import SpannerGraphStore
from context_graph.adapters.spanner.log import json_param


class _Snapshot:
    """Applies the statement's term test to its rows, as Spanner would."""

    def __init__(self, database):
        self.database = database

    def execute_sql(self, sql, params=None, param_types=None):
        self.database.queries.append((sql, params))
        rows = []
        for index, clause in enumerate(sql.split("(label = @label")[1:]):
            label = params[f"label{index}"]
            assert label in params["labels"]
            names = list(dict.fromkeys(re.findall(r"'\$\.(\w+)'", clause)))
            for node_label, props in self.database.nodes:
                texts = []
                for name in names:
                    value = props.get(name)
                    if isinstance(value, list):
                        texts += [str(item).lower() for item in value if not isinstance(item, dict)]
                    elif value is not None and not isinstance(value, dict):
                        texts.append(str(value).lower())
                if node_label == label and any(
                    t in text for t in params["terms"] for text in texts
                ):
                    rows.append([node_label, json_param(props).serialize()])
        self.database.returned += len(rows)
        return rows

    def read(self, table, columns, keyset, index=""):
        self.database.reads.append(keyset)
        labels = {key_range.start_closed[0] for key_range in keyset.ranges}
        rows = [
            [label, json_param(props).serialize()]
            for label, props in self.database.nodes
            if label in labels
        ]
        self.database.returned += len(rows)
        return rows


class _Database:
    def __init__(self, nodes):
        self.nodes, self.queries, self.reads, self.returned = nodes, [], [], 0

    @contextmanager
    def snapshot(self, **_kwargs):
        yield _Snapshot(self)


def _suppliers(unrelated: int):
    nodes = [
        ("Supplier", {"node_id": f"Supplier:us|K-{n}", "name": f"Kestrel Fasteners {n}"})
        for n in range(3)
    ]
    nodes.append(("Supplier", {"node_id": "Supplier:us|L-1", "name": "Lumen", "tags": ["KESTREL"]}))
    nodes.append(("Supplier", {"node_id": "Supplier:us|N-1", "name": "Northwind", "tags": [7, {}]}))
    nodes += [
        ("Supplier", {"node_id": f"Supplier:us|U-{n:05d}", "name": f"Unrelated {n}"})
        for n in range(unrelated)
    ]
    nodes += [("Invoice", {"node_id": f"Invoice:{n}", "memo": "kestrel order"}) for n in range(4)]
    return nodes


async def test_only_rows_holding_a_term_come_back_however_large_the_type():
    for unrelated in (10, 5000):
        database = _Database(_suppliers(unrelated))
        rows = await SpannerGraphStore(database).search_nodes(
            "Supplier", ["name", "tags"], ["kestrel", "fasteners"], 3
        )
        assert [props["node_id"] for props, _hits in rows] == [
            "Supplier:us|K-0",
            "Supplier:us|K-1",
            "Supplier:us|K-2",
        ]
        assert [hits for _props, hits in rows] == [2, 2, 2]
        assert database.returned == 4 and database.reads == []
        ((sql, params),) = database.queries
        assert params == {
            "terms": ["kestrel", "fasteners"],
            "labels": ["Supplier"],
            "label0": "Supplier",
        }
        assert "label IN UNNEST(@labels)" in sql
        assert "JSON_VALUE(props, '$.name')" in sql and "JSON_QUERY_ARRAY(props, '$.tags')" in sql


async def test_the_answer_is_the_one_a_full_read_gives():
    nodes = _suppliers(200)
    store = SpannerGraphStore(_Database(nodes))
    everything = [props for label, props in nodes if label == "Supplier"]
    for terms in (["kestrel"], ["unrelated 1", "kestrel"], ["7"], ["nothing"], ["e"]):
        for limit in (1, 5, 500):
            assert await store.search_nodes(
                "Supplier", ["name", "tags"], terms, limit
            ) == score_node_matches("Supplier", everything, ["name", "tags"], terms, limit)


async def test_several_types_share_one_statement():
    database = _Database(_suppliers(50))
    grouped = await SpannerGraphStore(database).search_node_labels(
        {"Supplier": ["name"], "Invoice": ["memo"], "Receipt": []}, ["kestrel"], 2
    )
    assert [props["node_id"] for props, _hits in grouped["Supplier"]] == [
        "Supplier:us|K-0",
        "Supplier:us|K-1",
    ]
    assert len(grouped["Invoice"]) == 2 and grouped["Receipt"] == []
    ((sql, params),) = database.queries
    assert params["labels"] == ["Invoice", "Supplier"] and sql.count("(label = @label") == 2
    assert database.returned == 3 + 4 and database.reads == []


async def test_terms_spanner_may_lower_case_differently_read_the_type_whole():
    nodes = [
        ("Supplier", {"node_id": "Supplier:tr|1", "name": "İSTANBUL DEMİR"}),
        ("Supplier", {"node_id": "Supplier:tr|2", "name": "Ankara"}),
    ]
    database = _Database(nodes)
    term = "İstanbul".lower()
    rows = await SpannerGraphStore(database).search_nodes("Supplier", ["name"], [term], 5)
    assert [props["node_id"] for props, _hits in rows] == ["Supplier:tr|1"]
    assert database.queries == [] and len(database.reads) == 1


async def test_a_field_name_that_cannot_be_written_into_sql_reads_the_type_whole():
    database = _Database(_suppliers(3))
    rows = await SpannerGraphStore(database).search_nodes(
        "Supplier", ["name", "bad name') OR TRUE --"], ["kestrel"], 9
    )
    assert len(rows) == 3
    assert database.queries == [] and len(database.reads) == 1


async def test_nothing_is_read_without_terms_or_fields():
    database = _Database(_suppliers(3))
    store = SpannerGraphStore(database)
    assert await store.search_nodes("Supplier", ["name"], [], 5) == []
    assert await store.search_nodes("Supplier", [], ["kestrel"], 5) == []
    assert await store.search_nodes("Supplier", ["name"], ["kestrel"], 0) == []
    assert database.queries == [] and database.reads == []
