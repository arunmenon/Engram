"""A read budget reaches the Spanner client as its timeout, so Spanner ends the read (#32)."""

from __future__ import annotations

import asyncio
import time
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


class _SlowEntryDatabase(_Database):
    """Entering the snapshot takes time, as session acquisition and the tenant check do."""

    def __init__(self, entry_seconds):
        super().__init__()
        self.entry_seconds = entry_seconds

    @contextmanager
    def snapshot(self, **_kwargs):
        time.sleep(self.entry_seconds)
        yield _Snapshot(self.calls)


@pytest.mark.asyncio
async def test_time_spent_entering_the_snapshot_is_taken_off_the_client_timeout():
    database = _SlowEntryDatabase(0.3)
    with read_budget(1.0):
        await SpannerGraphStore(database)._query("SELECT 1")
        await SpannerGraphStore(database)._read("GraphNodes", ["node_id"], None)
    for _kind, options in database.calls:
        assert 0 < options["timeout"] <= 0.7
    first, second = (options["timeout"] for _kind, options in database.calls)
    assert second < first - 0.25


@pytest.mark.asyncio
async def test_budget_spent_while_entering_the_snapshot_sends_nothing():
    database = _SlowEntryDatabase(0.2)
    with read_budget(0.1), pytest.raises(StorageTimeoutError):
        await SpannerGraphStore(database)._query("SELECT 1")
    assert database.calls == []


class _DeadlineSnapshot:
    def execute_sql(self, sql, params=None, param_types=None, **options):
        return self._rows()

    def read(self, table, columns, keyset, index="", **options):
        return self._rows()

    @staticmethod
    def _rows():
        from google.api_core.exceptions import DeadlineExceeded

        yield from ()
        raise DeadlineExceeded("deadline exceeded while streaming rows")


class _DeadlineDatabase:
    @contextmanager
    def snapshot(self, **_kwargs):
        yield _DeadlineSnapshot()


@pytest.mark.asyncio
async def test_client_deadline_during_row_streaming_is_the_neutral_timeout_error():
    store = SpannerGraphStore(_DeadlineDatabase())
    with pytest.raises(StorageTimeoutError):
        await store._query("SELECT 1")
    with pytest.raises(StorageTimeoutError):
        await store._read("GraphNodes", ["node_id"], None)


@pytest.mark.asyncio
async def test_graph_reads_operation_raises_the_neutral_timeout_error_and_logs_it():
    store = SpannerGraphStore(_DeadlineDatabase())
    with capture_logs() as logs, pytest.raises(StorageTimeoutError):
        await store._reads.get_event_nodes(["event-1"], timeout_s=2.0)
    assert [(line["operation"], line["outcome"]) for line in logs] == [
        ("get_event_nodes", "timed_out")
    ]


@pytest.mark.asyncio
async def test_graph_reads_operation_sends_its_timeout_s_to_the_client():
    database = _Database()
    await SpannerGraphStore(database)._reads.get_event_nodes(["event-1"], timeout_s=2.0)
    assert database.calls
    for _kind, options in database.calls:
        assert 0 < options["timeout"] <= 2.0


def test_log_line_reports_the_time_the_block_actually_had(monkeypatch):
    clock = iter([100.0, 100.5, 100.9, 100.9])
    monkeypatch.setattr("context_graph.ports.deadlines.time.monotonic", lambda: next(clock))
    with capture_logs() as logs, read_budget(1.0, "request"), read_budget(60.0, "session_edges"):
        pass
    inner = logs[0]
    assert (inner["operation"], inner["elapsed_ms"], inner["budget_ms"]) == (
        "session_edges",
        400.0,
        500.0,
    )
