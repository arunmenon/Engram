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
        return [[row, None] for row in self.rows]

    def read(self, table, columns, keyset, index=""):
        self.log.append(("read", table, None))
        return [[row, None] for row in self.rows]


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
    assert (
        "CONCAT(JSON_VALUE(props, '$.order_number'), @separator, JSON_VALUE(props, '$.scope'))"
        " IN UNNEST(@wanted)" in sql
    )
    assert params == {"label": "Order", "wanted": ["7\x1fus"], "separator": "\x1f"}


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
    assert params == {"label": "Order", "wanted": ["7\x1fus", "9\x1feu"], "separator": "\x1f"}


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
    assert "FORCE_INDEX=GraphNodesBySession" in sql and params["session_ids"] == ["s1"]


@pytest.mark.asyncio
async def test_the_selection_view_narrows_single_and_batched_lookups_too():
    """Retrieval reads through ComposedReadView; it must not fall back to the whole type."""
    from context_graph.adapters.composed_reads import ComposedReadView, ReadScope

    class _Keyed(_Snapshot):
        def read(self, table, columns, keyset, index=""):
            assert keyset.keys, "the view may read records by key, never the whole type"
            self.log.append(("keyed", table, None))
            wanted = {tuple(key) for key in keyset.keys}
            return [
                ["Order", row["node_id"], row, None]
                for row in self.rows
                if ("Order", row["node_id"]) in wanted
            ]

    class _KeyedDatabase(_Database):
        @contextmanager
        def snapshot(self, **_kwargs):
            yield _Keyed(self.log, self.rows)

    scope = ReadScope("test", frozenset({"Order"}), frozenset(), (("Order", "node_id"),))
    database = _KeyedDatabase(ROWS)
    view = ComposedReadView(SpannerGraphStore(database), scope)

    found = await view.find_nodes("Order", {"order_number": "7"}, 5)
    assert [row["node_id"] for row in found] == ["Order:us|7"]
    answers = await view.find_nodes_matching(
        "Order", [{"order_number": "7", "scope": "us"}, {"order_number": "9", "scope": "us"}], 5
    )
    assert [[row["node_id"] for row in answer] for answer in answers] == [["Order:us|7"], []]
    queries = [params for kind, _sql, params in database.log if kind == "sql"]
    assert queries == [
        {"label": "Order", "wanted": ["7"]},
        {"label": "Order", "wanted": ["7\x1fus", "9\x1fus"], "separator": "\x1f"},
    ]


@pytest.mark.asyncio
async def test_several_sessions_use_the_session_index_and_odd_values_do_not_crash():
    database = _Database([])
    store = SpannerGraphStore(database)
    await store.find_nodes_matching("Event", [{"session_id": "s2"}, {"session_id": "s1"}], 5)
    ((_kind, sql, params),) = database.log
    assert "FORCE_INDEX=GraphNodesBySession" in sql and params["session_ids"] == ["s1", "s2"]

    database.log.clear()
    await store.find_nodes_matching("Event", [{"session_id": ["s1", "s2"]}], 5)
    await store.find_nodes_matching("Event", [{"session_id": "s1"}, {"order_number": "7"}], 5)
    assert [entry[0] for entry in database.log] == ["read", "read"]
    assert await store.read_label_nodes_any("Event", []) == []


@pytest.mark.asyncio
async def test_a_batch_is_narrowed_up_to_the_value_limit_and_not_beyond():
    from context_graph.adapters.spanner.graph import PUSHED_VALUES_LIMIT

    def batch(count):
        return [{"order_number": str(n), "scope": "us"} for n in range(count)]

    database = _Database(ROWS)
    store = SpannerGraphStore(database)
    await store.find_nodes_matching("Order", batch(PUSHED_VALUES_LIMIT), 5)
    await store.find_nodes_matching("Order", batch(PUSHED_VALUES_LIMIT + 1), 5)
    assert [entry[0] for entry in database.log] == ["sql", "read"]
    assert len(database.log[0][2]["wanted"]) == PUSHED_VALUES_LIMIT


@pytest.mark.asyncio
async def test_find_latest_narrows_by_its_equality_and_orders_exactly():
    rows = [
        {"node_id": "D:1", "environment": "prod", "started_at": "2026-01-01T00:00:00+00:00"},
        {"node_id": "D:3", "environment": "prod", "started_at": "2026-01-02T00:00:00+00:00"},
        {"node_id": "D:2", "environment": "prod", "started_at": "2026-01-02T00:00:00+00:00"},
        {"node_id": "D:9", "environment": "prod"},
    ]
    database = _Database(rows)
    store = SpannerGraphStore(database)
    latest = await store.find_latest("Deployment", {"environment": "prod"}, "started_at", None)
    assert latest["node_id"] == "D:3"
    before = await store.find_latest(
        "Deployment", {"environment": "prod"}, "started_at", "2026-01-01T12:00:00+00:00"
    )
    assert before["node_id"] == "D:1"
    assert [params for _kind, _sql, params in database.log] == [
        {"label": "Deployment", "wanted": ["prod"]}
    ] * 2


@pytest.mark.asyncio
async def test_nothing_is_read_when_the_tenant_check_refuses():
    class _Refusing:
        def check_database(self, _database):
            return None

        def check(self, _snapshot, *, operation):
            raise PermissionError("tenant is not active")

    database = _Database(ROWS)
    store = SpannerGraphStore(database, tenant_fence=_Refusing())
    with pytest.raises(PermissionError):
        await store.find_nodes("Order", {"order_number": "7"}, 5)
    assert database.log == []
