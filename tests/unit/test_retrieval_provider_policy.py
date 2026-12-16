"""Retrieval policy at the generic API boundary, with in-process provider spies."""

from types import SimpleNamespace
from unittest.mock import AsyncMock

import httpx
import pytest
from fastapi import FastAPI

from context_graph.api.routes.query import router
from context_graph.retrieval.engine import RetrievalEngine
from context_graph.settings import DecaySettings, RetrievalProviderPolicy
from context_graph.tenancy import Principal


@pytest.mark.parametrize("operations", [(), ("hyde",), ("intent",), ("hyde", "intent")])
async def test_search_stays_local_even_with_legacy_provider_permissions(operations):
    policy = RetrievalProviderPolicy(operations=operations)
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
    llm.generate_text.assert_not_called()
    classifier.classify.assert_not_called()
    graph.seed_events.assert_awaited()
    assert response.json()["meta"]["provider_decisions"]["hyde"] == "disabled"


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


@pytest.mark.parametrize("pack", ["pdlc", "procurement_ops"])
def test_legacy_snapshot_ignores_ambient_prompt_pin(monkeypatch, pack):
    import json
    from dataclasses import replace

    from tests.unit.test_tenant_catalog import bind, configuration

    config = configuration()
    config.ontology.packs = [pack]
    config.ontology.pack_dirs = ["docs/examples/procurement"]
    current = bind(settings=config)
    snapshot = json.loads(current._settings_json)
    snapshot["llm"].pop("prompt_manifest_digest")
    snapshot["query"].pop("provider_policy")
    monkeypatch.setenv("CG_LLM_PROMPT_MANIFEST_DIGEST", "sha256:" + "a" * 64)
    legacy = replace(current, _settings_json=json.dumps(snapshot))
    assert legacy.settings().llm.prompt_manifest_digest is None
    assert legacy.prompt_manifest_digest == current.prompt_manifest_digest
    assert legacy.bundle_digest == current.bundle_digest
