"""Counts which events queries returned, and saves the counts in batches.

Read counts feed ranking and retention, so they may lag a few seconds behind.
Saving them inside each query would make the caller wait for a write and make
concurrent queries compete for the same popular events. Queries note the
events here instead, and one background task saves the totals.

Counts are approximate by design: a crash loses the last interval, and a batch
that fails to save is dropped, because retrying it could count it twice.
"""

from __future__ import annotations

import asyncio
import contextlib
from collections import Counter
from datetime import UTC, datetime
from typing import TYPE_CHECKING

import structlog

if TYPE_CHECKING:
    from collections.abc import Iterable

    from context_graph.ports.graph_reads import GraphReads

logger = structlog.get_logger(__name__)


class AccessRecorder:
    """Collects event reads in memory; one task writes them every interval."""

    def __init__(
        self, graph: GraphReads, *, flush_interval_s: float = 5.0, max_pending_events: int = 10_000
    ) -> None:
        self._graph = graph
        self._flush_interval_s = flush_interval_s
        self._max_pending_events = max_pending_events
        self._pending: Counter[str] = Counter()
        self._last_read_at = ""
        self._dropped = 0
        self._task: asyncio.Task[None] | None = None

    def note(self, event_ids: Iterable[str]) -> None:
        """Remember that a query returned these events. Never waits or writes."""
        noted = False
        for event_id in event_ids:
            if event_id in self._pending or len(self._pending) < self._max_pending_events:
                self._pending[event_id] += 1
                noted = True
            else:
                self._dropped += 1
        if noted:
            self._last_read_at = datetime.now(UTC).isoformat()

    def start(self) -> None:
        if self._task is None:
            self._task = asyncio.create_task(self._run())

    async def stop(self) -> None:
        """Stop the task and save what is pending. Call before closing the stores."""
        if self._task is not None:
            self._task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._task
            self._task = None
        await self.flush()

    async def flush(self) -> None:
        """Save the pending counts. A failure is logged and never raised."""
        if self._dropped:
            logger.warning("access_counts_over_limit", reads_dropped=self._dropped)
            self._dropped = 0
        if not self._pending:
            return
        counts, self._pending = self._pending, Counter()
        try:
            await self._graph.record_access(list(counts.elements()), self._last_read_at)
        except Exception as exc:
            logger.warning(
                "access_counts_not_saved", events=len(counts), error_type=type(exc).__name__
            )

    async def _run(self) -> None:
        while True:
            await asyncio.sleep(self._flush_interval_s)
            # Shielded so that stop() cannot abandon a save that has started
            save = asyncio.ensure_future(self.flush())
            try:
                await asyncio.shield(save)
            except asyncio.CancelledError:
                await save
                raise
