"""With the node search index, Spanner returns only rows that may hold a search term (#168)."""

from __future__ import annotations

import re
from contextlib import contextmanager

import orjson
import pytest
from google.cloud.spanner_v1 import param_types

from context_graph.adapters.graph_ops import score_node_matches
from context_graph.adapters.spanner.graph import (
    SEARCH_TERMS_CHARACTERS_LIMIT,
    SEARCH_TERMS_LIMIT,
    SpannerGraphStore,
)
from context_graph.adapters.spanner.log import json_param


class _Snapshot:
    """Stands in for the index, which splits text at punctuation: a row is a
    candidate when every run of letters and digits in a term occurs somewhere in
    its properties as JSON text (ASCII letters lower-cased). Rows with text
    beyond ASCII are candidates for every search and so can come back twice.

    It does not execute SQL: the tests below pin the statement text, and the
    statement itself runs on hosted Spanner in the probe.
    """

    def __init__(self, database):
        self.database = database

    def execute_sql(self, sql, params=None, param_types=None):
        self.database.queries.append((sql, params, param_types))
        terms = [value for name, value in params.items() if name.startswith("term")]
        rows = []
        for label, props in self.database.nodes:
            if label not in params["labels"]:
                continue
            text = orjson.dumps(props).decode()
            row = [label, props["node_id"], json_param(props).serialize(), None]
            folded = "".join(c.lower() if c.isascii() else c for c in text)
            if any(
                all(part in folded for part in re.findall(r"[a-z0-9]+", term)) for term in terms
            ):
                rows.append(row)
            if re.search(r"[^\x00-\x7F]|\\u", text):
                rows.append(row)
        self.database.returned += len(rows)
        return rows

    def read(self, table, columns, keyset, index=""):
        self.database.reads.append(keyset)
        labels = {key_range.start_closed[0] for key_range in keyset.ranges}
        rows = [
            [label, json_param(props).serialize(), None]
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


def _indexed(database) -> SpannerGraphStore:
    return SpannerGraphStore(database, node_search_index=True)


async def test_only_candidate_rows_come_back_however_large_the_type():
    for unrelated in (10, 5000):
        database = _Database(_suppliers(unrelated))
        rows = await _indexed(database).search_nodes(
            "Supplier", ["name", "tags", "name"], ["Kestrel", "fasteners", "kestrel"], 3
        )
        assert [props["node_id"] for props, _hits in rows] == [
            "Supplier:us|K-0",
            "Supplier:us|K-1",
            "Supplier:us|K-2",
        ]
        assert database.returned == 4 and database.reads == []
        ((sql, params, types),) = database.queries
        assert params == {"labels": ["Supplier"], "term0": "kestrel", "term1": "fasteners"}
        assert types == {
            "labels": param_types.Array(param_types.STRING),
            "term0": param_types.STRING,
            "term1": param_types.STRING,
        }
        assert sql == (
            "SELECT label, node_id, props, embedding FROM GraphNodes "
            "WHERE label IN UNNEST(@labels) AND ("
            "SEARCH_SUBSTRING(search_tokens, @term0) OR "
            "SEARCH_SUBSTRING(search_tokens, @term1)) "
            "UNION ALL "
            "SELECT label, node_id, props, embedding "
            "FROM GraphNodes@{FORCE_INDEX=GraphNodesSearchAlways} "
            "WHERE label IN UNNEST(@labels) AND search_always = TRUE"
        )


async def test_without_the_index_the_type_is_read_whole():
    database = _Database(_suppliers(40))
    rows = await SpannerGraphStore(database).search_nodes("Supplier", ["name"], ["kestrel"], 3)
    assert len(rows) == 3
    assert database.queries == [] and len(database.reads) == 1 and database.returned == 45


async def test_the_answer_is_the_one_a_full_read_gives():
    nodes = _suppliers(200)
    nodes.append(("Supplier", {"node_id": "Supplier:tr|1", "name": "\u0130STANBUL DEM\u0130R"}))
    nodes.append(("Supplier", {"node_id": "Supplier:us|KS", "name": "\u212aestrel", "flag": True}))
    nodes.append(("Supplier", {"node_id": "Supplier:us|Q", "name": 'say "kestrel" a\\b'}))
    store = _indexed(_Database(nodes))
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
        ["name"],
        ['"kestrel"'],
        ["a\\b"],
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
        ("Supplier", {"node_id": "Supplier:tr|1", "name": "\u0130STANBUL"}),
        ("Supplier", {"node_id": "Supplier:us|KS", "name": "\u212aestrel"}),
        ("Supplier", {"node_id": "Supplier:us|T", "name": "Plain", "tags": ["caf\u00e9 kes"]}),
        ("Supplier", {"node_id": "Supplier:us|A", "name": "Ankara"}),
    ]
    database = _Database(nodes)
    rows = await _indexed(database).search_nodes("Supplier", ["name", "tags"], ["kes"], 9)
    # Python lower-cases the Kelvin sign to "k"; the index is not asked to agree.
    # The row both parts of the statement return is counted once.
    assert [(props["node_id"], hits) for props, hits in rows] == [
        ("Supplier:us|KS", 1),
        ("Supplier:us|T", 1),
    ]
    assert database.returned == 4 and database.reads == []


