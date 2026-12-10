"""Every route mounted on a tenant child, against the real tenant fence (#122).

Each child is built by ``_create_bound_child`` and started through its own lifespan,
so its stores, ``tenant_read_check``, ``TenantFence`` and middleware are the product
ones. Only the Spanner database handle is a fake: an empty database whose control
row the tests change, and which records every application read and committed write.

What these tests do not prove: Spanner client behaviour itself (the fake answers
application reads with no rows), and routes over a populated graph. Handlers run
against an empty database, so their effects are those of an empty tenant.
"""

from __future__ import annotations

import json
import re
import uuid
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock, patch

import httpx
import pytest
from starlette.routing import Mount, Route

from context_graph.api.tenant_responses import TenantResponseGuard
from context_graph.api.tenants import _create_bound_child
from context_graph.tenancy import Principal
from tests.unit.test_tenant_catalog import bind, configuration
from tests.unit.test_tenant_responses import guard, scope

FIXTURE_PACKS = Path(__file__).resolve().parents[1] / "fixtures" / "packs" / "crm"


def _pack_binding(tenant: str, packs: list[str], builtin_packs: list[str], pack_dirs=()):
    settings = configuration("tenant-" + tenant)
    settings.ontology.packs = packs
    settings.ontology.builtin_packs = builtin_packs
    settings.ontology.pack_dirs = [str(directory) for directory in pack_dirs]
    return bind(tenant, settings)


# Three tenants with different ontologies: core only, PDLC with the default
# built-in packs, and the CRM fixture pack with the user pack.
BINDINGS = {
    "core": lambda: bind("a"),
    "pdlc": lambda: _pack_binding("a", ["pdlc"], ["memory", "user"]),
    "crm": lambda: _pack_binding("a", ["crm"], ["user"], [FIXTURE_PACKS]),
}

_CONTROL_COLUMNS = [
    ("control_id", "STRING(16)", "NO"),
    ("tenant_id", "STRING(128)", "NO"),
    ("database_resource", "STRING(MAX)", "NO"),
    ("binding_id", "STRING(128)", "NO"),
    ("epoch", "INT64", "NO"),
    ("bundle_digest", "STRING(80)", "NO"),
    ("serving_state", "STRING(16)", "NO"),
]


class _Snapshot:
    """Strong read: the control row as stored, no application rows."""

    def __init__(self, database: FakeDatabase) -> None:
        self.database = database

    def __enter__(self) -> _Snapshot:
        return self

    def __exit__(self, *exc_info: object) -> bool:
        return False

    def read(self, table, columns, keyset, index="", **options):
        if table == "TenantControl":
            row = None if self.database.row is None else list(self.database.row)
            self.database.control_reads += 1
            return [] if row is None else [row]
        self.database.application_reads.append(("read", table))
        return []

    def execute_sql(self, sql, params=None, param_types=None, **options):
        if "INFORMATION_SCHEMA.COLUMNS" in sql:
            return list(_CONTROL_COLUMNS)
        if "INFORMATION_SCHEMA.INDEX_COLUMNS" in sql:
            return [("control_id", "ASC")]
        self.database.application_reads.append(("query", " ".join(sql.split()[:4])))
        return []


class _Transaction(_Snapshot):
    """Read-write transaction: writes count only once the callback commits."""

    def __init__(self, database: FakeDatabase) -> None:
        super().__init__(database)
        self.pending: list[tuple[str, Any]] = []
        self.committed: datetime | None = None

    def _write(self, operation: str, table: str) -> None:
        self.pending.append((operation, table))

    def insert(self, table, *rest, **options):
        self._write("insert", table)

    def update(self, table, *rest, **options):
        self._write("update", table)

    def insert_or_update(self, table, *rest, **options):
        self._write("insert_or_update", table)

    def replace(self, table, *rest, **options):
        self._write("replace", table)

    def delete(self, table, *rest, **options):
        self._write("delete", table)

    def execute_update(self, sql, *rest, **options):
        self._write("dml", " ".join(sql.split()[:3]))
        return 0

    def batch_update(self, statements, *rest, **options):
        self._write("batch_dml", str(len(statements)))
        return None, [0] * len(statements)


