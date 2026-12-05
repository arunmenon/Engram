"""Retrieval policy at the generic API boundary, with in-process provider spies."""

from types import SimpleNamespace
from unittest.mock import AsyncMock

import httpx
import pytest
from fastapi import FastAPI

from context_graph.api.routes.query import router
from context_graph.domain.query_expansion import build_hyde_prompt
from context_graph.retrieval.engine import RetrievalEngine
from context_graph.settings import DecaySettings, RetrievalProviderPolicy
from context_graph.tenancy import Principal


@pytest.mark.parametrize(
    ("operations", "chars", "calls", "expected"),
    [
        ((), 100, 2, (False, False)),
        (("hyde",), 100, 2, (True, False)),
        (("intent",), 100, 2, (False, True)),
        (("hyde", "intent"), 100, 2, (True, True)),
        (("hyde", "intent"), 100, 1, (True, False)),
        (("hyde", "intent"), 4, 2, (False, False)),
        (("hyde", "intent"), 100, 0, (False, False)),
    ],
)
async def test_only_authorized_query_text_reaches_providers(operations, chars, calls, expected):
    policy = RetrievalProviderPolicy(operations=operations, max_query_chars=chars, max_calls=calls)
    graph = AsyncMock()
    graph.seed_events.return_value = []
    llm, classifier = AsyncMock(), AsyncMock()
    llm.generate_text.return_value = "expanded"
    classifier.classify.return_value = {"general": 1.0}
    app = FastAPI()
    app.include_router(router)
    app.state.tenant_binding = SimpleNamespace(tenant_id="tenant-a")
    app.state.retrieval = RetrievalEngine(
        graph,
        decay=DecaySettings(),
        llm_client=llm,
        intent_classifier=classifier,
        provider_policy=policy,
        provider_tenant="tenant-a",
    )

    @app.middleware("http")
    async def principal(request, call_next):
        request.scope["engram.principal"] = Principal(
            "fixture", request.headers["tenant"], frozenset({"api"}), None
        )
        return await call_next(request)

    question = "find the invoice"
    body = dict(
        query=question, use_hyde=True, agent_id="private-agent", session_id="private-session"
    )
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as api:
        refused = await api.post("/query/subgraph", headers={"tenant": "tenant-b"}, json=body)
        assert refused.status_code == 403
        assert llm.generate_text.call_count == classifier.classify.call_count == 0
        response = await api.post("/query/subgraph", headers={"tenant": "tenant-a"}, json=body)
    assert response.status_code == 200, response.text
    assert (llm.generate_text.call_count, classifier.classify.call_count) == expected
    if expected[0]:
        llm.generate_text.assert_awaited_once_with(build_hyde_prompt(question))
    if expected[1]:
        classifier.classify.assert_awaited_once_with(question)


@pytest.mark.parametrize("cancel_request", [True, False])
async def test_cancellation_or_deadline_stops_provider_and_prevents_next_call(cancel_request):
    import asyncio

    from context_graph.domain.models import SubgraphQuery

    started, stopped = asyncio.Event(), asyncio.Event()

    async def wait_for_cancellation(prompt):
        started.set()
        try:
            await asyncio.Future()
        finally:
            stopped.set()

    graph = AsyncMock()
    graph.seed_events.return_value = []
    llm, classifier = AsyncMock(), AsyncMock()
    llm.generate_text.side_effect = wait_for_cancellation
    engine = RetrievalEngine(
        graph,
        decay=DecaySettings(),
        llm_client=llm,
        intent_classifier=classifier,
        provider_tenant="tenant-a",
        provider_policy=RetrievalProviderPolicy(
            operations=("hyde", "intent"),
            timeout_ms=100 if cancel_request else 10,
        ),
    )
    task = asyncio.create_task(
        engine.get_subgraph(
            SubgraphQuery(
                query="find the invoice",
                session_id="session",
                agent_id="agent",
                use_hyde=True,
            )
        )
    )
    await asyncio.wait_for(started.wait(), timeout=1)
    if cancel_request:
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
    else:
        result = await task
        assert result.meta.provider_decisions == {"hyde": "timeout", "intent": "budget_exhausted"}
    assert stopped.is_set()
    assert llm.generate_text.await_count == 1
    classifier.classify.assert_not_called()


def test_local_only_preserves_existing_tenant_binding(monkeypatch):
    import json
    from dataclasses import replace

    from tests.unit.test_tenant_catalog import bind

    current = bind()
    settings = json.loads(current._settings_json)
    settings["query"].pop("provider_policy")
    monkeypatch.setenv("CG_QUERY_PROVIDER_POLICY", '{"operations":["intent"]}')
    legacy = replace(current, _settings_json=json.dumps(settings))
    assert legacy.bundle_digest == current.bundle_digest
    assert legacy.settings().query.provider_policy.operations == ()
    settings["query"]["provider_policy"] = {"operations": ["intent"]}
    enabled = replace(current, _settings_json=json.dumps(settings))
    assert enabled.bundle_digest != current.bundle_digest


async def test_real_retrieval_adapters_disable_sdk_retries(monkeypatch):
    import sys

    from context_graph.adapters.llm.client import LLMExtractionClient
    from context_graph.adapters.llm.intent_classifier import LLMIntentClassifier

    completion = AsyncMock(
        return_value=SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content='{"why": 1}'))]
        )
    )
    monkeypatch.setitem(sys.modules, "litellm", SimpleNamespace(acompletion=completion))
    await LLMExtractionClient(max_retries=0).generate_text("bounded text")
    await LLMIntentClassifier(report_failure=True).classify("why?")
    assert len(completion.await_args_list) == 2
    for call in completion.await_args_list:
        assert call.kwargs["num_retries"] == 0


async def test_local_cache_os_error_disables_embedding_but_tenant_denial_propagates():
    from context_graph.tenancy import TenantAuthorizationError

    encoder = AsyncMock()
    engine = RetrievalEngine(AsyncMock(), decay=DecaySettings(), embedding_service=encoder)
    encoder.embed_text.side_effect = PermissionError("cache lock is unreadable")
    assert await engine._embed_query("invoice") is None
    encoder.embed_text.side_effect = TenantAuthorizationError("expired authority")
    with pytest.raises(TenantAuthorizationError):
        await engine._embed_query("invoice")
