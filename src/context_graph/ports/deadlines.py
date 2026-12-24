"""Read budgets that reach the storage client (ADR-0019, issue #32).

A caller that stops waiting does not stop the work a backend has already
started. A budget set here travels with the request, through ``await`` and
``asyncio.to_thread``, so an adapter can hand the time that is left to its
native client and the backend ends the read itself.

Two contracts use it:

- ``timeout_s`` on a ``GraphReads`` operation bounds that one operation.
- A route may set a budget for the whole request; every storage read made
  while it is active gets the time remaining.

Nested budgets never extend an outer one: the earliest deadline applies.
Backends with no native deadline ignore the budget.
"""

from __future__ import annotations

import asyncio
import functools
import time
from contextlib import contextmanager
from contextvars import ContextVar
from typing import TYPE_CHECKING, Any

import structlog

from context_graph.ports.errors import StorageTimeoutError

if TYPE_CHECKING:
    from collections.abc import Callable, Coroutine, Iterator

log = structlog.get_logger(__name__)

# A read that uses more than this share of its budget is logged, so budgets can
# later be set from what reads actually take instead of from a blanket default.
SLOW_READ_BUDGET_SHARE = 0.5

_read_deadline: ContextVar[float | None] = ContextVar("read_deadline", default=None)


@contextmanager
def read_budget(seconds: float | None, operation: str = "") -> Iterator[None]:
    """Bound every storage read made inside the block to ``seconds`` in total.

    ``operation`` names the block in the ``slow_read`` log line. The line is
    written when the block times out, or when it takes more than
    ``SLOW_READ_BUDGET_SHARE`` of the time it actually had, which is less
    than ``seconds`` when an outer budget ends sooner.
    """
    if seconds is None:
        yield
        return
    started = time.monotonic()
    outer = _read_deadline.get()
    deadline = started + seconds if outer is None else min(outer, started + seconds)
    effective_seconds = max(deadline - started, 0.0)
    token = _read_deadline.set(deadline)
    outcome = "completed"
    try:
        yield
    except TimeoutError:
        outcome = "timed_out"
        raise
    except asyncio.CancelledError:
        # The caller stopped waiting, for example the route's own time limit.
        outcome = "cancelled"
        raise
    except Exception:
        outcome = "failed"
        raise
    finally:
        _read_deadline.reset(token)
        elapsed = time.monotonic() - started
        if outcome == "timed_out" or elapsed > effective_seconds * SLOW_READ_BUDGET_SHARE:
            log.warning(
                "slow_read",
                operation=operation or "unnamed",
                outcome=outcome,
                elapsed_ms=round(elapsed * 1000, 1),
                budget_ms=round(effective_seconds * 1000, 1),
            )


def remaining_read_seconds() -> float | None:
    """Seconds left in the active read budget, or None when no budget is set.

    Raises ``StorageTimeoutError`` once the budget is spent, so a read that
    would start late is never sent to the backend.
    """
    deadline = _read_deadline.get()
    if deadline is None:
        return None
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise StorageTimeoutError("read budget spent before the storage call started")
    return remaining


def bounded_by_timeout_s[**Params, ResultT](
    operation: Callable[Params, Coroutine[Any, Any, ResultT]],
) -> Callable[Params, Coroutine[Any, Any, ResultT]]:
    """Apply an operation's ``timeout_s`` keyword as a read budget for its storage reads."""

    @functools.wraps(operation)
    async def bounded(*args: Params.args, **kwargs: Params.kwargs) -> ResultT:
        timeout_s = kwargs.get("timeout_s")
        budget = timeout_s if isinstance(timeout_s, (int, float)) else None
        with read_budget(budget, operation.__name__):
            return await operation(*args, **kwargs)

    return bounded