@dataclass
class FakeDatabase:
    """Spanner database handle the tenant stores open; records what reaches it."""

    name: str
    row: list[Any] | None
    control_reads: int = 0
    application_reads: list[tuple[str, str]] = field(default_factory=list)
    mutations: list[tuple[str, Any]] = field(default_factory=list)

    def snapshot(self, **options):
        return _Snapshot(self)

    def run_in_transaction(self, callback, *args, **options):
        transaction = _Transaction(self)
        result = callback(transaction, *args)
        transaction.committed = datetime.now(UTC)
        self.mutations.extend(transaction.pending)
        return result

    def execute_partitioned_dml(self, sql, *args, **options):
        self.mutations.append(("partitioned_dml", sql))
        return 0

    def reset(self) -> None:
        self.control_reads = 0
        self.application_reads.clear()
        self.mutations.clear()


def _active_row(binding) -> list[Any]:
    return [
        binding.tenant_id,
        binding.database_resource,
        binding.binding_id,
        binding.epoch,
        binding.bundle_digest,
        "active",
    ]


@dataclass
class Tenant:
    binding: Any
    child: Any
    database: FakeDatabase
    real_check: Any
    guard_checks: int = 0
    before_check: Any = None
    after_check: Any = None

    def activate(self) -> None:
        self.database.row = _active_row(self.binding)

    def reset(self) -> None:
        self.database.reset()
        self.guard_checks = 0
        self.before_check = None
        self.after_check = None

    async def request(self, method: str, path: str, *, body=None, principal="a"):
        async def authenticated(asgi_scope, receive, send):
            asgi_scope = dict(asgi_scope)
            if principal is not None:
                asgi_scope["engram.principal"] = Principal(
                    "credential", principal, frozenset({"api", "admin"}), source_id="source-a"
                )
            await self.child(asgi_scope, receive, send)

        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=authenticated, raise_app_exceptions=False),
            base_url="http://test",
        ) as client:
            return await client.request(method, path, json=body)


@asynccontextmanager
async def started(binding):
    """A bound child started through its lifespan over a fake Spanner database."""
    database = FakeDatabase(binding.database_resource, _active_row(binding))
    child = _create_bound_child(binding)
    with (
        patch("context_graph.adapters.spanner.schema.open_database", return_value=database),
        patch("context_graph.adapters.spanner.lifecycle.close_database"),
    ):
        async with child.router.lifespan_context(child):
            stores = child.state.stores
            tenant = Tenant(binding, child, database, stores.tenant_read_check)

            async def counted_check() -> None:
                # The guard is the only caller of tenant_read_check while serving.
                tenant.guard_checks += 1
                if tenant.before_check is not None:
                    tenant.before_check(tenant.guard_checks)
                await tenant.real_check()
                if tenant.after_check is not None:
                    tenant.after_check(tenant.guard_checks)

            stores.tenant_read_check = counted_check
            tenant.reset()
            yield tenant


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
                found.add((method, re.sub(r"\{[^}]+\}", "x", route.path)))
        elif isinstance(route, Mount):
            found.add(("GET", route.path.rstrip("/")))
            found.add(("GET", route.path.rstrip("/") + "/"))
    return sorted(found)


MOUNTED = _mounted()

_EVENT = {
    "event_id": str(uuid.UUID(int=1)),
    "event_type": "agent.invoke",
    "occurred_at": "2026-12-01T00:00:00Z",
    "session_id": "session-1",
    "agent_id": "agent-1",
    "trace_id": "trace-1",
    "payload_ref": "payload-1",
}

# Valid bodies, so each handler runs instead of stopping at request validation.
BODIES: dict[str, Any] = {
    "/v1/query/subgraph": {"query": "why", "session_id": "session-1", "agent_id": "agent-1"},
    "/v1/query/artifacts": {"query": "why"},
    "/v1/feedback": {"query_id": "q-1", "session_id": "session-1", "helpful_node_ids": ["n"]},
    "/v1/admin/prune": {"tier": "warm", "dry_run": False},
    "/v1/admin/replay": {"confirm": True},
    "/v1/admin/reconsolidate": {"session_id": "session-1"},
    # A model outside the allow-list: the handler runs and refuses without any LLM call.
    "/v1/simulate/turn": {
        "persona": {
            "name": "p",
            "role": "customer",
            "system_prompt": "s",
            "model_id": "model-not-allowed",
        },
        "stream": False,
    },
    "/v1/events": _EVENT,
    "/v1/events/batch": {"events": [_EVENT]},
    "/v1/webhooks/x": {"action": "opened"},
}

