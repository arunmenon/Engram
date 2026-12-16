"""Tenant bindings reach every composition root; reference ports, no cloud."""

import asyncio
import importlib
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from context_graph.adapters.registry import open_stores as reference_open
from context_graph.api.tenants import (
    _create_bound_child,
)
from context_graph.ports.errors import RuntimeFencedError
from context_graph.prompt_audit import capture_prompt_outcomes
from context_graph.settings import Settings
from context_graph.tenancy import TenantConfigurationError
from tests.unit.test_tenant_catalog import bind


def memory_settings():
    settings = Settings()
    for port in ("event_log", "subscription", "graph", "keyword_index", "vector_index"):
        setattr(settings.storage, port, "memory")
    settings.archive.enabled = False
    settings.ontology.packs = []
    settings.ontology.builtin_packs = []
    return settings


def providers(monkeypatch):
    import context_graph.adapters.llm.client as llm

    monkeypatch.setattr(llm, "LLMExtractionClient", MagicMock())
    import context_graph.adapters.embedding.service as embedding

    monkeypatch.setattr(embedding, "SentenceTransformerEmbedder", lambda **kwargs: AsyncMock())


@pytest.mark.asyncio
async def test_private_bound_api_child_passes_exact_binding_to_stores(monkeypatch):
    module = importlib.import_module("context_graph.api.app")
    providers(monkeypatch)
    binding = bind()
    captured = []

    async def recording_open(settings, **kwargs):
        captured.append((settings, kwargs))
        stores = await reference_open(memory_settings(), bundle=kwargs["bundle"])
        stores.tenant_read_check = AsyncMock()
        return stores

    monkeypatch.setattr(module, "open_stores", recording_open)
    child = _create_bound_child(binding)
    monkeypatch.setenv("CG_STORAGE_GRAPH", "invalid-ambient")
    async with module.lifespan(child):
        assert child.state.bundle is binding.bundle
        assert child.state.tenant_binding is binding
        assert child.state.settings.model_dump() == binding.settings().model_dump()
    assert captured[0][1]["tenant_binding"] is binding
    assert captured[0][1]["bundle"] is binding.bundle
    assert captured[0][1]["prepare_ingest"] is True
    assert captured[0][1].get("tenant_read_operation", "read") == "read"


@pytest.mark.asyncio
async def test_bound_api_rejects_mutated_configuration_before_open_or_provider(monkeypatch):
    module = importlib.import_module("context_graph.api.app")
    child = _create_bound_child(bind())
    child.state.configured_settings.spanner.database = "other"
    opener = AsyncMock()
    monkeypatch.setattr(module, "open_stores", opener)
    with pytest.raises(TenantConfigurationError):
        async with module.lifespan(child):
            pytest.fail("Mismatched child served")
    opener.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "kind", ["projection", "extraction", "enrichment", "consolidation", "pack_extraction"]
)
async def test_every_worker_forwards_same_pinned_binding(kind, monkeypatch):
    entry = importlib.import_module("context_graph.worker.__main__")
    providers(monkeypatch)
    monkeypatch.setattr(entry, "_open_embedding_service", lambda *args: None)
    binding = bind()
    captured = []

    async def recording_open(settings, **kwargs):
        captured.append((settings, kwargs))
        stores = await reference_open(memory_settings(), bundle=kwargs["bundle"])
        # Factory forwarding probe only: no fabricated accepted records may be read.
        stores.tenant_processing_check = AsyncMock()
        stores.event_log.get_accepted_records = AsyncMock(
            side_effect=AssertionError("factory probe only")
        )
        return stores

    monkeypatch.setattr(entry, "open_stores", recording_open)
    monkeypatch.setenv("CG_SPANNER_DATABASE", "ambient-database")
    consumer, stores = await entry._build_consumer(kind, binding.settings(), tenant_binding=binding)
    try:
        assert captured[0][1]["tenant_binding"] is binding
        assert captured[0][1]["bundle"] is binding.bundle
        assert captured[0][0].model_dump() == binding.settings().model_dump()
        assert captured[0][1]["tenant_read_operation"] == "processing"
        assert consumer._group_name == getattr(binding.settings().consumer, "group_" + kind)
        if kind in ("extraction", "consolidation"):
            assert consumer._settings.spanner.database == binding.settings().spanner.database
    finally:
        await stores.close()


