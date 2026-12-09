"""Every route mounted on a tenant child is refused when the tenant is not active (#122).

Frozen, revoked and wrong-owner database states are told apart by the storage fence
(see test_spanner_tenant_control.py). At this layer each surfaces as the same refusal
from ``tenant_read_check``, so the matrix proves that no mounted route can run without it.
"""

from __future__ import annotations

import json
import re
from types import SimpleNamespace
from unittest.mock import AsyncMock

import httpx
import pytest
from starlette.routing import Mount, Route

from context_graph.api.tenant_responses import TenantResponseGuard
from context_graph.api.tenants import _create_bound_child
from context_graph.ports.errors import RuntimeFencedError
from context_graph.tenancy import Principal
from tests.unit.test_tenant_catalog import bind
from tests.unit.test_tenant_responses import guard, scope


def _mounted() -> list[tuple[str, str]]:
    """API routes from the child's own OpenAPI document, plus its plain and mounted routes."""
    child = _create_bound_child(bind("a"))
    found = set()
    for path, operations in child.openapi()["paths"].items():
        for method in operations:
            found.add((method.upper(), re.sub(r"\{[^}]+\}", "x", path)))
    for route in child.routes:
        if isinstance(route, Route):
            for method in sorted((route.methods or set()) - {"HEAD", "OPTIONS"}):
                found.add((method, route.path))
        elif isinstance(route, Mount):
            found.add(("GET", route.path.rstrip("/") + "/"))
    return sorted(found)


MOUNTED = _mounted()


def test_inventory_covers_the_documented_tenant_surface():
    paths = {path for _, path in MOUNTED}
    assert len(MOUNTED) >= 20
    for expected in (
        "/v1/events",
        "/v1/events/batch",
        "/v1/events/import",
        "/v1/query/subgraph",
        "/v1/query/artifacts",
        "/v1/context/x",
        "/v1/health",
    ):
        assert expected in paths, expected


async def _call(method: str, path: str, *, check, principal="a"):
    child = _create_bound_child(bind("a"))
    child.state.stores = SimpleNamespace(tenant_read_check=check)

    async def authenticated(asgi_scope, receive, send):
        asgi_scope = dict(asgi_scope)
        if principal is not None:
            asgi_scope["engram.principal"] = Principal(
                "credential", principal, frozenset({"api", "admin"})
            )
        await child(asgi_scope, receive, send)

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=authenticated, raise_app_exceptions=False),
        base_url="http://test",
    ) as client:
        return await client.request(method, path, json={} if method != "GET" else None)


@pytest.mark.asyncio
@pytest.mark.parametrize("state", ["frozen", "revoked", "wrong-owner"])
@pytest.mark.parametrize(("method", "path"), MOUNTED)
async def test_inactive_tenant_refuses_every_mounted_route(method, path, state):
    check = AsyncMock(side_effect=RuntimeFencedError(f"secret {state} control row"))
    response = await _call(method, path, check=check)
    assert response.status_code == 503, (method, path, response.text)
    assert "secret" not in response.text
    if path.rstrip("/") == "/v1/events/import":
        # Unavailable by design, before any ownership check: not a bypass.
        assert response.json() == {"detail": "Tenant streaming import unavailable"}
        check.assert_not_awaited()
    else:
        assert response.json() == {"detail": "Tenant runtime unavailable"}
        assert check.await_count == 1  # refused at the pre-check; the handler never ran


@pytest.mark.asyncio
@pytest.mark.parametrize(("principal", "status"), [(None, 401), ("b", 403)])
@pytest.mark.parametrize(("method", "path"), MOUNTED)
async def test_missing_or_foreign_principal_reaches_no_route(method, path, principal, status):
    check = AsyncMock()
    response = await _call(method, path, check=check, principal=principal)
    assert response.status_code == status, (method, path)
    check.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize(("method", "path"), MOUNTED)