# Refused by the guard before any ownership check, each with its own detail.
UNAVAILABLE = {
    "/v1/events/import": "Tenant streaming import unavailable",
    "/v1/feedback": "Tenant feedback unavailable",
    "/v1/admin/replay": "Tenant graph replay unavailable",
    "/v1/webhooks/x": "Tenant endpoint unavailable",
}

_USER_READS = {
    f"/v1/users/x/{name}" for name in ("interests", "patterns", "preferences", "profile", "skills")
}


def _body(method: str, path: str):
    return BODIES.get(path, {}) if method != "GET" else None


def test_inventory_covers_the_documented_tenant_surface():
    assert len(MOUNTED) == len(set(MOUNTED))
    assert not [path for _, path in MOUNTED if "{" in path], "unsubstituted path parameters"
    paths = {path for _, path in MOUNTED}
    for expected in (
        "/v1/events",
        "/v1/events/batch",
        "/v1/events/import",
        "/v1/feedback",
        "/v1/admin/replay",
        "/v1/query/subgraph",
        "/v1/query/artifacts",
        "/v1/context/x",
        "/v1/nodes/x/lineage",
        "/v1/health",
        "/metrics",
        "/metrics/",
        *_USER_READS,
    ):
        assert expected in paths, expected


# Control rows under which the tenant must not serve. Each is a real TenantControl
# state that TenantFence refuses for reads.
INACTIVE = {
    "frozen": lambda row: row.__setitem__(5, "frozen"),
    "draining": lambda row: row.__setitem__(5, "draining"),
    "revoked-epoch": lambda row: row.__setitem__(3, row[3] + 1),
    "wrong-owner-tenant": lambda row: row.__setitem__(0, "tenant-b"),
    "wrong-owner-binding": lambda row: row.__setitem__(2, "binding-b"),
    "wrong-owner-database": lambda row: row.__setitem__(1, row[1] + "-other"),
    "wrong-owner-bundle": lambda row: row.__setitem__(4, "sha256:" + "b" * 64),
}


@pytest.mark.asyncio
@pytest.mark.parametrize("pack", sorted(BINDINGS))
@pytest.mark.parametrize("state", [*sorted(INACTIVE), "control-row-removed"])
async def test_inactive_tenant_refuses_every_mounted_route(pack, state):
    failures = []
    async with started(BINDINGS[pack]()) as tenant:
        for method, path in MOUNTED:
            tenant.activate()
            if state == "control-row-removed":
                tenant.database.row = None
            else:
                INACTIVE[state](tenant.database.row)
            tenant.reset()
            response = await tenant.request(method, path, body=_body(method, path))
            if path in UNAVAILABLE:
                # Unavailable by design and said so, before any ownership check.
                expected = {"detail": UNAVAILABLE[path]}
                expected_control_reads = 0
            else:
                expected = {"detail": "Tenant runtime unavailable"}
                expected_control_reads = 1  # the guard's pre-check; no handler ran
            observed = (
                response.status_code,
                response.json() if response.status_code == 503 else response.text[:200],
                tenant.database.control_reads,
                tenant.database.application_reads,
                tenant.database.mutations,
            )
            if observed != (503, expected, expected_control_reads, [], []):
                failures.append((method, path, observed))
    assert failures == []