@pytest.mark.asyncio
async def test_bound_worker_runner_uses_no_ambient_settings_and_closes_on_fence(monkeypatch):
    entry = importlib.import_module("context_graph.worker.__main__")
    binding = bind()
    consumer = SimpleNamespace(
        run=AsyncMock(side_effect=RuntimeFencedError("changed")), stop=lambda: None
    )
    stores = SimpleNamespace(close=AsyncMock())
    captured = []

    async def build(kind, settings, **kwargs):
        captured.append((settings, kwargs))
        return consumer, stores

    monkeypatch.setattr(entry, "_build_consumer", build)
    monkeypatch.setattr(
        entry, "Settings", MagicMock(side_effect=AssertionError("Ambient settings"))
    )
    monkeypatch.setattr(asyncio.get_running_loop(), "add_signal_handler", lambda *args: None)
    with pytest.raises(RuntimeFencedError):
        await entry.run_worker("projection", tenant_binding=binding)
    assert captured[0][1]["tenant_binding"] is binding
    assert captured[0][1]["bundle"] is binding.bundle
    stores.close.assert_awaited_once()


@pytest.mark.parametrize("pack", ["pdlc", "procurement_ops"])
@pytest.mark.parametrize("enabled", [False, True])
async def test_prompt_revision_does_not_enable_optional_retrieval(monkeypatch, pack, enabled):
    import sys

    from context_graph.adapters.llm import client
    from context_graph.domain.models import SubgraphQuery
    from context_graph.domain.prompt_revision import PromptRevision, StepGuidance
    from context_graph.tenancy import TenantBinding
    from tests.unit.test_tenant_catalog import configuration

    module = importlib.import_module("context_graph.api.app")
    providers(monkeypatch)
    model = AsyncMock()
    model.generate_text.return_value = "hypothetical passage"
    monkeypatch.setattr(client, "LLMExtractionClient", lambda **kwargs: model)
    response = MagicMock()
    response.choices = [MagicMock()]
    response.choices[0].message.content = '{"what": 1.0}'
    completion = AsyncMock(return_value=response)
    monkeypatch.setitem(sys.modules, "litellm", SimpleNamespace(acompletion=completion))

    async def open_memory(settings, **kwargs):
        stores = await reference_open(memory_settings(), bundle=kwargs["bundle"])
        stores.tenant_read_check = AsyncMock()
        return stores

    monkeypatch.setattr(module, "open_stores", open_memory)
    settings = configuration()
    settings.ontology.packs = [pack]
    settings.ontology.pack_dirs = ["docs/examples/procurement"]
    settings.ontology.serve_unevaluated = True
    settings.intent.use_llm = settings.hyde.enabled = enabled
    base = bind(settings=settings)
    revision = PromptRevision(
        tenant_id="a",
        revision="r2",
        steps=(
            StepGuidance(step="intent", guidance="intent example"),
            StepGuidance(step="hyde", guidance="passage example"),
        ),
    )
    settings.llm.prompt_manifest_digest = revision.digest(base.prompt_manifest_digest)
    binding = TenantBinding.from_settings(
        "a",
        "binding-a",
        1,
        settings,
        engine_revision=base.engine_revision,
        prompt_revision=revision,
    )
    child = _create_bound_child(binding)
    async with module.lifespan(child):
        with capture_prompt_outcomes() as trace:
            await child.state.retrieval.get_subgraph(
                SubgraphQuery(query="approval", session_id="s", agent_id="a", use_hyde=True)
            )
    assert [(item.step, item.outcome, item.reason) for item in trace] == [
        ("hyde", "skipped", "local_only"),
        ("intent", "skipped", "local_only"),
    ]
    assert all(item.manifest_digest == binding.prompt_manifest_digest for item in trace)
    model.generate_text.assert_not_awaited()
    completion.assert_not_awaited()


