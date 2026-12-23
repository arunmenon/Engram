"""A read budget reaches the Spanner client as its timeout, so Spanner ends the read (#32)."""

from __future__ import annotations

import asyncio
from contextlib import contextmanager

import pytest
from structlog.testing import capture_logs

from context_graph.adapters.spanner.graph import SpannerGraphStore
from context_graph.adapters.spanner.log import SpannerEventLog
from context_graph.ports.deadlines import (
    bounded_by_timeout_s,
    read_budget,
    remaining_read_seconds,
)
from context_graph.ports.errors import StorageTimeoutError


class _Snapshot:
    def __init__(self, calls):
        self.calls = calls

    def execute_sql(self, sql, params=None, param_types=None, **options):
        self.calls.append(("sql", options))
        return []

    def read(self, table, columns, keyset, index="", **options):
        self.calls.append(("read", options))
        return []


class _Database:
    def __init__(self):
        self.calls = []

    @contextmanager
    def snapshot(self, **_kwargs):
        yield _Snapshot(self.calls)


def test_no_budget_means_no_deadline():
    assert remaining_read_seconds() is None


def test_remaining_time_counts_down_inside_a_budget():
    with read_budget(5.0):
        remaining = remaining_read_seconds()
    assert remaining is not None
    assert 4.0 < remaining <= 5.0
    assert remaining_read_seconds() is None


def test_inner_budget_cannot_extend_the_outer_one():
    with read_budget(1.0), read_budget(60.0):
        remaining = remaining_read_seconds()
    assert remaining is not None
    assert remaining <= 1.0


def test_inner_budget_can_shorten_the_outer_one():
    with read_budget(60.0), read_budget(1.0):
        remaining = remaining_read_seconds()
    assert remaining is not None
    assert remaining <= 1.0


def test_spent_budget_refuses_to_start_a_read():
    with read_budget(0.0), pytest.raises(StorageTimeoutError):
        remaining_read_seconds()


@pytest.mark.asyncio
async def test_timeout_s_keyword_becomes_the_budget_of_one_operation():
    seen: list[float | None] = []

    class Reads:
        @bounded_by_timeout_s
        async def operation(self, *, timeout_s: float | None = None) -> None:
            seen.append(remaining_read_seconds())

    await Reads().operation(timeout_s=2.0)
    await Reads().operation()
    assert seen[0] is not None
    assert seen[0] <= 2.0
    assert seen[1] is None


@pytest.mark.asyncio
async def test_spanner_graph_query_and_read_carry_the_remaining_budget():
    database = _Database()
    store = SpannerGraphStore(database)
    with read_budget(3.0):
        await store._query("SELECT 1")
        await store._read("GraphNodes", ["node_id"], None)
    for _kind, options in database.calls:
        assert 0 < options["timeout"] <= 3.0
    assert [kind for kind, _ in database.calls] == ["sql", "read"]


@pytest.mark.asyncio
async def test_spanner_graph_reads_keep_client_defaults_without_a_budget():
    database = _Database()
    store = SpannerGraphStore(database)
    await store._query("SELECT 1")
    await store._read("GraphNodes", ["node_id"], None)
    assert [options for _kind, options in database.calls] == [{}, {}]


@pytest.mark.asyncio
async def test_spent_budget_sends_nothing_to_spanner():
    database = _Database()
    store = SpannerGraphStore(database)
    with read_budget(0.0), pytest.raises(StorageTimeoutError):
        await store._query("SELECT 1")
    assert database.calls == []


@pytest.mark.asyncio
async def test_budget_set_by_a_request_reaches_reads_started_in_child_tasks():
    database = _Database()
    store = SpannerGraphStore(database)
    with read_budget(3.0):
        await asyncio.gather(store._query("SELECT 1"), store._query("SELECT 2"))
    assert len(database.calls) == 2
    for _kind, options in database.calls:
        assert 0 < options["timeout"] <= 3.0


@pytest.mark.asyncio
async def test_spanner_event_log_query_carries_the_remaining_budget():
    database = _Database()
    event_log = SpannerEventLog.__new__(SpannerEventLog)
    event_log._database = database
    event_log._tenant_fence = None
    event_log._tenant_read_operation = "read"

    async def run(function, *args):
        return function(*args)

    event_log._run = run
    with read_budget(3.0):
        await event_log._query("SELECT 1")
    ((_kind, options),) = database.calls
    assert 0 < options["timeout"] <= 3.0


def test_read_using_most_of_its_budget_is_logged(monkeypatch):
    clock = iter([100.0, 100.8])
    monkeypatch.setattr("context_graph.ports.deadlines.time.monotonic", lambda: next(clock))
    with capture_logs() as logs, read_budget(1.0, "session_edges"):
        pass
    assert logs == [
        {
            "event": "slow_read",
            "log_level": "warning",
            "operation": "session_edges",
            "outcome": "completed",
            "elapsed_ms": 800.0,
            "budget_ms": 1000.0,
        }
    ]


def test_quick_read_is_not_logged():
    with capture_logs() as logs, read_budget(5.0, "session_edges"):
        pass
    assert logs == []


def test_timed_out_read_is_logged_and_still_raises():
    with (
        capture_logs() as logs,
        pytest.raises(StorageTimeoutError),
        read_budget(5.0, "seed_events"),
    ):
        raise StorageTimeoutError("deadline exceeded")
    assert [(line["operation"], line["outcome"]) for line in logs] == [("seed_events", "timed_out")]