@pytest.mark.asyncio
@pytest.mark.parametrize("pack", sorted(BINDINGS))
async def test_active_tenant_runs_every_route_between_two_real_checks(pack):
    failures = []
    async with started(BINDINGS[pack]()) as tenant:
        user_pack = "user" in tenant.binding.settings().ontology.builtin_packs
        for method, path in MOUNTED:
            tenant.activate()
            tenant.reset()
            response = await tenant.request(method, path, body=_body(method, path))
            if path in UNAVAILABLE:
                ok = (
                    response.status_code == 503
                    and response.json() == {"detail": UNAVAILABLE[path]}
                    and tenant.guard_checks == 0
                    and tenant.database.mutations == []
                )
            else:
                # The handler ran (no 500, no refusal) and the response was released
                # only after a second fresh active check.
                ok = response.status_code not in (500, 503) and tenant.guard_checks == 2
            if path in _USER_READS:
                # Without the user pack the capability is absent; with it the route
                # answers for the empty tenant (no such profile is a plain 404).
                disabled = response.json() == {"detail": "User capability is not enabled"}
                ok = ok and disabled is not user_pack
            if not ok:
                failures.append((method, path, response.status_code, response.text[:200]))
        assert tenant.database.row == _active_row(tenant.binding)
    assert failures == []


@pytest.mark.asyncio
@pytest.mark.parametrize("pack", sorted(BINDINGS))
async def test_active_routes_reach_the_database_and_ingest_commits(pack):
    async with started(BINDINGS[pack]()) as tenant:
        response = await tenant.request("POST", "/v1/events", body=_EVENT)
        assert response.status_code == 201, response.text
        assert ("insert_or_update", "Events") in tenant.database.mutations
        tenant.reset()
        response = await tenant.request("GET", "/v1/admin/stats")
        assert response.status_code == 200
        assert tenant.database.application_reads  # the handler read through the fence
        ontology = (await tenant.request("GET", "/v1/ontology")).json()
        selection = tenant.binding.settings().ontology
        loaded = {pack_entry["name"] for pack_entry in ontology["packs"]}
        assert {"core", *selection.builtin_packs, *selection.packs} <= loaded


@pytest.mark.asyncio
@pytest.mark.parametrize("pack", sorted(BINDINGS))
async def test_freeze_after_admission_check_reaches_no_storage_on_any_route(pack):
    """Active at the guard's pre-check, frozen before the handler touches storage."""
    failures = []
    async with started(BINDINGS[pack]()) as tenant:
        for method, path in MOUNTED:
            if path in UNAVAILABLE:
                continue
            tenant.activate()
            tenant.reset()

            def freeze_after_pre_check(call_number, tenant=tenant):
                if call_number == 1:
                    tenant.database.row[5] = "frozen"

            tenant.after_check = freeze_after_pre_check
            response = await tenant.request(method, path, body=_body(method, path))
            observed = (
                response.status_code,
                response.text,
                tenant.database.application_reads,
                tenant.database.mutations,
            )
            if observed != (503, '{"detail":"Tenant runtime unavailable"}', [], []):
                failures.append((method, path, observed))
    assert failures == []


@pytest.mark.asyncio
@pytest.mark.parametrize("pack", sorted(BINDINGS))
@pytest.mark.parametrize("state", ["frozen", "revoked-epoch", "wrong-owner-tenant"])
async def test_transition_before_release_withholds_every_route_response(pack, state):
    """The handler ran while active; the tenant changed before the response left."""
    failures = []
    async with started(BINDINGS[pack]()) as tenant:
        for method, path in MOUNTED:
            if path in UNAVAILABLE:
                continue
            tenant.activate()
            tenant.reset()

            def change_before_release(call_number, tenant=tenant):
                if call_number == 2:
                    INACTIVE[state](tenant.database.row)

            tenant.before_check = change_before_release
            response = await tenant.request(method, path, body=_body(method, path))
            if (response.status_code, response.text, tenant.guard_checks) != (
                503,
                '{"detail":"Tenant runtime unavailable"}',
                2,
            ):
                failures.append((method, path, response.status_code, response.text[:200]))
    assert failures == []


@pytest.mark.asyncio
@pytest.mark.parametrize(("principal", "status"), [(None, 401), ("b", 403)])
async def test_missing_or_foreign_principal_reaches_no_route(principal, status):
    failures = []
    async with started(BINDINGS["core"]()) as tenant:
        for method, path in MOUNTED:
            tenant.reset()
            response = await tenant.request(
                method, path, body=_body(method, path), principal=principal
            )
            observed = (response.status_code, tenant.database.control_reads, tenant.guard_checks)
            if observed != (status, 0, 0):
                failures.append((method, path, observed))
    assert failures == []


# -- Cursor carriers through the full middleware stack ---------------------------------


