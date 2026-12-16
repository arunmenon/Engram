"""Repeatable, server-defined prompt comparisons in disposable graph stores."""

from __future__ import annotations

import asyncio
import hashlib
import json
from dataclasses import asdict, dataclass
from itertools import zip_longest
from typing import TYPE_CHECKING, Any
from uuid import uuid4

import rfc8785

from context_graph.adapters.llm.client import LLMExtractionClient
from context_graph.adapters.llm.intent_classifier import LLMIntentClassifier
from context_graph.domain.models import SubgraphQuery
from context_graph.domain.pack_admission import compile_admission_policy
from context_graph.domain.pack_extraction import ExtractionAnswerError, extraction_profiles
from context_graph.domain.pack_intents import RegistryIntents
from context_graph.domain.pack_projection import PackProjector
from context_graph.domain.source_trust import SourceTrustPolicy
from context_graph.prompt_audit import (
    PromptAuthority,
    PromptDispatch,
    capture_prompt_dispatches,
    capture_prompt_outcomes,
    record_text_dispatch,
)
from context_graph.workbench.engine import event_from_sample
from context_graph.workbench.execution import open_environment
from context_graph.workbench.prompt_openai import MODEL, OpenAISandbox
from context_graph.workbench.sandbox_retrieval import SandboxRetrieval
from context_graph.workbench.storage_views import observed_dead_letters, observed_graph
from context_graph.worker.pack_extraction import ModelUnavailableError, PackExtractionConsumer
from context_graph.worker.projection import ProjectionConsumer

if TYPE_CHECKING:
    from collections.abc import Callable

    from context_graph.domain.pack_extraction import ExtractionProfile
    from context_graph.tenancy import TenantBinding
    from context_graph.workbench.execution import RunEnvironment, SpannerExecution


def fingerprint(value: Any) -> str:
    return "sha256:" + hashlib.sha256(rfc8785.dumps(value)).hexdigest()


@dataclass(frozen=True)
class Question:
    text: str
    expected: tuple[str, ...]


@dataclass(frozen=True)
class PromptSuite:
    version: str
    samples_json: str
    questions: tuple[Question, ...]
    expected: tuple[str, ...]
    extraction_answer: str
    intent_answer: str = '{"what":1.0}'
    hyde_answer: str = "A passage about the supplied sample."

    @property
    def digest(self) -> str:
        return fingerprint(asdict(self))


def fixture_suite(pack: str) -> PromptSuite:
    """Synthetic controls. The same scripted answers apply to every arm."""
    entities: tuple[str, ...]
    if pack == "pdlc":
        statement = "Retry failed refunds with idempotency keys"
        sample = dict(
            event_type="pdlc.design.section_changed",
            event_id="section-01",
            payload=dict(
                doc_id="refunds", section_path="retry", version="1", kind="hld", body=statement
            ),
        )
        answer = {
            "nodes": [
                {
                    "ref": "n1",
                    "type": "Decision",
                    "statement": statement,
                    "rationale": "Avoid duplicate refunds",
                    "confidence": 0.8,
                    "evidence": statement,
                }
            ],
            "links": [],
        }
        decision = "Decision:" + hashlib.sha256(statement.encode()).hexdigest()
        entities = (decision, "DesignElement:refunds|retry|1")
        question = "How will failed refunds be retried?"
    elif pack == "procurement_ops":
        sample = dict(
            event_type="procurement.supplier.recorded",
            event_id="supplier-01",
            payload=dict(company_id="us", supplier_id="VEN-1", name="Atlas Office Supplies"),
        )
        answer = {"nodes": [], "links": []}
        entities = ("Supplier:us|VEN-1",)
        question = "Which supplier was recorded?"
    else:
        raise ValueError("No reviewed fixture")
    eid = str(event_from_sample(sample, 0).event_id)
    expected = (*entities, *(f"{node} DERIVED_FROM {eid}" for node in entities))
    return PromptSuite(
        pack + "-v1",
        json.dumps([sample]),
        (Question(question, (eid,)),),
        expected,
        json.dumps(answer),
    )


def synthetic_suite(suite: PromptSuite) -> bool:
    """Only built-in controls may send questions to the sandbox model."""
    return any(suite == fixture_suite(pack) for pack in ("pdlc", "procurement_ops"))


