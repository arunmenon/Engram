"""Run lifetime tests with controlled SDK boundaries; no live Spanner claims."""

import asyncio
import json
import threading
from pathlib import Path
from types import SimpleNamespace

import pytest

from context_graph.adapters.spanner.tenant_control import TenantFence
from context_graph.settings import Settings
from context_graph.workbench.engine import composed
from context_graph.workbench.execution import (
    RunEnvironment,
    SandboxCleanupError,
    SpannerExecution,
    sandbox_source_id,
)
from context_graph.workbench.models import Content
from context_graph.workbench.spanner_pool import Lease, SandboxPool


class Slot:
    resource = "projects/test-project/instances/test-instance/databases/dedicated-sandbox"
    pool_id = "test-pool"

    def __init__(self):
        self.claimed = threading.Event()
        self.allow_claim = threading.Event()
        self.allow_claim.set()
        self.cleaned = False
        self.cleanup_failed = False

    def claim(self, *, run_id, bundle_digest, lease_seconds):
        self.claimed.set()
        assert self.allow_claim.wait(3), "test did not release claim"
        return Lease(
            self.pool_id, TenantFence("wb-" + self.pool_id, self.resource, run_id, 2, bundle_digest)
        )

    def cleanup(self, lease):
        if self.cleanup_failed:
            raise RuntimeError("injected cleanup failure")
        self.cleaned = True


@pytest.fixture
def bundle():
    fixture = json.loads(
        (Path(__file__).parents[1] / "fixtures/workbench/incident.json").read_text()
    )
    with composed(Content.model_validate(fixture["content"]), fixture["proposal"]["pack"]) as (
        _,
        bundle,
        _,
    ):
        yield bundle


def runner(slot):
    return SpannerExecution(SandboxPool((slot,)), Settings())


@pytest.mark.asyncio
async def test_bound_startup_and_cleanup_survive_lost_progress_observer(bundle, monkeypatch):
    slot = Slot()
    closed = []

    async def close():
        closed.append(True)

    async def open_stores(settings, *, prepare_ingest, bundle, tenant_binding):
        assert prepare_ingest and settings.spanner.database == "dedicated-sandbox"
        assert tenant_binding.epoch == 2
        assert tenant_binding.settings().ontology.trusted_source_ids == [
            sandbox_source_id("pagerduty")
        ]
        assert settings.storage.graph == settings.storage.event_log == "spanner"
        assert not settings.spanner.create_if_missing and not settings.archive.enabled
        return SimpleNamespace(close=close)

    monkeypatch.setattr("context_graph.workbench.execution.open_stores", open_stores)

    def broken_observer(_):
        raise RuntimeError("observer disconnected")

    async with runner(slot).open(bundle, ["pagerduty"], broken_observer) as runtime:
        assert runtime.backend == runtime.provenance_source == "spanner"
        assert not slot.cleaned
    assert closed and slot.cleaned
    assert runtime.evidence["cleanup"] == "verified"
    assert runtime.evidence["progress_reporting"] == "unavailable"


def test_legacy_sample_aliases_use_distinct_bound_sources_without_rewriting_events(
    bundle, monkeypatch
):
    from context_graph.domain.models import Event

    aliases = ["webhook:github", "webhook:jira"]
    slot = Slot()
    _, _, binding = runner(slot)._claim(bundle, aliases, "sample-run")
    trusted = binding.settings().ontology.trusted_source_ids
    assert len(trusted) == 2 and all(":" not in source for source in trusted)
    contexts = []

    class Ledger:
        def admission_writer(self, context):
            contexts.append(context)
            return self

    monkeypatch.setattr("context_graph.adapters.spanner.log.SpannerEventLog", Ledger)
    ledger = Ledger()
    runtime = RunEnvironment(binding.settings(), SimpleNamespace(event_log=ledger), binding)
    # A caller spelling the encoded trusted ID must not inherit its trust.
    for alias in [*aliases, trusted[0], "untrusted"]:
        event = Event.model_validate(
            {
                "event_id": "00000000-0000-4000-8000-000000000001",
                "occurred_at": "2026-11-03T00:00:00Z",
                "payload_ref": "synthetic",
                "event_type": "agent.observation",
                "agent_id": alias,
                "session_id": "synthetic",
                "trace_id": "synthetic",
                "payload": {},
            },
            strict=False,
        )
        before = event.model_dump()
        runtime.writer(event)
        assert event.model_dump() == before
    sources = [context.source_id for context in contexts]
    assert set(sources[:2]) == set(trusted)
    assert not set(sources[2:]) & set(trusted)
    assert len(set(sources)) == 4