async def test_several_types_share_one_statement():
    database = _Database(_suppliers(50))
    grouped = await _indexed(database).search_node_labels(
        {"Supplier": ["name"], "Invoice": ["memo"], "Receipt": []}, ["kestrel"], 2
    )
    assert [props["node_id"] for props, _hits in grouped["Supplier"]] == [
        "Supplier:us|K-0",
        "Supplier:us|K-1",
    ]
    assert len(grouped["Invoice"]) == 2 and grouped["Receipt"] == []
    ((_sql, params, _types),) = database.queries
    assert params["labels"] == ["Invoice", "Supplier"]
    assert database.returned == 4 + 4 and database.reads == []


@pytest.mark.parametrize(
    ("label", "terms"),
    [
        ("Supplier", ["\u0130stanbul".lower()]),
        ("Supplier", ["kestrel", ""]),
        ("Supplier", ["kestrel", "-"]),
        ("Supplier", ["kestrel", " . "]),
        ("Supplier", ["x\ny"]),
        ("Supplier", ["x\ty"]),
        ("Supplier", ["x\r\ny"]),
        ("Supplier", ["k" * (SEARCH_TERMS_CHARACTERS_LIMIT + 1)]),
        ("Supplier", [f"term{n}" for n in range(SEARCH_TERMS_LIMIT + 1)]),
        ("Event", ["kestrel"]),
    ],
)
async def test_what_the_index_cannot_answer_reads_the_types_whole(label, terms):
    nodes = _suppliers(3)
    nodes.append(("Supplier", {"node_id": "Supplier:tr|1", "name": "\u0130STANBUL - x\ny x\ty"}))
    nodes.append(("Supplier", {"node_id": "Supplier:us|NL", "name": "x\r\ny"}))
    nodes.append(("Event", {"node_id": "e1", "name": "kestrel event"}))
    everything = [props for node_label, props in nodes if node_label == label]
    database = _Database(nodes)
    store = _indexed(database)
    assert await store.search_nodes(label, ["name"], terms, 9) == score_node_matches(
        label, everything, ["name"], terms, 9
    )
    assert database.queries == [] and len(database.reads) == 1
    grouped = await store.search_node_labels({label: ["name"], "Invoice": ["memo"]}, terms, 9)
    assert grouped[label] == score_node_matches(label, everything, ["name"], terms, 9)
    assert database.queries == [] and len(database.reads) == 2


async def test_nothing_is_read_without_terms_or_fields():
    database = _Database(_suppliers(3))
    store = _indexed(database)
    assert await store.search_nodes("Supplier", ["name"], [], 5) == []
    assert await store.search_nodes("Supplier", [], ["kestrel"], 5) == []
    assert await store.search_nodes("Supplier", ["name"], ["kestrel"], 0) == []
    assert await store.read_search_rows({"Supplier": []}, ["kestrel"]) == []
    assert await store.read_search_rows({}, ["kestrel"]) == []
    assert await store.read_search_rows({"Supplier": ["name"]}, []) == []
    assert database.queries == [] and database.reads == []