def comparison_warning(suite: PromptSuite | None, steps: list[dict[str, Any]]) -> str | None:
    """The reviewed refund control expects a decision without stating approval."""
    if suite and suite.version == "pdlc-v1":
        for step in steps:
            if step.get("step") != "extraction" or step.get("pack") != "pdlc":
                continue
            guidance = " ".join((step.get("guidance") or "").casefold().split())
            if "save a decision only when it was approved" in guidance:
                return (
                    "The refund example expects a decision without saying it was approved. "
                    "It cannot test this rule. Approval is blocked until compatible "
                    "examples are available."
                )
    return None


def candidate_warning(suite: PromptSuite, candidate: TenantBinding) -> str | None:
    revision = candidate.prompt_revision
    return comparison_warning(suite, [s.model_dump() for s in revision.steps]) if revision else None


def explicit_scope_probe() -> PromptSuite:
    """Standalone Delivery diagnostic. Keep the reviewed Workbench fixture unchanged."""
    original = fixture_suite("pdlc")
    sample = json.loads(original.samples_json)[0]
    statement = "Retry failed refunds with idempotency keys."
    sample["event_id"] = "section-explicit-01"
    sample["payload"]["body"] = (
        f"Decision: {statement} This decision applies to the retry section of "
        "the refunds design (version 1) to avoid duplicate refunds."
    )
    eid = str(event_from_sample(sample, 0).event_id)
    decision = "Decision:" + hashlib.sha256(statement.encode()).hexdigest()
    section = "DesignElement:refunds|retry|1"
    answer = json.loads(original.extraction_answer)
    answer["nodes"][0].update(statement=statement, evidence=statement)
    answer["links"] = [{"type": "APPLIES_TO", "from": "n1", "to": section, "confidence": 0.9}]
    return PromptSuite(
        "pdlc-explicit-scope-v1",
        json.dumps([sample]),
        (Question(original.questions[0].text, (eid,)),),
        (
            decision,
            section,
            f"{decision} DERIVED_FROM {eid}",
            f"{section} DERIVED_FROM {eid}",
            f"{decision} APPLIES_TO {section}",
        ),
        json.dumps(answer),
    )


class _ScriptedText:
    def __init__(self, answer: str):
        self.answer = answer

    async def generate_text(self, prompt: str) -> str:
        record_text_dispatch(prompt, scripted=True)
        return self.answer


class _ScriptedIntent(LLMIntentClassifier):
    def __init__(self, answer: str, **kwargs: Any):
        super().__init__(**kwargs)
        self.answer = answer

    async def _complete(self, prompt: str) -> str:
        PromptDispatch("intent", self._prompt_digest).emit(prompt, scripted=True)
        return self.answer


def profiles_for(binding: TenantBinding) -> list[ExtractionProfile]:
    ontology = binding.settings().ontology
    return extraction_profiles(
        binding.bundle.registry,
        max_nodes=ontology.extraction_max_nodes,
        max_links=ontology.extraction_max_links,
        max_text_chars=ontology.extraction_max_text_chars,
        max_value_chars=ontology.extraction_max_value_chars,
    )


