"""Spanner returns only the rows that may hold a search term, not the whole type (#168)."""

from __future__ import annotations

import re
from contextlib import contextmanager

import pytest
from google.cloud.spanner_v1 import param_types

from context_graph.adapters.graph_ops import score_node_matches
from context_graph.adapters.spanner.graph import (
    SEARCH_BEYOND_ASCII,
    SEARCH_TERMS_LIMIT,
    SpannerGraphStore,
)
from context_graph.adapters.spanner.log import json_param


def _json_value(value):
    """JSON_VALUE: the text of a scalar, NULL for null, an object or an array."""
    if value is None or isinstance(value, dict | list):
        return None
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)


class _Snapshot:
    """Applies the statement's row test in Python.

    It reads the labels, fields and terms from the statement and its
    parameters but does not execute SQL: the tests below also pin the
    statement text, and the statement itself runs on Spanner in the
    conformance tests (emulator) and in the hosted probe.
    """

    def __init__(self, database):
        self.database = database

    def execute_sql(self, sql, params=None, param_types=None):
        self.database.queries.append((sql, params, param_types))
        rows = []
        for index, clause in enumerate(sql.split("(label = @label")[1:]):
            label = params[f"label{index}"]
            assert label in params["labels"]
            names = list(dict.fromkeys(re.findall(r"'\$\.(\w+)'", clause)))
            for node_label, props in self.database.nodes:
                if node_label != label:
                    continue
                texts = []
                for name in names:
                    value = props.get(name)
                    texts.append(_json_value(value))
                    if isinstance(value, list):
                        texts += [_json_value(item) for item in value]
                texts = [text for text in texts if text is not None]
                if any(re.search(params["beyond_ascii"], text) for text in texts) or any(
                    term in text.lower() for term in params["terms"] for text in texts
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
    nodes.append(
        ("Supplier", {"node_id": "Supplier:us|N-1", "name": "Northwind", "tags": [7, {}, None]})
    )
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
            "Supplier", ["name", "tags", "name"], ["kestrel", "fasteners", "kestrel"], 3
        )
        assert [props["node_id"] for props, _hits in rows] == [
            "Supplier:us|K-0",
            "Supplier:us|K-1",
            "Supplier:us|K-2",
        ]
        assert database.returned == 4 and database.reads == []
        ((sql, params, types),) = database.queries
        assert params == {
            "terms": ["kestrel", "fasteners"],
            "labels": ["Supplier"],
            "beyond_ascii": SEARCH_BEYOND_ASCII,
            "label0": "Supplier",
        }
        text_array = param_types.Array(param_types.STRING)
        assert types == {
            "terms": text_array,
            "labels": text_array,
            "beyond_ascii": param_types.STRING,
            "label0": param_types.STRING,
        }
        assert sql == (
            "SELECT label, props FROM GraphNodes WHERE label IN UNNEST(@labels) AND ("
            "(label = @label0 AND ("
            "REGEXP_CONTAINS(JSON_VALUE(props, '$.name'), @beyond_ascii) OR "
            "EXISTS(SELECT 1 FROM UNNEST(JSON_QUERY_ARRAY(props, '$.name')) AS item "
            "WHERE REGEXP_CONTAINS(JSON_VALUE(item, '$'), @beyond_ascii)) OR "
            "REGEXP_CONTAINS(JSON_VALUE(props, '$.tags'), @beyond_ascii) OR "
            "EXISTS(SELECT 1 FROM UNNEST(JSON_QUERY_ARRAY(props, '$.tags')) AS item "
            "WHERE REGEXP_CONTAINS(JSON_VALUE(item, '$'), @beyond_ascii)) OR "
            "EXISTS(SELECT 1 FROM UNNEST(@terms) AS term WHERE "
            "STRPOS(LOWER(JSON_VALUE(props, '$.name')), term) > 0 OR "
            "EXISTS(SELECT 1 FROM UNNEST(JSON_QUERY_ARRAY(props, '$.name')) AS item "
            "WHERE STRPOS(LOWER(JSON_VALUE(item, '$')), term) > 0) OR "
            "STRPOS(LOWER(JSON_VALUE(props, '$.tags')), term) > 0 OR "
            "EXISTS(SELECT 1 FROM UNNEST(JSON_QUERY_ARRAY(props, '$.tags')) AS item "
            "WHERE STRPOS(LOWER(JSON_VALUE(item, '$')), term) > 0)))))"
        )


