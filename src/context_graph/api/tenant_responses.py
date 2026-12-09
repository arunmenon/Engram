"""Private tenant-child response authorization; production enablement is separate."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any
from urllib.parse import parse_qs

from starlette.responses import JSONResponse

from context_graph.ports.errors import RuntimeFencedError
from context_graph.tenancy import Principal

if TYPE_CHECKING:
    from fastapi import FastAPI
    from starlette.types import ASGIApp, Message, Receive, Scope, Send

    from context_graph.tenancy import TenantBinding


class _ResponseRefusedError(Exception):
    pass


_REQUEST_BODY_BOUND = 1024 * 1024


def _names_cursor(raw: bytes) -> bool:
    """True when a JSON object body carries a non-null top-level ``cursor``."""
    found = False

    def pairs(items: list[tuple[str, Any]]) -> dict[str, Any]:
        return {"__cursor__": any(k == "cursor" and v is not None for k, v in items)}

    try:
        parsed = json.loads(raw, object_pairs_hook=pairs)
    except (ValueError, RecursionError):
        return False  # The handler rejects a body it cannot parse.
    if isinstance(parsed, dict):
        found = bool(parsed.get("__cursor__"))
    return found


def _without_continuation(start: Message, body: bytes) -> tuple[Message, bytes]:
    """Drop a continuation token the tenant route would refuse; keep ``has_more``."""
    headers = list(start.get("headers", []))
    content_type = next((v for k, v in headers if k.lower() == b"content-type"), b"")
    if not content_type.startswith(b"application/json") or b'"cursor"' not in body:
        return start, body
    try:
        payload = json.loads(body)
    except ValueError:
        return start, body
    pagination = payload.get("pagination") if isinstance(payload, dict) else None
    if not isinstance(pagination, dict) or pagination.get("cursor") is None:
        return start, body
    pagination["cursor"] = None
    rewritten = json.dumps(payload, separators=(",", ":")).encode()
    headers = [(k, v) for k, v in headers if k.lower() != b"content-length"]
    headers.append((b"content-length", str(len(rewritten)).encode()))
    return {**start, "headers": headers}, rewritten


class TenantResponseGuard:
    """Fresh active checks bracket execution, including cached/empty responses.

    Only bounded nonstreaming responses are released. The final strong check is
    the authorization linearization point; network send can overlap a later
    activation. Epochs must never be reused after freeze/reactivation.
    """

    def __init__(
        self,
        app: ASGIApp,
        *,
        child: FastAPI,
        binding: TenantBinding,
        max_body_bytes: int = 8 * 1024 * 1024,
    ) -> None:
        self.app = app
        self.child = child
        self.binding = binding
        if max_body_bytes < 1:
            raise ValueError("Response bound must be positive")
        self.max_body_bytes = max_body_bytes

    async def _check(self) -> None:
        stores = getattr(self.child.state, "stores", None)
        check = getattr(stores, "tenant_read_check", None)
        if check is None:
            raise RuntimeFencedError("Tenant authorization check unavailable")
        try:
            await check()
        except RuntimeFencedError:
            raise
        except Exception as exc:
            raise RuntimeFencedError("Tenant authorization check unavailable") from exc

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        principal = scope.get("engram.principal")
        if not isinstance(principal, Principal):
            await JSONResponse({"detail": "Tenant authentication required"}, 401)(
                scope, receive, send
            )
            return
        if principal.tenant_id != self.binding.tenant_id:
            await JSONResponse({"detail": "Tenant is not authorized"}, 403)(scope, receive, send)
            return
        # Until tenant-bound cursors and bounded import outcomes are implemented,
        # reject these private entry paths before handlers can commit effects.
        path = scope.get("path", "").rstrip("/")
        if path == "/v1/events/import":
            await JSONResponse({"detail": "Tenant streaming import unavailable"}, 503)(
                scope, receive, send
            )
            return
        if "cursor" in parse_qs(
            scope.get("query_string", b"").decode("latin1"), keep_blank_values=True
        ):
            await JSONResponse({"detail": "Tenant cursor unavailable"}, 400)(scope, receive, send)
            return
        # A cursor in a JSON body is the same continuation request. Event ingestion
        # bodies carry no cursor, may be compressed and have their own bound.
        if scope.get("method") in {"POST", "PUT", "PATCH"} and not path.startswith("/v1/events"):
            chunks = bytearray()
            while True:
                message = await receive()
                if message["type"] != "http.request":
                    return  # Client disconnected before sending a complete request.
                chunks.extend(message.get("body", b""))
                if len(chunks) > _REQUEST_BODY_BOUND:
                    await JSONResponse({"detail": "Tenant request body too large"}, 413)(
                        scope, receive, send
                    )
                    return
                if not message.get("more_body", False):
                    break
            if _names_cursor(bytes(chunks)):
                await JSONResponse({"detail": "Tenant cursor unavailable"}, 400)(
                    scope, receive, send
                )
                return
            request_body, delivered, upstream = bytes(chunks), False, receive

            async def replay() -> Message:
                nonlocal delivered
                if not delivered:
                    delivered = True
                    return {"type": "http.request", "body": request_body, "more_body": False}
                return await upstream()

            receive = replay
        start: Message | None = None
        body_size = 0
        body = bytearray()
        completed = False
        released = False

        async def guarded_send(message: Message) -> None:
            nonlocal start, body_size, completed, released
            if message["type"] == "http.response.start":
                if start is not None:
                    raise _ResponseRefusedError("Duplicate response start")
                start = message
                return
            if message["type"] != "http.response.body" or start is None or completed:
                raise _ResponseRefusedError("Unsupported tenant response")
            body_size += len(message.get("body", b""))
            if body_size > self.max_body_bytes:
                raise _ResponseRefusedError("Tenant response exceeds bound")
            body.extend(message.get("body", b""))
            if message.get("more_body", False):
                return
            completed = True
            await self._check()
            released = True
            head, payload = _without_continuation(start, bytes(body))
            await send(head)
            await send({"type": "http.response.body", "body": payload})

        try:
            await self._check()
            await self.app(scope, receive, guarded_send)
            if not completed:
                raise _ResponseRefusedError("Incomplete tenant response")
        except (RuntimeFencedError, _ResponseRefusedError):
            if released:
                raise  # A network/background failure cannot retract a released response.
            await JSONResponse({"detail": "Tenant runtime unavailable"}, 503)(scope, receive, send)