async def _exercise(
    binding: TenantBinding,
    suite: PromptSuite,
    sandbox: RunEnvironment,
    progress: Callable[[int, str], None],
    provider: OpenAISandbox | None,
    *,
    candidate_arm: bool,
) -> dict[str, Any]:
    stores = sandbox.stores
    settings = binding.settings()
    registry = binding.bundle.registry
    await stores.graph.ensure_pack_schema(registry, settings.embedding.dimensions)
    initial = await observed_graph(stores.graph)
    if initial["nodes"] or initial["edges"]:
        raise ValueError("Comparison requires an empty graph")
    policy = compile_admission_policy(binding.bundle)
    projector = PackProjector(
        registry,
        frozenset(),
        source_policy=SourceTrustPolicy.from_binding(sandbox.binding) if sandbox.binding else None,
    )
    subscription = stores.subscription("workbench", "scenario")
    await subscription.ensure_group()
    projection = ProjectionConsumer(
        subscription, stores.event_log, stores.graph, sandbox.settings, projector
    )

    async def check() -> None:
        if provider and provider.check_authority:
            provider.check_authority()
        if sandbox.binding:
            if not stores.tenant_read_check:
                raise RuntimeError("Missing sandbox authority")
            await stores.tenant_read_check()

    authority = PromptAuthority(check)
    common: dict[str, Any] = dict(
        prompt_digest=binding.prompt_manifest_digest, prompt_revision=binding.prompt_revision
    )
    extraction = PackExtractionConsumer(
        subscription,
        stores.event_log,
        stores.graph,
        profiles_for(binding),
        projector,
        LLMExtractionClient(
            model_id=settings.llm.model_id,
            temperature=settings.llm.temperature,
            max_tokens=settings.llm.max_tokens,
            timeout=settings.llm.timeout_seconds,
            max_retries=0,
            sandbox_completion=provider.complete,
        )
        if provider
        else _ScriptedText(suite.extraction_answer),
        settings,
        prompt_authority=authority,
        **common,
    )
    extraction_failed = False
    for index, sample in enumerate(json.loads(suite.samples_json)):
        if not policy.decide(sample["event_type"], sample["payload"]).allowed:
            raise ValueError("Sample admission rejected")
        event = event_from_sample(sample, index)
        progress(index, "admitting")
        await sandbox.writer(event).append(event, sample["payload"])
        (delivery,) = await subscription.read_new(1, 100)
        if delivery.fields["event_id"] != str(event.event_id):
            raise ValueError("Unexpected sandbox delivery")
        await projection.process_message(delivery.position, delivery.fields)
        if await subscription.delivery_counts(1) or await observed_dead_letters(subscription):
            raise ValueError("Projection incomplete")
        progress(index, "projected")
        try:
            await extraction.process_message(delivery.position, delivery.fields)
        except (ExtractionAnswerError, ModelUnavailableError) as exc:
            # Preserve completed controls. A provider outage before a candidate
            # still interrupts the run rather than spending the remaining budget.
            if isinstance(exc, ModelUnavailableError) and not candidate_arm:
                raise
            await check()
            extraction_failed = True
            break
        progress(index, "processed")
    snapshot = await observed_graph(stores.graph)
    entities = sorted(
        n["id"]
        for n in snapshot["nodes"]
        if n["type"] in registry.node_types and n["type"] != "Event"
    )
    links = sorted(f"{e['source']} {e['type']} {e['target']}" for e in snapshot["edges"])
    facts = set(entities + links)
    classifier: LLMIntentClassifier | None = None
    if settings.intent.use_llm:
        options: dict[str, Any] = dict(
            model_id=settings.llm.model_id,
            timeout_seconds=settings.intent.timeout_seconds,
            fallback_on_error=settings.intent.fallback_on_error,
            **common,
        )
        classifier = (
            LLMIntentClassifier(sandbox_completion=provider.complete, **options)
            if provider
            else _ScriptedIntent(suite.intent_answer, **options)
        )
    hyde = None
    if settings.hyde.enabled:
        hyde = (
            LLMExtractionClient(
                model_id=settings.llm.model_id,
                temperature=settings.hyde.temperature,
                max_tokens=settings.hyde.max_tokens,
                sandbox_completion=provider.complete,
            )
            if provider
            else _ScriptedText(suite.hyde_answer)
        )
    retrieval = SandboxRetrieval(
        stores.graph_reads,
        decay=settings.decay,
        keyword_index=stores.keyword_index,
        vector_index=stores.vector_index,
        intent_classifier=classifier,
        llm_client=hyde,
        prompt_authority=authority,
        hyde_hot_path_timeout=settings.hyde.hot_path_timeout_seconds,
        ppr_settings=settings.ppr,
        query_timeout_s=settings.query.default_timeout_ms / 1000,
        neighbor_limit=settings.query.default_neighbor_limit,
        provenance_source=sandbox.provenance_source,
        intents=RegistryIntents.for_events(registry),
        bundle=binding.bundle,
        pack_graph=stores.pack_reads if stores.pack_reads is not None else stores.graph,
        **common,
    )
    questions = []
    for question in () if extraction_failed else suite.questions:
        result = await retrieval.get_subgraph(
            SubgraphQuery(
                query=question.text,
                agent_id="workbench.sample",
                session_id="workbench-scenario",
                use_hyde=True,
            )
        )
        ranked = sorted(
            result.nodes, key=lambda key: result.nodes[key].scores.decay_score, reverse=True
        )
        questions.append(
            dict(
                text=question.text,
                ranked=ranked,
                truncated=result.meta.truncated,
                missing=sorted(set(question.expected) - set(ranked)),
                unexpected=sorted(set(ranked) - set(question.expected)),
            )
        )
    return dict(
        entities=entities,
        links=links,
        questions=questions,
        missing=sorted(set(suite.expected) - facts),
        unexpected=sorted(facts - set(suite.expected)),
    )