@pytest.mark.asyncio
async def test_cancel_during_claim_waits_for_committed_claim_then_cleans(bundle):
    slot = Slot()
    slot.allow_claim.clear()

    async def run():
        async with runner(slot).open(bundle, []) as _runtime:
            pytest.fail("cancelled run must not execute")

    task = asyncio.create_task(run())
    assert await asyncio.to_thread(slot.claimed.wait, 2)
    task.cancel()
    await asyncio.sleep(0)
    assert not task.done()
    slot.allow_claim.set()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert slot.cleaned


@pytest.mark.asyncio
async def test_failed_open_still_cleans_claim_and_failed_cleanup_cannot_pass(bundle, monkeypatch):
    slot = Slot()

    async def refuse(*args, **kwargs):
        raise RuntimeError("open refused")

    monkeypatch.setattr("context_graph.workbench.execution.open_stores", refuse)
    with pytest.raises(RuntimeError, match="open refused"):
        async with runner(slot).open(bundle, []):
            pytest.fail("must not execute")
    assert slot.cleaned
    slot.cleaned = False
    slot.cleanup_failed = True
    phases = []
    with pytest.raises(SandboxCleanupError, match="could not be verified"):
        async with runner(slot).open(bundle, [], lambda event: phases.append(event["phase"])):
            pytest.fail("must not execute")
    assert not slot.cleaned and phases[-1] == "cleanup_failed"


@pytest.mark.asyncio
async def test_recovery_cleans_only_expired_claims_and_continues_after_unavailable_slot():
    cleaned = []

    class RecoverSlot:
        pool_id = "pool"

        def __init__(self, resource, result):
            self.resource = resource
            self.result = result

        def recover_expired(self):
            if isinstance(self.result, Exception):
                raise self.result
            return self.result

        def cleanup(self, lease):
            cleaned.append((self.resource, lease))

    pool = SandboxPool(
        tuple(
            RecoverSlot(resource, result)
            for resource, result in (
                ("unreachable", RuntimeError("offline")),
                ("still-running", None),
                ("expired", "expired-lease"),
            )
        )
    )
    await SpannerExecution(pool, Settings()).recover()
    assert cleaned == [("expired", "expired-lease")]


@pytest.mark.asyncio
async def test_sandbox_reports_worker_exit_without_waiting_for_overall_timeout(monkeypatch):
    from context_graph.workbench.sandbox import run_sandbox

    async def exit_worker(_self):
        return

    monkeypatch.setattr("context_graph.workbench.sandbox.ProjectionConsumer.run", exit_worker)
    fixture = json.loads(
        (Path(__file__).parents[1] / "fixtures/workbench/incident.json").read_text()
    )
    async with asyncio.timeout(2):
        with pytest.raises(RuntimeError, match="worker stopped"):
            await run_sandbox(
                Content.model_validate(fixture["content"]), fixture["proposal"]["pack"]
            )


@pytest.mark.asyncio
async def test_cancel_during_open_waits_for_handle_then_closes_and_cleans(bundle, monkeypatch):
    slot = Slot()
    opening, release = asyncio.Event(), asyncio.Event()
    closed = []

    async def close():
        closed.append(True)

    async def open_stores(*args, **kwargs):
        opening.set()
        await release.wait()
        return SimpleNamespace(close=close)

    monkeypatch.setattr("context_graph.workbench.execution.open_stores", open_stores)

    async def run():
        async with runner(slot).open(bundle, []):
            pytest.fail("cancelled opening must not execute the scenario")

    task = asyncio.create_task(run())
    await asyncio.wait_for(opening.wait(), 2)
    task.cancel()
    await asyncio.sleep(0)
    assert not task.done() and not slot.cleaned
    release.set()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert closed == [True] and slot.cleaned