@pytest.mark.parametrize("entrypoint", ["api", "worker"])
async def test_unbound_prompt_pin_cannot_bypass_tenant_checks(monkeypatch, entrypoint):
    app = importlib.import_module("context_graph.api.app")
    worker = importlib.import_module("context_graph.worker.__main__")
    settings = memory_settings()
    settings.llm.prompt_manifest_digest = "sha256:" + "a" * 64
    providers(monkeypatch)
    denied = AsyncMock(side_effect=AssertionError("storage opened before pin verification"))
    monkeypatch.setattr(app, "open_stores", denied)
    monkeypatch.setattr(worker, "open_stores", denied)
    with pytest.raises(TenantConfigurationError, match="prompt"):
        if entrypoint == "api":
            async with app.lifespan(app.create_app(settings)):
                pytest.fail("unexpected API startup")
        else:
            await worker._build_consumer("pack_extraction", settings)
    denied.assert_not_awaited()


@pytest.mark.parametrize(
    "composed, scenario",
    [
        (composed, scenario)
        for composed in (False, True)
        for scenario in (None, "empty", "before", "after", "commit", "wrong_event")
    ]
    + [(True, "no_response"), (True, "rejected")],
)
async def test_bound_pack_worker_reconstructs_correct_guidance_after_restart(
    monkeypatch, tmp_path, composed, scenario
):
    import json
    import sys

    from structlog.testing import capture_logs

    from context_graph.domain.event_acceptance import stamp_acceptance
    from context_graph.domain.pack_extraction import ExtractionAnswerError
    from context_graph.domain.projection import event_to_node
    from context_graph.domain.prompt_revision import PromptRevision, StepGuidance
    from context_graph.domain.source_trust import AcceptedRecord, VerifiedSourceProvenance
    from context_graph.ports.pack_graph import NodeRef, NodeWrite
    from context_graph.tenancy import Principal, TenantBinding
    from context_graph.worker.pack_extraction import ModelUnavailableError
    from tests.unit.test_pack_extraction import DECISION, _answer, _event
    from tests.unit.test_tenant_catalog import configuration

    entry = importlib.import_module("context_graph.worker.__main__")

    order = NodeRef("PurchaseOrder", "PurchaseOrder:acme|purchase")
    request = NodeRef("PurchaseRequest", "PurchaseRequest:acme|request")

    def answer(**kwargs):
        prompt = kwargs["messages"][0]["content"]
        result = MagicMock()
        result.choices = [MagicMock()]
        content = (
            json.dumps(_answer(links=[]))
            if "-pdlc" in prompt
            else json.dumps(
                {
                    "nodes": [],
                    "links": [
                        {
                            "type": "FULFILLS_REQUEST",
                            "from": order.key,
                            "to": request.key,
                            "confidence": 0.8,
                        }
                    ],
                }
            )
        )
        if scenario == "empty" and "-pdlc" in prompt:
            content = '{"nodes":[],"links":[]}'
        if completion.await_count == 2:
            if scenario == "no_response":
                content = None
            elif scenario == "rejected":
                content = '{"nodes":[{"type":"NotAllowed"}],"links":[]}'
        result.choices[0].message.content = content
        return result

    completion = AsyncMock(side_effect=answer)
    monkeypatch.setitem(sys.modules, "litellm", SimpleNamespace(acompletion=completion))
    packs = ["pdlc"]
    if composed:
        from pathlib import Path

        packs.append("procurement_ops")
        source = Path("docs/examples/procurement/procurement_ops.pack.yaml")
        (tmp_path / source.name).write_text(
            source.read_text()
            + """
extraction:
  sources: ["core:observation.input"]
  propose:
    FULFILLS_REQUEST:
      description: Order fulfils request
      method: inferred
      max_confidence: 0.7
      link_status: proposed
      scoring_question: Does this order fulfil this request?
"""
        )
    event = _event("observation.input") if composed else _event()
    payload = {"body": "We decided the purchase fulfils the request."}
    eid = str(event.event_id)

    async def open_memory(settings, **kwargs):
        bound = kwargs["tenant_binding"]
        admission = bound.admission_context(
            Principal("test", bound.tenant_id, frozenset({"api"}), source_id="producer")
        )
        receipt = stamp_acceptance(admission, event, payload)
        record = AcceptedRecord(
            {**event.model_dump(mode="json"), "payload": payload},
            VerifiedSourceProvenance(eid, receipt),
        )
        stores = await reference_open(memory_settings(), bundle=kwargs["bundle"])
        await stores.graph.merge_event_node(event_to_node(event))
        if composed:
            await stores.graph.upsert_nodes(
                [
                    NodeWrite(order, {"company_id": "acme", "order_id": "purchase"}),
                    NodeWrite(
                        request,
                        {
                            "company_id": "acme",
                            "request_id": "request",
                            "description": "purchase request",
                        },
                    ),
                ]
            )
        stores.tenant_processing_check = AsyncMock()
        if scenario in ("before", "after", "commit"):
            failure = RuntimeFencedError("revoked")
            stores.tenant_processing_check.side_effect = [None] * {
                "before": 0,
                "after": 1,
                "commit": 2 * len(packs),
            }[scenario] + [failure]
        stores.event_log.get_accepted_records = AsyncMock(return_value=[record])
        return stores

    monkeypatch.setattr(entry, "open_stores", open_memory)
    for tenant in ("a", "b", "a"):
        settings = configuration("tenant-" + tenant)
        settings.ontology.packs = packs
        if composed:
            settings.ontology.pack_dirs = [str(tmp_path)]
        base = bind(tenant, settings)
        rev = PromptRevision(
            tenant_id=tenant,
            revision="r1",
            steps=tuple(
                StepGuidance(step="extraction", pack=pack, guidance=f"tenant-{tenant}-{pack}")
                for pack in reversed(packs)
            ),
        )
        settings.llm.prompt_manifest_digest = rev.digest(base.prompt_manifest_digest)
        bound = TenantBinding.from_settings(
            tenant,
            base.binding_id,
            1,
            settings,
            engine_revision=base.engine_revision,
            prompt_revision=rev,
        )
        worker, stores = await entry._build_consumer(
            "pack_extraction", bound.settings(), tenant_binding=bound
        )
        try:
            if scenario == "wrong_event":
                with pytest.raises(RuntimeFencedError):
                    await worker.process_message(
                        "1-0", {"event_id": "00000000-0000-0000-0000-000000000001"}
                    )
                completion.assert_not_awaited()
                return
            if scenario in ("no_response", "rejected"):
                expected = (
                    ModelUnavailableError if scenario == "no_response" else ExtractionAnswerError
                )
                with pytest.raises(expected), capture_prompt_outcomes() as trace:
                    await worker.process_message("1-0", {"event_id": eid})
                assert completion.await_count == 2
                assert {item.outcome for item in trace} == {"error"}
                assert any(item.reason == "batch_aborted" for item in trace)
                assert ("Decision", DECISION) not in stores.graph.nodes
                assert not stores.graph.edges
                return
            if scenario in ("before", "after", "commit"):
                apply = AsyncMock(wraps=stores.graph.apply_extraction)
                monkeypatch.setattr(stores.graph, "apply_extraction", apply)
                with pytest.raises(RuntimeFencedError), capture_prompt_outcomes() as trace:
                    await worker.process_message("1-0", {"event_id": eid})
                assert (
                    completion.await_count
                    == {"before": 0, "after": 1, "commit": len(packs)}[scenario]
                )
                assert any(item.reason == "authority_denied" for item in trace)
                assert not any(item.outcome == "generated" for item in trace)
                assert ("Decision", DECISION) not in stores.graph.nodes
                apply.assert_not_awaited()
                return
            with capture_logs() as logged, capture_prompt_outcomes() as trace:
                await worker.process_message("1-0", {"event_id": eid})
            if composed:
                assert (
                    (order.label, order.key),
                    "FULFILLS_REQUEST",
                    (request.label, request.key),
                ) in stores.graph.edges
            if scenario == "empty":
                assert ("Decision", DECISION) not in stores.graph.nodes
            else:
                assert ("Decision", DECISION) in stores.graph.nodes
                assert (
                    ("Decision", DECISION),
                    "DERIVED_FROM",
                    ("Event", eid),
                ) in stores.graph.edges
            attempts = [row for row in logged if row["event"] == "prompt_dispatch"]
            assert sorted(item["pack"] for item in attempts) == sorted(packs)
            assert [item.pack for item in trace] == [item["pack"] for item in attempts]
            assert "tenant-" not in repr(attempts)
            for attempt, outcome, call in zip(
                attempts, trace, completion.await_args_list[-len(packs) :], strict=True
            ):
                assert attempt["step"] == "extraction"
                assert (
                    attempt["manifest_digest"]
                    == outcome.manifest_digest
                    == bound.prompt_manifest_digest
                )
                assert outcome.outcome == "generated"
                assert outcome.reason == (
                    "no_proposals" if scenario == "empty" and outcome.pack == "pdlc" else "applied"
                )
                prompt = call.kwargs["messages"][0]["content"]
                if outcome.pack == "procurement_ops":
                    assert order.key in prompt and request.key in prompt
                assert prompt.count("tenant-") == 1
                assert f"tenant-{tenant}-{outcome.pack}" in prompt
        finally:
            await stores.close()
    assert completion.await_count == 3 * len(packs)
    assert completion.await_args_list[: len(packs)] == completion.await_args_list[-len(packs) :]


