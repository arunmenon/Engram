"""Spanner node lookups send text equality to the database, and filter exactly after (#167)."""

from __future__ import annotations

from contextlib import contextmanager

import pytest

from context_graph.adapters.spanner.graph import SpannerGraphStore


class _Snapshot:
    def __init__(self, log, rows):
        self.log, self.rows = log, rows

    def execute_sql(self, sql, params=None, param_types=None):
        self.log.append(("sql", sql, params))
        return [[row] for row in self.rows]

    def read(self, table, columns, keyset, index=""):
        self.log.append(("read", table, None))
        return [[row] for row in self.rows]


class _Database:
    def __init__(self, rows):
        self.log, self.rows = [], rows

    @contextmanager
    def snapshot(self, **_kwargs):
        yield _Snapshot(self.log, self.rows)


ROWS = [
    {"node_id": "Order:us|7", "order_number": "7", "scope": "us"},
    {"node_id": "Order:us|8", "order_number": 7, "scope": "us"},
]


@pytest.mark.asyncio
async def test_text_equality_is_sent_as_parameters_and_checked_again():
    database = _Database(ROWS)
    found = await SpannerGraphStore(database).find_nodes(
        "Order", {"order_number": "7", "scope": "us"}, 5
    )
    assert [row["node_id"] for row in found] == ["Order:us|7"]
    ((kind, sql, params),) = database.log
    assert kind == "sql"
    assert "JSON_VALUE(props, '$.order_number') IN UNNEST(@v0)" in sql
    assert "JSON_VALUE(props, '$.scope') IN UNNEST(@v1)" in sql
    assert params == {"label": "Order", "v0": ["7"], "v1": ["us"]}


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "equals",
    [{"order_number": 7}, {"open": True}, {"total": 1.5}, {"bad name') OR TRUE --": "x"}, {}],
)
async def test_other_values_and_unusual_names_read_the_label_and_filter(equals):
    database = _Database(ROWS)
    await SpannerGraphStore(database).find_nodes("Order", equals, 5)
    assert [entry[0] for entry in database.log] == ["read"]


@pytest.mark.asyncio
async def test_batched_conditions_share_one_narrowed_query():
    database = _Database(ROWS)
    conditions = [{"order_number": "7", "scope": "us"}, {"order_number": "9", "scope": "eu"}]
    answers = await SpannerGraphStore(database).find_nodes_matching("Order", conditions, 5)
    assert [[row["node_id"] for row in answer] for answer in answers] == [["Order:us|7"], []]
    ((_kind, _sql, params),) = database.log
    assert params == {"label": "Order", "v0": ["7", "9"], "v1": ["eu", "us"]}


@pytest.mark.asyncio
async def test_mixed_value_kinds_for_a_property_are_not_narrowed():
    database = _Database(ROWS)
    conditions = [{"order_number": "7"}, {"order_number": 7}]
    answers = await SpannerGraphStore(database).find_nodes_matching("Order", conditions, 5)
    assert [[row["node_id"] for row in answer] for answer in answers] == [
        ["Order:us|7"],
        ["Order:us|8"],
    ]
    assert [entry[0] for entry in database.log] == ["read"]


@pytest.mark.asyncio
async def test_session_lookup_keeps_its_index():
    database = _Database([])
    await SpannerGraphStore(database)._find_nodes("Event", {"session_id": "s1"})
    ((_kind, sql, params),) = database.log
    assert "FORCE_INDEX=GraphNodesBySession" in sql and params["session_id"] == "s1"
