"""Event reads that are given no session return at once, without a storage read (#256)."""

from __future__ import annotations

import pytest

from context_graph.adapters.graph_ops import GraphOperationReads


class _RefusingOperations:
    """Storage primitives that fail the test if any of them is used."""

    def __getattr__(self, name: str):
        raise AssertionError(f"storage was read through {name}")


@pytest.mark.asyncio
@pytest.mark.parametrize("strategy", ["general", "causal_roots", "entity_hubs", "user_profile"])
async def test_seed_events_without_a_session_reads_nothing(strategy: str) -> None:
    reads = GraphOperationReads(_RefusingOperations())  # type: ignore[arg-type]
    assert await reads.seed_events(strategy, None, 10) == []


@pytest.mark.asyncio
async def test_cross_session_events_without_a_session_reads_nothing() -> None:
    reads = GraphOperationReads(_RefusingOperations())  # type: ignore[arg-type]
    assert await reads.cross_session_entity_events(None, 10) == []