@pytest.mark.parametrize("revoke", [None, "before", "after", "intent"])
@pytest.mark.parametrize("pack,term", [("pdlc", "change"), ("procurement_ops", "purchase")])
async def test_sandbox_retrieval_traces_are_isolated_and_do_not_claim_fallback(
    monkeypatch, pack, term, revoke
):
    import sys

    from structlog.testing import capture_logs

    from context_graph.adapters.llm.client import LLMExtractionClient
    from context_graph.adapters.llm.intent_classifier import LLMIntentClassifier
    from context_graph.domain.models import SubgraphQuery
    from context_graph.domain.prompt_revision import PromptRevision, StepGuidance
    from context_graph.prompt_audit import PromptAuthority
    from context_graph.tenancy import TenantBinding
    from context_graph.workbench.sandbox_retrieval import SandboxRetrieval
    from tests.unit.test_tenant_catalog import configuration

    module = importlib.import_module("context_graph.api.app")
    import context_graph.adapters.embedding.service as embedding

    monkeypatch.setattr(embedding, "SentenceTransformerEmbedder", lambda **kwargs: AsyncMock())
    completion = AsyncMock()
    responses = []
    for text in (
        {"private-answer": True},
        '["private-answer"]',
        "passage",
        '{"what":1.0}',
        None,
        '{"what":true}',
    ):
        response = MagicMock()
        response.choices = [MagicMock()]
        response.choices[0].message.content = text
        responses.append(response)
    completion.side_effect = responses
    monkeypatch.setitem(sys.modules, "litellm", SimpleNamespace(acompletion=completion))

    async def open_memory(settings, **kwargs):
        stores = await reference_open(memory_settings(), bundle=kwargs["bundle"])
        stores.tenant_read_check = AsyncMock()
        return stores

    monkeypatch.setattr(module, "open_stores", open_memory)
    for tenant in ("a", "b", "a"):
        settings = configuration("tenant-" + tenant)
        settings.ontology.packs = [pack]
        settings.ontology.pack_dirs = ["docs/examples/procurement"]
        settings.ontology.serve_unevaluated = True
        settings.intent.use_llm = settings.hyde.enabled = True
        base = bind(tenant, settings)
        marker = f"private-{term}-{tenant}"
        revision = PromptRevision(
            tenant_id=tenant,
            revision="shared",
            steps=(
                StepGuidance(step="intent", guidance=marker),
                StepGuidance(step="hyde", guidance=marker),
            ),
        )
        settings.llm.prompt_manifest_digest = revision.digest(base.prompt_manifest_digest)
        bound = TenantBinding.from_settings(
            tenant,
            base.binding_id,
            1,
            settings,
            engine_revision=base.engine_revision,
            prompt_revision=revision,
        )
        child = _create_bound_child(bound)
        async with module.lifespan(child):
            sandbox = SandboxRetrieval(
                child.state.stores.graph_reads,
                decay=settings.decay,
                prompt_authority=PromptAuthority(child.state.stores.tenant_read_check),
                intent_classifier=LLMIntentClassifier(
                    prompt_revision=revision, prompt_digest=bound.prompt_manifest_digest
                ),
                llm_client=LLMExtractionClient(model_id=settings.llm.model_id),
                prompt_revision=revision,
                prompt_digest=bound.prompt_manifest_digest,
                hyde_hot_path_timeout=settings.hyde.hot_path_timeout_seconds,
            )
            if revoke:
                failure = RuntimeFencedError("revoked")
                checks = {"before": 0, "after": 1, "intent": 1}
                if revoke == "intent":
                    completion.side_effect = responses[3:4]
                child.state.stores.tenant_read_check.side_effect = [None] * checks[revoke] + [
                    failure
                ]
                with pytest.raises(RuntimeFencedError), capture_prompt_outcomes() as trace:
                    await sandbox.get_subgraph(
                        SubgraphQuery(
                            query="approval",
                            session_id="s",
                            agent_id="a",
                            use_hyde=revoke != "intent",
                        )
                    )
                assert completion.await_count == int(revoke != "before")
                assert [item.reason for item in trace if item.outcome != "skipped"] == [
                    "authority_denied"
                ]
                return
            with capture_logs() as logged:
                await sandbox.get_subgraph(
                    SubgraphQuery(query="approval", session_id="s", agent_id="a", use_hyde=True)
                )
        for prompt in (
            completion.await_args.kwargs["messages"][0]["content"],
            completion.await_args_list[-2].kwargs["messages"][0]["content"],
        ):
            assert marker in prompt
            assert f"private-{term}-" + ("b" if tenant == "a" else "a") not in prompt
        assert "private-" not in repr(logged)
        attempts = [row for row in logged if row["event"] == "prompt_dispatch"]
        assert [row["step"] for row in attempts] == ["hyde", "intent"]
        assert all(row["manifest_digest"] == bound.prompt_manifest_digest for row in attempts)
        outcomes = [row for row in logged if row["event"] == "prompt_outcome"]
        assert [row["step"] for row in outcomes] == ["hyde", "intent"]
        for row in outcomes:
            assert row["manifest_digest"] == bound.prompt_manifest_digest
            assert row["outcome"] == ("generated" if tenant == "b" else "fallback")


