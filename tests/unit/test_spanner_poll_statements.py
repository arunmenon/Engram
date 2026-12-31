"""The worker poll reads each shard from its cursor through the index (#255).

The Spanner emulator is not part of CI, so these check the statements' shape;
their answers and rows examined were compared on hosted Spanner
(docs/review/ontology-v2/worker-poll-read).
"""

from __future__ import annotations

from contextlib import contextmanager

import pytest

from context_graph.adapters.spanner.subscription import (
    _AFTER_CURSOR,
    _NEXT_UNDELIVERED,
    _UNDELIVERED_COUNT,
    SpannerSubscription,
)

INDEX = "Events@{FORCE_INDEX=EventsByShardPosition}"


def test_the_poll_reads_each_shard_through_the_index_up_to_the_limit():
    per_shard = _NEXT_UNDELIVERED[_NEXT_UNDELIVERED.index("ARRAY(") :]
    per_shard = per_shard[: per_shard.index(")) AS e")]
    assert INDEX in per_shard
    assert "e.shard = c.shard" in per_shard
    assert per_shard.endswith("ORDER BY e.commit_ts, e.batch_index, e.event_id LIMIT @limit")
    # ... and the merged result is cut once more, in the same order
    assert _NEXT_UNDELIVERED.endswith(
        "WHERE c.group_name = @group ORDER BY e.commit_ts, e.batch_index, e.event_id LIMIT @limit"
    )


def test_the_cursor_condition_gives_the_index_a_starting_point():
    assert "e.commit_ts >= c.commit_ts AND (e.commit_ts > c.commit_ts OR" in _AFTER_CURSOR
    assert "e.in_log" in _AFTER_CURSOR
    assert "e.event_id > c.event_id" in _AFTER_CURSOR


def test_the_lag_count_reads_the_index_from_each_cursor():
    assert INDEX in _UNDELIVERED_COUNT
    assert "JOIN@{JOIN_METHOD=APPLY_JOIN}" in _UNDELIVERED_COUNT
    assert _UNDELIVERED_COUNT.endswith("WHERE c.group_name = @group")


class _Snapshot:
    def __init__(self, statements):
        self._statements = statements

    def execute_sql(self, sql, params=None, param_types=None, **_options):
        self._statements.append((sql, params))
        return [[7]]


class _Database:
    def __init__(self):
        self.statements = []

    @contextmanager
    def snapshot(self, **_options):
        yield _Snapshot(self.statements)


@pytest.mark.asyncio
async def test_lag_sends_the_count_statement_for_its_group():
    database = _Database()
    assert await SpannerSubscription(database, "group-a", "consumer-1").lag() == 7
    ((sql, params),) = database.statements
    assert sql == _UNDELIVERED_COUNT
    assert params["group"] == "group-a"