@pytest.mark.asyncio
async def test_repeated_cancel_cannot_release_before_cleanup_finishes(bundle, monkeypatch):
    slot = Slot()
    cleaning, release = threading.Event(), threading.Event()
    phases = []

    def cleanup(_lease):
        cleaning.set()
        assert release.wait(3), "test failed to release cleanup"
        slot.cleaned = True

    slot.cleanup = cleanup

    async def close():
        return

    async def open_stores(*args, **kwargs):
        return SimpleNamespace(close=close)

    monkeypatch.setattr("context_graph.workbench.execution.open_stores", open_stores)

    async def run():
        async with runner(slot).open(bundle, [], lambda item: phases.append(item["phase"])):
            pass

    task = asyncio.create_task(run())
    assert await asyncio.to_thread(cleaning.wait, 2)
    for _ in range(2):
        task.cancel()
        await asyncio.sleep(0)
        assert not task.done() and not slot.cleaned
        assert phases[-1] == "cleaning"
    release.set()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert slot.cleaned and phases[-1] == "released"


@pytest.mark.asyncio
async def test_shutdown_attempts_every_owned_handle_even_when_one_close_fails(monkeypatch):
    closed = []
    slots = tuple(
        SimpleNamespace(resource=name, pool_id="pool", database=name) for name in ("a", "b")
    )

    def close(database):
        closed.append(database)
        if database == "a":
            raise RuntimeError("injected close failure")

    monkeypatch.setattr("context_graph.adapters.spanner.lifecycle.close_database", close)
    execution = SpannerExecution(SandboxPool(slots), Settings(), owns_handles=True)
    with pytest.raises(ExceptionGroup, match="handle cleanup"):
        await execution.close()
    assert closed == ["a", "b"]


def test_claim_skips_unreachable_sibling_without_memory_fallback(bundle):
    from google.api_core.exceptions import ServiceUnavailable

    class OfflineSlot(Slot):
        resource = "projects/test-project/instances/test-instance/databases/offline-sandbox"

        def claim(self, **kwargs):
            raise ServiceUnavailable("injected transport failure")

    healthy = Slot()
    execution = SpannerExecution(SandboxPool((OfflineSlot(), healthy)), Settings())
    slot, lease, binding = execution._claim(bundle, ["pagerduty"], "run-healthy")
    assert slot is healthy
    assert binding.binding_id == lease.fence.binding_id == "run-healthy"
    assert binding.settings().storage.graph == "spanner"


@pytest.mark.parametrize("pack", ["pdlc", "procurement_ops"])
async def test_prompt_slot_keeps_logical_identity_and_physical_ownership(pack, monkeypatch):
    from dataclasses import replace

    from context_graph.workbench.engine import engine_revision
    from context_graph.workbench.execution import open_environment
    from tests.unit.test_prompt_comparison import edited
    from tests.unit.test_workbench_prompts import target

    slot = Slot()
    source = edited(replace(target("a", pack), engine_revision=engine_revision()))

    async def close():
        pass

    async def opened(settings, *, prepare_ingest, bundle, tenant_binding):
        assert settings.spanner.database == "dedicated-sandbox"
        assert settings.llm.model_id == "sample"
        assert settings.intent.use_llm
        assert tenant_binding.tenant_id == "wb-test-pool"
        assert tenant_binding.prompt_revision.tenant_id == "wb-test-pool"
        assert tenant_binding.prompt_revision.steps == source.prompt_revision.steps
        assert tenant_binding.prompt_manifest_digest == settings.llm.prompt_manifest_digest
        return SimpleNamespace(close=close)

    monkeypatch.setattr("context_graph.workbench.execution.open_stores", opened)
    async with open_environment(source.bundle, [], runner(slot), prompt_target=source) as runtime:
        evidence = runtime.evidence
        assert evidence["source_manifest"] == source.prompt_manifest_digest
        assert evidence["slot_manifest"] == runtime.binding.prompt_manifest_digest
        assert evidence["slot_manifest"] != evidence["source_manifest"]
        assert runtime.binding.binding_id.endswith(evidence["source_fingerprint"])
        assert source.database_resource != runtime.binding.database_resource
    assert slot.cleaned and evidence["cleanup"] == "verified"


async def test_invalid_prompt_slot_never_claimed():
    from context_graph.workbench.execution import open_environment
    from tests.unit.test_workbench_prompts import target

    slot = Slot()
    source = target("a", "pdlc")
    from dataclasses import replace

    from context_graph.workbench.engine import engine_revision

    for bundle, current in (
        (source.bundle, source),
        (target("b", "procurement_ops").bundle, replace(source, engine_revision=engine_revision())),
    ):
        with pytest.raises(ValueError, match="target"):
            async with open_environment(bundle, [], runner(slot), prompt_target=current):
                pytest.fail("opened")
    assert not slot.claimed.is_set()