def _expected(binding: TenantBinding, suite: PromptSuite) -> list[tuple[str, str | None, str]]:
    settings = binding.settings()
    profiles = profiles_for(binding)
    expected: list[tuple[str, str | None, str]] = []
    for sample in json.loads(suite.samples_json):
        applicable = [p for p in profiles if p.handles(sample["event_type"])]
        if not applicable:
            expected.append(("extraction", None, "skipped"))
        for profile in applicable:
            expected.append(("extraction", profile.pack_name, "generated"))
    for _ in suite.questions:
        expected.append(("hyde", None, "generated" if settings.hyde.enabled else "skipped"))
        expected.append(("intent", None, "generated" if settings.intent.use_llm else "skipped"))
    return expected


def exercised_changes(
    binding: TenantBinding, candidate: TenantBinding, dispatches: list[dict[str, Any]]
) -> bool:
    def scopes(target: TenantBinding) -> dict[tuple[str, str | None], Any]:
        revision = target.prompt_revision
        return {(s.step, s.pack): s for s in revision.steps} if revision else {}

    before, after = scopes(binding), scopes(candidate)
    changed = {key for key in before.keys() | after.keys() if before.get(key) != after.get(key)}
    # The comparison harness has no indexed embedding channel. A HyDE
    # completion alone provides no evidence of its effect on retrieval.
    return bool(changed) and changed <= {
        (d["step"], d["pack"]) for d in dispatches if d["step"] != "hyde"
    }


def call_budget(binding: TenantBinding, suite: PromptSuite) -> int:
    return 3 * sum(outcome == "generated" for _, _, outcome in _expected(binding, suite))