async def _raw(tenant, method, path, chunks, *, disconnect_after=None):
    """Drive the child with a request body split into ``chunks``; return sent messages."""
    sent: list[dict[str, Any]] = []
    queue = [
        {"type": "http.request", "body": chunk, "more_body": index < len(chunks) - 1}
        for index, chunk in enumerate(chunks)
    ]
    if disconnect_after is not None:
        queue = [*queue[:disconnect_after], {"type": "http.disconnect"}]

    async def receive():
        return queue.pop(0) if queue else {"type": "http.disconnect"}

    async def send(message):
        sent.append(message)

    asgi_scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": method,
        "scheme": "http",
        "path": path,
        "raw_path": path.encode(),
        "root_path": "",
        "query_string": b"",
        "headers": [(b"host", b"test"), (b"content-type", b"application/json")],
        "client": ("127.0.0.1", 1),
        "server": ("test", 80),
        "engram.principal": Principal(
            "credential", "a", frozenset({"api", "admin"}), source_id="source-a"
        ),
    }
    await tenant.child(asgi_scope, receive, send)
    return sent


def _status_and_body(sent):
    start = next(message for message in sent if message["type"] == "http.response.start")
    body = b"".join(m.get("body", b"") for m in sent if m["type"] == "http.response.body")
    return start["status"], json.loads(body)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "chunks",
    [
        [b'{"query":"why","session_id":"s","agent_id":"a","cursor":"MTA="}'],
        [b'{"query":"why","session_id":"s","agent_id":"a","cur', b'sor":"MTA="}'],
        [b'{"query":"why","session_id":"s",', b'"agent_id":"a",', b'"cursor":', b"10}"],
    ],
)
async def test_body_cursor_is_refused_through_the_bound_child(chunks):
    async with started(BINDINGS["core"]()) as tenant:
        sent = await _raw(tenant, "POST", "/v1/query/subgraph", chunks)
        assert _status_and_body(sent) == (400, {"detail": "Tenant cursor unavailable"})
        assert tenant.guard_checks == 0
        assert tenant.database.control_reads == 0
        assert tenant.database.application_reads == []


@pytest.mark.asyncio
async def test_null_body_cursor_split_across_chunks_runs_the_query():
    chunks = [b'{"query":"why","session_id":"s",', b'"agent_id":"a","cursor":null}']
    async with started(BINDINGS["core"]()) as tenant:
        sent = await _raw(tenant, "POST", "/v1/query/subgraph", chunks)
        status, payload = _status_and_body(sent)
        assert status == 200, payload
        assert payload["pagination"]["cursor"] is None
        assert tenant.guard_checks == 2


@pytest.mark.asyncio
async def test_oversized_body_in_several_chunks_is_refused_before_the_handler():
    chunks = [b'{"query":"' + b"q" * (512 * 1024), b"q" * (512 * 1024), b'"}']
    async with started(BINDINGS["core"]()) as tenant:
        sent = await _raw(tenant, "POST", "/v1/query/subgraph", chunks)
        assert _status_and_body(sent) == (413, {"detail": "Tenant request body too large"})
        assert tenant.guard_checks == 0
        assert tenant.database.application_reads == []


@pytest.mark.asyncio
async def test_disconnect_mid_body_sends_nothing_and_runs_nothing():
    chunks = [b'{"query":"why",', b'"session_id":"s","agent_id":"a"}']
    async with started(BINDINGS["core"]()) as tenant:
        sent = await _raw(tenant, "POST", "/v1/query/subgraph", chunks, disconnect_after=1)
        assert sent == []
        assert tenant.guard_checks == 0
        assert tenant.database.control_reads == 0


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("method", "path", "operation"),
    [
        ("GET", "/v1/context/session-1", "get_context"),
        ("GET", "/v1/nodes/node-1/lineage", "get_lineage"),
        ("POST", "/v1/query/subgraph", "get_subgraph"),
    ],
)
async def test_route_response_never_offers_a_continuation(method, path, operation):
    """A page with more results keeps ``has_more`` but not the token the route refuses."""
    async with started(BINDINGS["core"]()) as tenant:
        engine = tenant.child.state.retrieval
        answered = getattr(engine, operation)

        async def with_more_results(*args, **kwargs):
            # The real engine answers over the empty tenant; mark the page as having more.
            response = await answered(*args, **kwargs)
            response.pagination.cursor = "MTA="
            response.pagination.has_more = True
            return response

        setattr(engine, operation, with_more_results)
        response = await tenant.request(method, path, body=BODIES.get(path))
        assert response.status_code == 200, response.text
        assert response.json()["pagination"] == {"cursor": None, "has_more": True}
        assert "MTA=" not in response.text
        assert response.headers["content-length"] == str(len(response.content))
        assert tenant.guard_checks == 2