async def test_the_answer_is_the_one_a_full_read_gives():
    nodes = _suppliers(200)
    nodes.append(("Supplier", {"node_id": "Supplier:tr|1", "name": "İSTANBUL DEMİR"}))
    nodes.append(("Supplier", {"node_id": "Supplier:us|KS", "name": "Kestrel", "flag": True}))
    store = SpannerGraphStore(_Database(nodes))
    everything = [props for label, props in nodes if label == "Supplier"]
    fields = ["name", "tags", "flag"]
    for terms in (
        ["kestrel"],
        ["unrelated 1", "kestrel"],
        ["7"],
        ["nothing"],
        ["e"],
        ["i"],
        ["true"],
        ["%"],
        ["_"],
        ["'"],
        ["$.name"],
    ):
        for limit in (1, 5, 500):
            assert await store.search_nodes("Supplier", fields, terms, limit) == score_node_matches(
                "Supplier", everything, fields, terms, limit
            )


async def test_text_beyond_ascii_always_comes_back_for_python_to_judge():
    nodes = [
        ("Supplier", {"node_id": "Supplier:tr|1", "name": "İSTANBUL"}),
        ("Supplier", {"node_id": "Supplier:us|KS", "name": "Kestrel"}),
        ("Supplier", {"node_id": "Supplier:us|T", "name": "Plain", "tags": ["café"]}),
        ("Supplier", {"node_id": "Supplier:us|A", "name": "Ankara"}),
    ]
    database = _Database(nodes)
    rows = await SpannerGraphStore(database).search_nodes("Supplier", ["name", "tags"], ["kes"], 9)
    # Python lower-cases the Kelvin sign to "k"; Spanner is not asked to agree.
    assert [props["node_id"] for props, _hits in rows] == ["Supplier:us|KS"]
    assert database.returned == 3 and database.reads == []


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
    ((sql, params, _types),) = database.queries
    assert params["labels"] == ["Invoice", "Supplier"] and sql.count("(label = @label") == 2
    assert database.returned == 3 + 4 and database.reads == []


@pytest.mark.parametrize(
    ("fields", "terms"),
    [
        (["name"], ["İstanbul".lower()]),
        (["name"], ["kestrel", ""]),
        (["name", "bad name') OR TRUE --"], ["kestrel"]),
        (["name"], [f"term{n}" for n in range(SEARCH_TERMS_LIMIT + 1)]),
    ],
)
async def test_what_cannot_be_sent_safely_reads_the_types_whole(fields, terms):
    nodes = _suppliers(3)
    nodes.append(("Supplier", {"node_id": "Supplier:tr|1", "name": "İSTANBUL"}))
    everything = [props for label, props in nodes if label == "Supplier"]
    database = _Database(nodes)
    store = SpannerGraphStore(database)
    assert await store.search_nodes("Supplier", fields, terms, 9) == score_node_matches(
        "Supplier", everything, fields, terms, 9
    )
    assert database.queries == [] and len(database.reads) == 1
    grouped = await store.search_node_labels({"Supplier": fields, "Invoice": ["memo"]}, terms, 9)
    assert grouped["Supplier"] == score_node_matches("Supplier", everything, fields, terms, 9)
    assert database.queries == [] and len(database.reads) == 2


async def test_nothing_is_read_without_terms_or_fields():
    database = _Database(_suppliers(3))
    store = SpannerGraphStore(database)
    assert await store.search_nodes("Supplier", ["name"], [], 5) == []
    assert await store.search_nodes("Supplier", [], ["kestrel"], 5) == []
    assert await store.search_nodes("Supplier", ["name"], ["kestrel"], 0) == []
    assert await store.read_search_rows({"Supplier": []}, ["kestrel"]) == []
    assert await store.read_search_rows({}, ["kestrel"]) == []
    assert await store.read_search_rows({"Supplier": ["name"]}, []) == []
    assert database.queries == [] and database.reads == []