async def compare(
    binding: TenantBinding,
    candidate: TenantBinding,
    suite: PromptSuite,
    execution: SpannerExecution | None = None,
    progress: Callable[[str, int, str], None] | None = None,
    *,
    provider: OpenAISandbox | None = None,
) -> dict[str, Any]:
    if binding.with_prompt_revision(
        candidate.prompt_revision
    ).bundle_digest != candidate.bundle_digest or (
        binding.tenant_id,
        binding.binding_id,
        binding.database_resource,
        binding.epoch,
    ) != (candidate.tenant_id, candidate.binding_id, candidate.database_resource, candidate.epoch):
        raise ValueError("Incompatible comparison bindings")
    if not suite.questions or not json.loads(suite.samples_json) or not suite.expected:
        raise ValueError("Incomplete comparison dataset")
    if provider and not synthetic_suite(suite):
        raise ValueError("Only reviewed synthetic controls may use the sandbox provider")
    if provider and binding.settings().llm.model_id != MODEL:
        raise ValueError("Unexpected sandbox model")
    expected = _expected(binding, suite)
    required_calls = [(step, pack) for step, pack, outcome in expected if outcome == "generated"]
    arms = []
    for label, target in (("baseline", binding), ("repeat", binding), ("candidate", candidate)):
        prior_attempts = provider.attempts if provider else 0
        offset = len(provider.receipts) if provider else 0
        async with open_environment(target.bundle, [], execution, prompt_target=target) as runtime:
            with capture_prompt_dispatches() as dispatches, capture_prompt_outcomes() as outcomes:
                async with asyncio.timeout(180 if execution or provider else 20):

                    def record(index: int, phase: str, arm: str = label) -> None:
                        if progress:
                            progress(arm, index, phase)

                    facts = await _exercise(
                        target, suite, runtime, record, provider, candidate_arm=label == "candidate"
                    )
        if execution is not None and (
            runtime.binding is None
            or runtime.evidence.get("cleanup") != "verified"
            or runtime.evidence.get("source_manifest") != target.prompt_manifest_digest
            or runtime.evidence.get("slot_manifest") != runtime.binding.prompt_manifest_digest
        ):
            raise RuntimeError("Unverified sandbox comparison")
        issues = []
        receipts = provider.receipts[offset:] if provider else []
        attempted = provider.attempts - prior_attempts if provider else 0
        if provider and (
            attempted != len(dispatches)
            or not receipts
            or [r["request_digest"] for r in receipts] != [d["request_digest"] for d in dispatches]
            or len({r["completion_digest"] for r in provider.receipts}) != len(provider.receipts)
            or any(d["transport"] != "sdk" for d in dispatches)
        ):
            issues.append(dict(code="unverified_completion", step="provider", pack=None))
        observed = [(row.step, row.pack, row.outcome) for row in outcomes]
        calls = [(d["step"], d["pack"]) for d in dispatches]
        for wanted, actual in zip_longest(expected, observed):
            if wanted != actual:
                step, pack, _ = wanted or actual
                issues.append(dict(code="outcome_mismatch", step=step, pack=pack))
        for needed, sent in zip_longest(required_calls, calls):
            if needed != sent:
                if needed:
                    issues.append(dict(code="dispatch_missing", step=needed[0], pack=needed[1]))
                if sent:
                    issues.append(dict(code="unexpected_dispatch", step=sent[0], pack=sent[1]))
        results = [asdict(row) for row in outcomes]
        for item in [*results, *dispatches]:
            if item["manifest_digest"] != target.prompt_manifest_digest:
                issues.append(dict(code="manifest_mismatch", step=item["step"], pack=item["pack"]))
        # Suppress response claims if call order or identity is ambiguous.
        for result in results:
            result["dispatched"] = (
                not issues
                and calls == required_calls
                and observed == expected
                and result["outcome"] == "generated"
            )
        passed = (
            not issues
            and not facts["missing"]
            and not facts["unexpected"]
            and all(
                not q["missing"] and not q["unexpected"] and not q["truncated"]
                for q in facts["questions"]
            )
        )
        arms.append(
            dict(
                name=label,
                run_id=runtime.evidence.get("run_id", str(uuid4())),
                backend=runtime.backend,
                sandbox={
                    key: runtime.evidence[key]
                    for key in (
                        "source_fingerprint",
                        "slot_manifest",
                        "slot_bundle",
                        "epoch",
                        "cleanup",
                    )
                    if key in runtime.evidence
                },
                manifest=target.prompt_manifest_digest,
                dispatches=dispatches,
                receipts=receipts,
                attempted=attempted,
                verified=len(receipts)
                if not any(issue["code"] == "unverified_completion" for issue in issues)
                else sum(
                    r["request_digest"] in {d["request_digest"] for d in dispatches}
                    and sum(
                        t["completion_digest"] == r["completion_digest"] for t in provider.receipts
                    )
                    == 1
                    for r in receipts
                )
                if provider
                else 0,
                outcomes=results,
                issues=issues,
                checks_passed=passed,
                **facts,
            )
        )
    first, repeat = arms[:2]
    comparable = (
        not first["issues"] and not repeat["issues"] and first["dispatches"] == repeat["dispatches"]
    )
    output_changes = []
    if comparable and provider:
        output_changes = [
            d["step"]
            for d, left, right in zip(
                first["dispatches"], first["receipts"], repeat["receipts"], strict=True
            )
            if left["output_digest"] != right["output_digest"]
        ]
    graph_changes = any(first[k] != repeat[k] for k in ("entities", "links", "questions"))
    return dict(
        output_changes=output_changes,
        mode=provider.mode if provider else "scripted",
        approval_eligible=bool(
            provider
            and provider.mode == "openai"
            and execution is not None
            and not candidate_warning(suite, candidate)
            and comparable
            and not graph_changes
            and required_calls
            and exercised_changes(binding, candidate, arms[2]["dispatches"])
            and all(a["checks_passed"] for a in arms)
            and len({a["run_id"] for a in arms}) == 3
        ),
        dataset=suite.digest,
        baseline_comparable=comparable,
        graph_changes=graph_changes,
        baseline_variance=(
            bool(output_changes) or graph_changes or first["outcomes"] != repeat["outcomes"]
        )
        if comparable
        else None,
        arms=arms,
    )