def test_prompt_backend_switch_excludes_memory_and_refuses_fallback(tmp_path):
    from dataclasses import replace

    from fastapi.testclient import TestClient

    from context_graph.workbench.api import create_app
    from context_graph.workbench.engine import engine_revision
    from context_graph.workbench.prompt_comparison import fixture_suite
    from context_graph.workbench.spanner_pool import SlotUnavailableError
    from tests.unit.test_workbench_prompts import target

    class BusySlot(Slot):
        def claim(self, **kwargs):
            self.claimed.set()
            raise SlotUnavailableError("busy")

    slot = BusySlot()
    source = replace(target("a", "procurement_ops"), engine_revision=engine_revision())
    suite = fixture_suite("procurement_ops")
    options = dict(
        database=tmp_path / "db",
        operators={"alpha": "alice"},
        prompt_grants={"alice": [source]},
        prompt_suites={"a": suite},
    )
    headers = {"Authorization": "Bearer alpha"}
    path = "/admin/prompts/a"
    with TestClient(create_app(**options), headers=headers) as api:
        base = api.get(path).json()["base"]
        api.post(path + "/draft", json=dict(base=base, revision=0, steps=[])).raise_for_status()
        body = dict(base=base, revision=1, dataset=suite.digest)
        assert api.post(path + "/compare", json=body).json()["comparison"]["status"] == "complete"
    with TestClient(create_app(**options, execution=runner(slot)), headers=headers) as api:
        view = api.get(path).json()
        assert view["dataset"]["backend"] == "spanner"
        assert view["comparison"]["status"] == "stale"
        assert api.post(path + "/compare", json=body).status_code == 409
        assert not slot.claimed.is_set()
        assert api.post(path + "/compare", json=dict(body, backend="spanner")).status_code == 409
        assert slot.claimed.is_set()
        assert api.get(path).json()["comparison"]["status"] == "interrupted"


async def test_prompt_slot_rejects_live_alias():
    from dataclasses import replace

    from context_graph.workbench.engine import engine_revision
    from context_graph.workbench.execution import open_environment
    from tests.unit.test_workbench_prompts import target

    slot = Slot()
    source = replace(target("a", "pdlc"), engine_revision=engine_revision())
    slot.resource = source.database_resource
    with pytest.raises(ValueError, match="target"):
        async with open_environment(source.bundle, [], runner(slot), prompt_target=source):
            pytest.fail("opened")
    assert not slot.claimed.is_set()