# -- Guard units: body scan, path exemptions and response rewriting ----------------------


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

    for path in ("/v1/events", "/v1/events/batch", "/v1/events/"):
        sent.clear()
        await guard(ingest, AsyncMock())(
            scope(method="POST", path=path),
            _request(b'{"cursor":"payload field"}'),
            AsyncMock(side_effect=sent.append),
        )
        assert sent[0]["status"] == 201, path


@pytest.mark.asyncio
async def test_only_exact_ingest_paths_skip_the_body_cursor_scan():
    app, sent = AsyncMock(), []
    await guard(app, AsyncMock())(
        scope(method="POST", path="/v1/events/search"),
        _request(b'{"cursor":"MTA="}'),
        AsyncMock(side_effect=sent.append),
    )
    app.assert_not_awaited()
    assert sent[0]["status"] == 400


@pytest.mark.asyncio
@pytest.mark.parametrize(("path", "detail"), sorted(UNAVAILABLE.items()))
async def test_unavailable_paths_are_refused_by_name_before_any_check(path, detail):
    app, checked, sent = AsyncMock(), AsyncMock(), []
    await guard(app, checked)(
        scope(method="POST", path=path),
        _request(b"{}"),
        AsyncMock(side_effect=sent.append),
    )
    app.assert_not_awaited()
    checked.assert_not_awaited()
    assert sent[0]["status"] == 503
    assert json.loads(sent[1]["body"]) == {"detail": detail}


def _responding(body: bytes, headers):
    async def app(asgi_scope, receive, send):
        await send({"type": "http.response.start", "status": 200, "headers": headers})
        await send({"type": "http.response.body", "body": body})

    return app


_PAGE = json.dumps({"nodes": {}, "pagination": {"cursor": "MTA=", "has_more": True}}).encode()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "headers",
    [
        [(b"content-type", b"application/json"), (b"content-length", b"%d" % len(_PAGE))],
        [(b"content-type", b"Application/JSON; charset=utf-8")],
        [(b"Content-Type", b" application/json"), (b"transfer-encoding", b"chunked")],
    ],
)
async def test_response_does_not_offer_a_continuation_the_route_would_refuse(headers):
    sent = []
    await guard(_responding(_PAGE, headers), AsyncMock())(
        scope(), _request(b""), AsyncMock(side_effect=sent.append)
    )
    released = json.loads(sent[1]["body"])
    assert released["pagination"] == {"cursor": None, "has_more": True}
    names = [name.lower() for name, _ in sent[0]["headers"]]
    assert b"transfer-encoding" not in names
    assert names.count(b"content-length") == 1
    assert dict(sent[0]["headers"])[b"content-length"] == str(len(sent[1]["body"])).encode()


@pytest.mark.asyncio
async def test_response_too_deep_to_inspect_is_withheld():
    depth = 1_000_000  # deep enough for RecursionError on Python 3.12 to 3.14
    body = b'{"pagination":{"cursor":"MTA="},"deep":' + b"[" * depth + b"]" * depth + b"}"
    sent = []
    await guard(
        _responding(body, [(b"content-type", b"application/json")]),
        AsyncMock(),
        max_body_bytes=len(body) + 1,
    )(scope(), _request(b""), AsyncMock(side_effect=sent.append))
    assert sent[0]["status"] == 503
    assert json.loads(sent[1]["body"]) == {"detail": "Tenant runtime unavailable"}
    assert all(b"MTA=" not in message.get("body", b"") for message in sent)


def test_guard_class_is_the_one_mounted_on_tenant_children():
    child = _create_bound_child(bind("a"))
    assert any(m.cls is TenantResponseGuard for m in child.user_middleware)
