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

import functools
import time
from contextlib import contextmanager
from contextvars import ContextVar
from typing import TYPE_CHECKING, Any

from context_graph.ports.errors import StorageTimeoutError

if TYPE_CHECKING:
    from collections.abc import Callable, Coroutine, Iterator

_read_deadline: ContextVar[float | None] = ContextVar("read_deadline", default=None)


@contextmanager
def read_budget(seconds: float | None) -> Iterator[None]:
    """Bound every storage read made inside the block to ``seconds`` in total."""
    if seconds is None:
        yield
        return
    candidate = time.monotonic() + seconds
    current = _read_deadline.get()
    token = _read_deadline.set(candidate if current is None else min(current, candidate))
    try:
        yield
    finally:
        _read_deadline.reset(token)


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
        with read_budget(timeout_s if isinstance(timeout_s, (int, float)) else None):
            return await operation(*args, **kwargs)

    return bounded