@pytest.mark.parametrize("pack", ["pdlc", "procurement_ops"])
async def test_bound_startup_manifest_evidence(monkeypatch, pack):
    from context_graph import prompt_audit
    from context_graph.domain.prompt_revision import PromptRevision, StepGuidance
    from tests.unit.test_tenant_catalog import configuration

    api = importlib.import_module("context_graph.api.app")
    worker = importlib.import_module("context_graph.worker.__main__")
    providers(monkeypatch)
    settings = configuration()
    settings.ontology.packs = [pack]
    settings.ontology.pack_dirs = ["docs/examples/procurement"]
    settings.ontology.serve_unevaluated = True
    binding = bind(settings=settings).with_prompt_revision(
        PromptRevision(
            tenant_id="a",
            revision="private-r1",
            steps=(StepGuidance(step="intent", guidance="Private guidance"),),
        )
    )
    audit = MagicMock()
    monkeypatch.setattr(prompt_audit, "log", audit)
    child = _create_bound_child(binding)
    wrong = binding.settings()
    wrong.llm.prompt_manifest_digest = "sha256:" + "0" * 64
    child.state.configured_settings = wrong
    with pytest.raises(TenantConfigurationError):
        async with api.lifespan(child):
            pytest.fail("invalid API pin")
    with pytest.raises(TenantConfigurationError):
        await worker.run_worker("pack_extraction", settings=wrong, tenant_binding=binding)
    audit.info.assert_not_called()

    async def open_memory(settings, **kwargs):
        stores = await reference_open(memory_settings(), bundle=kwargs["bundle"])
        stores.tenant_read_check = AsyncMock()
        stores.tenant_processing_check = AsyncMock()
        stores.event_log.get_accepted_records = AsyncMock(
            side_effect=AssertionError("startup only")
        )
        return stores

    from context_graph.worker.pack_extraction import PackExtractionConsumer

    monkeypatch.setattr(api, "open_stores", open_memory)
    monkeypatch.setattr(worker, "open_stores", open_memory)
    monkeypatch.setattr(asyncio.get_running_loop(), "add_signal_handler", lambda *args: None)
    monkeypatch.setattr(PackExtractionConsumer, "run", AsyncMock())
    child.state.configured_settings = binding.settings()
    async with api.lifespan(child):
        await worker.run_worker("pack_extraction", tenant_binding=binding)
    from unittest.mock import call

    fields = dict(
        manifest_digest=binding.prompt_manifest_digest,
        bundle_digest=binding.bundle_digest,
        epoch=binding.epoch,
    )
    assert audit.info.call_args_list == [
        call("prompt_manifest_loaded", role="api", consumer=None, **fields),
        call("prompt_manifest_loaded", role="worker", consumer="pack_extraction", **fields),
    ]