async def test_active_tenant_is_checked_before_and_after_every_route(method, path):
    if path.rstrip("/") == "/v1/events/import":
        pytest.skip("streaming import is unavailable on tenant routes")
    check = AsyncMock()
    response = await _call(method, path, check=check)
    # Handlers have no real stores here, so their own status varies. What must hold
    # is that the guard let the request through and re-checked before releasing.
    if response.status_code == 500:
        # The handler was reached and failed on the absent stores. Nothing it
        # produced was released, so there was nothing for a second check to guard.
        assert response.json() == {"detail": "Internal server error"}
        assert check.await_count == 1, (method, path)
    else:
        assert check.await_count == 2, (method, path, response.status_code)


def _request(body: bytes):
    sent = False

    async def receive():
        nonlocal sent
        if sent:
            return {"type": "http.disconnect"}
        sent = True
        return {"type": "http.request", "body": body, "more_body": False}

    return receive


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "body",
    [
        b'{"query":"q","cursor":"MTA="}',
        b'{"cursor":null,"cursor":"MTA="}',
        b'{"cursor":""}',
        b'{"cursor":10}',
    ],
)
async def test_body_cursor_is_refused_before_handler_or_storage(body):
    app, checked, sent = AsyncMock(), AsyncMock(), []
    await guard(app, checked)(
        scope(method="POST", path="/v1/query/subgraph"),
        _request(body),
        AsyncMock(side_effect=sent.append),
    )
    app.assert_not_awaited()
    checked.assert_not_awaited()
    assert sent[0]["status"] == 400
    assert json.loads(sent[1]["body"]) == {"detail": "Tenant cursor unavailable"}


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "body",
    [b'{"query":"q","cursor":null}', b'{"query":"cursor","filters":{"cursor":"nested"}}', b"{"],
)
async def test_body_without_a_cursor_reaches_the_handler_intact(body):
    seen = []

    async def app(asgi_scope, receive, send):
        seen.append((await receive())["body"])
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b"ok"})

    sent = []
    await guard(app, AsyncMock())(
        scope(method="POST", path="/v1/query/subgraph"),
        _request(body),
        AsyncMock(side_effect=sent.append),
    )
    assert seen == [body] and sent[0]["status"] == 200


@pytest.mark.asyncio
async def test_oversized_query_body_is_refused_and_event_bodies_are_not_buffered():
    app, sent = AsyncMock(), []
    await guard(app, AsyncMock())(
        scope(method="POST", path="/v1/query/subgraph"),
        _request(b" " * (1024 * 1024 + 1)),
        AsyncMock(side_effect=sent.append),
    )
    app.assert_not_awaited()
    assert sent[0]["status"] == 413

    async def ingest(asgi_scope, receive, send):
        assert (await receive())["body"] == b'{"cursor":"payload field"}'
        await send({"type": "http.response.start", "status": 201, "headers": []})
        await send({"type": "http.response.body", "body": b"{}"})

    sent.clear()
    await guard(ingest, AsyncMock())(
        scope(method="POST", path="/v1/events"),
        _request(b'{"cursor":"payload field"}'),
        AsyncMock(side_effect=sent.append),
    )
    assert sent[0]["status"] == 201


@pytest.mark.asyncio
async def test_response_does_not_offer_a_continuation_the_route_would_refuse():
    body = json.dumps({"nodes": {}, "pagination": {"cursor": "MTA=", "has_more": True}}).encode()

    async def app(asgi_scope, receive, send):
        headers = [
            (b"content-type", b"application/json"),
            (b"content-length", str(len(body)).encode()),
        ]
        await send({"type": "http.response.start", "status": 200, "headers": headers})
        await send({"type": "http.response.body", "body": body})

    sent = []
    await guard(app, AsyncMock())(scope(), _request(b""), AsyncMock(side_effect=sent.append))
    released = json.loads(sent[1]["body"])
    assert released["pagination"] == {"cursor": None, "has_more": True}
    assert dict(sent[0]["headers"])[b"content-length"] == str(len(sent[1]["body"])).encode()


def test_guard_class_is_the_one_mounted_on_tenant_children():
    child = _create_bound_child(bind("a"))
    assert any(m.cls is TenantResponseGuard for m in child.user_middleware)
