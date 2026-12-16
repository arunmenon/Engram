"""Scoped prompt outcomes. A generated response alone does not prove provider coverage."""

from __future__ import annotations

import hashlib
from contextlib import asynccontextmanager, contextmanager
from contextvars import ContextVar
from dataclasses import asdict, dataclass
from typing import TYPE_CHECKING, Literal

import structlog

from context_graph.ports.errors import RuntimeFencedError

if TYPE_CHECKING:
    from collections.abc import AsyncIterator, Awaitable, Callable, Iterator

    from context_graph.tenancy import TenantBinding

log = structlog.get_logger(__name__)


def record_loaded_manifest(binding: TenantBinding | None, *, consumer: str | None = None) -> None:
    """Record process configuration after startup, independent of model dispatch."""
    if binding is None or binding.prompt_manifest_digest is None:
        return
    log.info(
        "prompt_manifest_loaded",
        role="worker" if consumer is not None else "api",
        consumer=consumer,
        manifest_digest=binding.prompt_manifest_digest,
        bundle_digest=binding.bundle_digest,
        epoch=binding.epoch,
    )


@dataclass(frozen=True)
class PromptOutcome:
    step: Literal["intent", "hyde", "extraction"]
    outcome: Literal["generated", "skipped", "fallback", "error"]
    reason: str
    manifest_digest: str | None
    pack: str | None = None

    def emit(self) -> None:
        pending = _deferred.get()
        if pending is not None:
            pending.append(self)
            return
        log.info("prompt_outcome", **asdict(self))
        captured = _capture.get()
        if captured is not None:
            captured.append(self)


_deferred: ContextVar[list[PromptOutcome] | None] = ContextVar("pending_outcomes", default=None)
_capture: ContextVar[list[PromptOutcome] | None] = ContextVar("prompt_outcomes", default=None)


@contextmanager
def capture_prompt_outcomes() -> Iterator[list[PromptOutcome]]:
    """Collect one evaluation's outcomes, including awaited child tasks."""
    outcomes: list[PromptOutcome] = []
    token = _capture.set(outcomes)
    try:
        yield outcomes
    finally:
        _capture.reset(token)


@dataclass(frozen=True)
class PromptDispatch:
    """One SDK invocation. Retries and remote execution are provider concerns."""

    step: Literal["intent", "hyde", "extraction"]
    manifest_digest: str | None
    pack: str | None = None

    def emit(self, prompt: str, *, scripted: bool = False) -> None:
        transport = "scripted" if scripted else "sdk"
        log.info("prompt_dispatch", transport=transport, **asdict(self))
        captured = _attempts.get()
        if captured is not None:
            captured.append(
                {
                    **asdict(self),
                    "transport": transport,
                    "request_digest": "sha256:" + hashlib.sha256(prompt.encode()).hexdigest(),
                }
            )


_attempts: ContextVar[list[dict[str, str | None]] | None] = ContextVar(
    "prompt_attempts", default=None
)


@contextmanager
def capture_prompt_dispatches() -> Iterator[list[dict[str, str | None]]]:
    """Request fingerprints stay inside the evaluation and out of service logs."""
    attempts: list[dict[str, str | None]] = []
    token = _attempts.set(attempts)
    try:
        yield attempts
    finally:
        _attempts.reset(token)


_pending: ContextVar[PromptDispatch | None] = ContextVar("pending_dispatch", default=None)


@contextmanager
def dispatch_scope(dispatch: PromptDispatch) -> Iterator[None]:
    """Carry the caller's scope across the shared text generation port."""
    token = _pending.set(dispatch)
    try:
        yield
    finally:
        _pending.reset(token)


def record_text_dispatch(prompt: str, *, scripted: bool = False) -> None:
    dispatch = _pending.get()
    if dispatch is not None:
        dispatch.emit(prompt, scripted=scripted)


@dataclass(frozen=True)
class PromptAuthority:
    """Recheck the bound control row around a model call, including on drain."""

    check: Callable[[], Awaitable[None]] | None

    async def require(self, dispatch: PromptDispatch) -> None:
        try:
            if self.check is None:
                raise RuntimeFencedError("Missing prompt authority")
            await self.check()
        except Exception:
            PromptOutcome(
                dispatch.step, "error", "authority_denied", dispatch.manifest_digest, dispatch.pack
            ).emit()
            raise RuntimeFencedError("Prompt authority unavailable") from None


@asynccontextmanager
async def authorized_dispatch(
    authority: PromptAuthority | None, dispatch: PromptDispatch
) -> AsyncIterator[None]:
    """Publish adapter outcomes only if the caller can still use the response."""
    if authority is None:
        yield
        return
    await authority.require(dispatch)
    outcomes: list[PromptOutcome] = []
    token = _deferred.set(outcomes)
    try:
        yield
    finally:
        _deferred.reset(token)
    await authority.require(dispatch)
    for outcome in outcomes:
        outcome.emit()