@pytest.mark.parametrize("pack", ["pdlc", "procurement_ops"])
@pytest.mark.parametrize("sdk", [False, True])
async def test_three_prompt_leases_with_controlled_stores(pack, monkeypatch, sdk, tmp_path):
    """Real orchestration and consumers, simulated storage and provider."""
    from dataclasses import replace

    import httpx

    from context_graph.adapters.registry import open_stores as original
    from context_graph.domain.event_acceptance import stamp_acceptance
    from context_graph.domain.source_trust import AcceptedRecord, VerifiedSourceProvenance
    from context_graph.workbench.engine import engine_revision
    from context_graph.workbench.execution import open_environment
    from context_graph.workbench.prompt_approval import eligible
    from context_graph.workbench.prompt_comparison import compare, fixture_suite
    from context_graph.workbench.prompt_openai import MODEL, OpenAISandbox
    from tests.unit.test_prompt_comparison import edited
    from tests.unit.test_workbench_prompts import target

    slot = Slot()
    source = replace(
        target("a", pack, MODEL) if sdk else target("a", pack), engine_revision=engine_revision()
    )
    leases = []

    class Ledger:
        requires_source_provenance = True

        def __init__(self, inner):
            self.inner = inner
            self.accepted = {}

        def __getattr__(self, key):
            return getattr(self.inner, key)

        def admission_writer(self, context):
            async def append(event, payload):
                self.accepted[str(event.event_id)] = stamp_acceptance(context, event, payload)
                return await self.inner.append(event, payload)

            return SimpleNamespace(append=append)

        async def get_accepted_records(self, ids):
            docs = await self.inner.get_documents(ids)
            return [
                AcceptedRecord(doc, VerifiedSourceProvenance(key, self.accepted[key]))
                for key, doc in zip(ids, docs, strict=True)
            ]

    async def check():
        pass

    async def stores(settings, *, prepare_ingest, bundle, tenant_binding=None):
        if tenant_binding is None:
            return await original(settings, prepare_ingest=prepare_ingest, bundle=bundle)
        leases.append(tenant_binding)
        context = open_environment(bundle, [])
        runtime = await context.__aenter__()

        async def close():
            await context.__aexit__(None, None, None)

        return replace(
            runtime.stores,
            event_log=Ledger(runtime.stores.event_log),
            tenant_read_check=check,
            _closers=[close],
        )

    monkeypatch.setattr("context_graph.adapters.spanner.log.SpannerEventLog", Ledger)
    monkeypatch.setattr("context_graph.workbench.execution.open_stores", stores)
    suite = fixture_suite(pack)
    candidate = edited(source)
    if sdk:
        answers = ([suite.extraction_answer] if pack == "pdlc" else []) + [suite.intent_answer]
        replies = iter(enumerate(answers * 3))

        def respond(request):
            index, answer = next(replies)
            return httpx.Response(
                200,
                json=dict(
                    id=f"synthetic-{index}",
                    model=MODEL,
                    choices=[dict(finish_reason="stop", message=dict(content=answer))],
                    usage=dict(prompt_tokens=10, completion_tokens=4),
                ),
            )

        from fastapi.testclient import TestClient

        from context_graph.workbench.api import create_app
        from context_graph.workbench.prompts import _candidate

        candidate = _candidate(source, list(candidate.prompt_revision.steps))
        app = create_app(
            database=tmp_path / "sdk.sqlite",
            operators={"alpha": "alice"},
            prompt_grants={"alice": [source]},
            prompt_suites={"a": suite},
            execution=runner(slot),
            prompt_providers={
                ("alice", "a"): lambda: OpenAISandbox(
                    "test-only", transport=httpx.MockTransport(respond)
                )
            },
        )
        path = "/admin/prompts/a"
        with TestClient(app, headers={"Authorization": "Bearer alpha"}) as api:
            base = api.get(path).json()["base"]
            api.post(
                path + "/draft",
                json=dict(
                    base=base,
                    revision=0,
                    steps=candidate.prompt_revision.model_dump(mode="json")["steps"],
                ),
            ).raise_for_status()
            api.post(
                path + "/compare",
                json=dict(
                    base=base,
                    revision=1,
                    dataset=suite.digest,
                    backend="spanner",
                    openai_calls=len(answers) * 3,
                ),
            ).raise_for_status()
            evidence = api.get(path).json()["comparison"]
            assert (
                api.post(
                    path + "/approve",
                    json=dict(base=base, revision=1, run_id=evidence["id"], seal=evidence["seal"]),
                ).status_code
                == 403
            )
        result = evidence["report"]
        assert evidence["attempts"] == len(answers) * 3
        assert result["mode"] == "simulated-openai"
        assert not eligible(evidence, source, candidate, suite)
        synthetic = dict(evidence, report=dict(result, mode="openai", approval_eligible=True))
        assert eligible(synthetic, source, candidate, suite)
        assert not eligible(dict(synthetic, backend="memory"), source, candidate, suite)
        from copy import deepcopy

        failed = deepcopy(synthetic)
        failed["report"]["arms"][2]["sandbox"]["cleanup"] = "failed"
        assert not eligible(failed, source, candidate, suite)
    else:
        result = await compare(source, candidate, suite, runner(slot))
    assert len({binding.binding_id for binding in leases}) == 3
    for binding, arm in zip(leases, result["arms"], strict=True):
        assert arm["checks_passed"] and arm["backend"] == "spanner"
        assert arm["sandbox"]["slot_manifest"] == binding.prompt_manifest_digest
        assert arm["sandbox"]["slot_bundle"] == binding.bundle_digest
        assert arm["sandbox"]["cleanup"] == "verified"
        assert arm["run_id"] == binding.binding_id
    assert not result["approval_eligible"]
    slot.cleanup_failed = True
    with pytest.raises(SandboxCleanupError):
        await compare(source, edited(source), fixture_suite(pack), runner(slot))
    assert len(leases) == 4
