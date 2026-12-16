"""Operator prompt authoring on server-provided tenant bindings. No activation."""

from __future__ import annotations

import asyncio
import hashlib
import json
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

import rfc8785
from fastapi import Depends, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field

from context_graph.domain.intent_prompt import build_intent_prompt
from context_graph.domain.prompt_revision import PromptRevision, StepGuidance
from context_graph.domain.query_expansion import build_hyde_prompt
from context_graph.workbench import prompt_approval
from context_graph.workbench.engine import engine_revision
from context_graph.workbench.prompt_comparison import (
    call_budget,
    compare,
    comparison_warning,
    fingerprint,
    profiles_for,
    synthetic_suite,
)
from context_graph.workbench.prompt_openai import MODEL, OpenAISandbox
from context_graph.workbench.prompt_runs import PromptRuns
from context_graph.workbench.store import ConflictError

if TYPE_CHECKING:
    from collections.abc import Callable

    from fastapi import FastAPI

    from context_graph.tenancy import TenantBinding, TenantCatalog
    from context_graph.workbench.execution import SpannerExecution
    from context_graph.workbench.prompt_comparison import PromptSuite
    from context_graph.workbench.store import Store


class Version(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)
    base: str
    revision: int = Field(strict=True, ge=0)


class Review(Version):
    run_id: str
    seal: str


class Compare(Version):
    backend: str = "isolated-memory"
    openai_calls: int = Field(default=0, strict=True, ge=0)
    dataset: str
    reviewed: str | None = None
    previous_run: str | None = None


class Draft(Version):
    steps: list[StepGuidance] = Field(max_length=64)


class Preview(Draft):
    text: str = Field(max_length=20_000)
    query: str = Field(min_length=1, max_length=4096)


class Restore(Version):
    source: int = Field(strict=True, ge=1)


def _scope(binding: TenantBinding) -> str:
    identity = [binding.tenant_id, binding.database_resource, binding.binding_id]
    return hashlib.sha256(rfc8785.dumps(identity)).hexdigest()


def _base(binding: TenantBinding) -> str:
    """Invalidate editor snapshots and reports across rebindings, even with identical packs."""
    identity: list[Any] = [_scope(binding), binding.epoch, binding.bundle_digest]
    return "sha256:" + hashlib.sha256(rfc8785.dumps(identity)).hexdigest()


def _candidate(binding: TenantBinding, steps: list[StepGuidance]) -> TenantBinding:
    if not steps:
        return binding.with_prompt_revision(None)
    if binding.prompt_revision and tuple(steps) == binding.prompt_revision.steps:
        return binding
    digest = hashlib.sha256(rfc8785.dumps([step.model_dump() for step in steps])).hexdigest()
    return binding.with_prompt_revision(
        PromptRevision(tenant_id=binding.tenant_id, revision="draft-" + digest, steps=tuple(steps))
    )


def _steps(binding: TenantBinding) -> list[dict[str, Any]]:
    revision = binding.prompt_revision
    return [item.model_dump(mode="json") for item in revision.steps] if revision else []


def render_preview(
    binding: TenantBinding, candidate: TenantBinding, sample: Preview
) -> list[dict[str, Any]]:
    settings = binding.settings()
    profiles = profiles_for(binding)
    rows: list[dict[str, Any]] = []

    def add(step: str, pack: str | None, enabled: bool, original: str) -> None:
        def render(target: TenantBinding) -> str:
            revision = target.prompt_revision
            return revision.render(step, original, pack=pack) if revision else original

        rows.append(
            dict(
                step=step,
                pack=pack,
                enabled=enabled,
                baseline=render(binding),
                candidate=render(candidate),
            )
        )

    for profile in profiles:
        if profile.nodes or profile.edges:
            add(
                "extraction",
                profile.pack_name,
                True,
                profile.prompt(sample.text[: profile.max_text_chars], []),
            )
    add("intent", None, settings.intent.use_llm, build_intent_prompt(sample.query))
    add("hyde", None, settings.hyde.enabled, build_hyde_prompt(sample.query))
    return rows


def register_prompts(
    app: FastAPI,
    store: Store,
    authenticate: Any,
    grants: dict[str, list[TenantBinding]],
    suites: dict[str, PromptSuite],
    providers: dict[tuple[str, str], Callable[[], OpenAISandbox]],
    execution: SpannerExecution | None,
    approvers: Callable[[], TenantCatalog] | None,
) -> PromptRuns:
    backend = "spanner" if execution is not None else "isolated-memory"
    runs = PromptRuns(store)
    with store.connect() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS prompt_approvals (
            scope TEXT NOT NULL,run_id TEXT NOT NULL,package TEXT NOT NULL,
            PRIMARY KEY(scope,run_id))""")
        db.execute("""CREATE TABLE IF NOT EXISTS prompt_history (
            scope TEXT NOT NULL, revision INTEGER NOT NULL, base TEXT NOT NULL,
            candidate TEXT NOT NULL, author TEXT NOT NULL, action TEXT NOT NULL,
            created TEXT NOT NULL, steps TEXT NOT NULL, PRIMARY KEY(scope, revision))""")

    def require(owner: str, tenant: str) -> TenantBinding:
        matches = [b for b in grants.get(owner, []) if b.tenant_id == tenant]
        if len(matches) != 1:
            raise HTTPException(404, "Prompt library unavailable")
        return matches[0]

    def view(binding: TenantBinding, owner: str, header: str = "") -> dict[str, Any]:
        with store.connect() as db:
            rows = db.execute(
                "SELECT revision,base,candidate,author,action,created FROM prompt_history "
                "WHERE scope=? ORDER BY revision",
                (_scope(binding),),
            ).fetchall()
            latest = rows[-1] if rows else None
            authors = (
                prompt_approval.contributors(db, _scope(binding), _base(binding), latest[2])
                if latest
                else []
            )
            steps = (
                json.loads(
                    db.execute(
                        "SELECT steps FROM prompt_history WHERE scope=? AND revision=?",
                        (_scope(binding), latest[0]),
                    ).fetchone()[0]
                )
                if latest
                else _steps(binding)
            )
        settings = binding.settings()
        scopes = [
            dict(
                step="extraction",
                pack=p.pack_name,
                enabled=True,
                nodes=list(p.nodes),
                edges=list(p.edges),
            )
            for p in profiles_for(binding)
            if p.nodes or p.edges
        ]
        scopes.extend(
            [
                dict(step="intent", pack=None, enabled=settings.intent.use_llm),
                dict(step="hyde", pack=None, enabled=settings.hyde.enabled),
            ]
        )
        suite = suites.get(binding.tenant_id)
        warning = comparison_warning(suite, steps)
        dataset = suite.digest if suite else None
        run = runs.latest(
            _scope(binding),
            _base(binding),
            latest[0] if latest else 0,
            dataset,
            latest[2] if latest else None,
            backend,
        )
        approval = None
        can_approve = False
        if latest and run and run.get("status") == "complete" and approvers:
            with store.connect() as db:
                prior = db.execute(
                    "SELECT package FROM prompt_approvals WHERE scope=? AND run_id=?",
                    (_scope(binding), run["id"]),
                ).fetchone()
                if prior:
                    saved = json.loads(prior[0])
                    approval = {
                        k: saved[k] for k in ("approved_by", "approved_at", "handoff_digest")
                    }
            try:
                prompt_approval.authorize(approvers, binding, owner, header)
                candidate = _candidate(binding, [StepGuidance.model_validate(s) for s in steps])
                can_approve = (
                    (not approval or approval["approved_by"] == owner)
                    and owner not in authors
                    and candidate.prompt_manifest_digest == latest[2]
                    and engine_revision() == binding.engine_revision
                    and prompt_approval.eligible(run, binding, candidate, suite)
                )
            except (HTTPException, ValueError):
                pass
        return dict(
            contributors=authors,
            comparison_warning=warning,
            dataset=dict(
                version=suite.version,
                backend=backend,
                openai_calls=call_budget(binding, suite)
                if not warning
                and (owner, binding.tenant_id) in providers
                and settings.llm.model_id == MODEL
                and synthetic_suite(suite)
                else 0,
                digest=dataset,
                examples=len(json.loads(suite.samples_json)),
                questions=[q.text for q in suite.questions],
            )
            if suite
            else None,
            comparison=run,
            approval=approval,
            scopes=scopes,
            targets=[
                dict(pack=p.name, kind=kind, target=target)
                for p in binding.bundle.registry.packs
                for kind, types in (("node", p.types.nodes), ("edge", p.types.edges))
                for target in types
            ],
            tenant=binding.tenant_id,
            base=_base(binding),
            manifest=binding.prompt_manifest_digest,
            active_steps=_steps(binding),
            active_version=binding.prompt_revision.revision if binding.prompt_revision else None,
            packs=[p.name for p in binding.bundle.registry.packs],
            model=binding.settings().llm.model_id,
            steps=steps,
            revision=latest[0] if latest else 0,
            author=latest[3] if latest else None,
            candidate=latest[2] if latest else binding.prompt_manifest_digest,
            stale=bool(latest and latest[1] != _base(binding)),
            can_approve=can_approve,
            history=[
                dict(
                    revision=r[0], base=r[1], candidate=r[2], author=r[3], action=r[4], created=r[5]
                )
                for r in rows
            ],
        )

    @app.get("/admin/prompts")
    async def libraries(response: Response, owner: str = Depends(authenticate)) -> list[str]:
        response.headers["Cache-Control"] = "no-store"
        return sorted({b.tenant_id for b in grants.get(owner, [])})

    @app.get("/admin/prompts/{tenant}")
    async def library(
        tenant: str, response: Response, request: Request, owner: str = Depends(authenticate)
    ) -> dict[str, Any]:
        response.headers["Cache-Control"] = "no-store"
        return view(require(owner, tenant), owner, request.headers.get("authorization", ""))

    @app.post("/admin/prompts/{tenant}/compare")
    async def evaluate(
        http_request: Request,
        tenant: str,
        body: dict[str, Any],
        response: Response,
        owner: str = Depends(authenticate),
    ) -> dict[str, Any]:
        response.headers["Cache-Control"] = "no-store"
        binding = require(owner, tenant)
        suite = suites.get(tenant)
        if suite is None:
            raise HTTPException(404, "No approved comparison dataset")
        try:
            request = Compare.model_validate(body)
        except ValueError:
            raise HTTPException(422, "Invalid comparison request") from None
        if request.backend != backend:
            raise ConflictError("Sandbox changed. Review the current storage selection.")
        current = view(binding, owner)
        if request.dataset != suite.digest or request.base != _base(binding) or current["stale"]:
            raise ConflictError("The dataset or binding changed. Review the current draft.")
        candidate = _candidate(
            binding, [StepGuidance.model_validate(item) for item in current["steps"]]
        )
        if not candidate.prompt_manifest_digest:
            raise ConflictError("No validated candidate")
        factory = providers.get((owner, tenant)) if request.openai_calls else None
        if request.openai_calls:
            if current["comparison_warning"]:
                raise ConflictError(current["comparison_warning"])
            if (
                factory is None
                or binding.settings().llm.model_id != MODEL
                or not synthetic_suite(suite)
            ):
                raise HTTPException(403, "OpenAI comparison unavailable")
            if request.openai_calls != call_budget(binding, suite):
                raise ConflictError("The call limit changed. Review the comparison again.")
        row = runs.start(
            _scope(binding),
            owner,
            request.base,
            request.revision,
            suite.digest,
            candidate.prompt_manifest_digest,
            request.reviewed,
            request.openai_calls,
            request.previous_run,
            backend,
        )

        def authorized() -> None:
            if (
                require(owner, tenant) is not binding
                or suites.get(tenant) is not suite
                or (factory and providers.get((owner, tenant)) is not factory)
            ):
                raise ConflictError("Comparison authority changed")

        def progress(arm: str, index: int, phase: str) -> None:
            authorized()
            row["progress"][arm] = {"event": index + 1, "phase": phase}
            runs.update(row)

        def reserve() -> None:
            authorized()
            attempts = row.get("attempts", 0) + 1
            if attempts > request.openai_calls:
                raise ConflictError("Comparison call limit exceeded")
            row["attempts"] = attempts
            runs.update(row)

        try:
            if factory:
                async with factory() as provider:
                    provider.check_authority = authorized
                    provider.before_call = reserve
                    report = await compare(
                        binding, candidate, suite, execution, progress=progress, provider=provider
                    )
            else:
                report = await compare(binding, candidate, suite, execution, progress=progress)
            authorized()
            runs.update(dict(row, report=report), "complete")
        except asyncio.CancelledError:
            runs.update(row, "interrupted")
            raise
        except Exception:
            runs.update(row, "interrupted")
            raise HTTPException(
                409, "Comparison interrupted. Reload and review before retrying."
            ) from None
        return view(binding, owner, http_request.headers.get("authorization", ""))

    def review_current(
        tenant: str,
        owner: str,
        request: Request,
        body: dict[str, Any],
        *,
        approve: bool = False,
        verify: bool = False,
    ) -> dict[str, Any]:
        binding = require(owner, tenant)
        header = request.headers.get("authorization", "")
        prompt_approval.authorize(approvers, binding, owner, header)
        try:
            submitted_digest = fingerprint(body) if verify else None
            expected = Review.model_validate(
                {k: body[k] for k in Review.model_fields} if verify else body
            )
        except (ValueError, KeyError, rfc8785.CanonicalizationError, RecursionError):
            raise HTTPException(422, "Invalid prompt review reference or handoff") from None
        scope = _scope(binding)
        with store.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            suite = suites.get(tenant)
            draft = view(binding, owner)
            run = draft["comparison"]
            if (
                draft["stale"]
                or not run
                or binding.engine_revision != engine_revision()
                or (expected.base, expected.revision, expected.run_id, expected.seal)
                != (draft["base"], draft["revision"], run["id"], run.get("seal"))
            ):
                raise ConflictError("Review the latest draft and comparison.")
            candidate = _candidate(
                binding, [StepGuidance.model_validate(step) for step in draft["steps"]]
            )
            if (
                candidate.prompt_manifest_digest != draft["candidate"]
                or run["scope"] != scope
                or not prompt_approval.eligible(run, binding, candidate, suite)
            ):
                raise ConflictError("Current verified OpenAI and Spanner evidence required.")
            data = prompt_approval.package(
                db, scope, owner, binding, candidate, draft, run, approve=approve
            )
            if verify and fingerprint(data) != submitted_digest:
                raise ConflictError("Package does not match the approved handoff.")
            if require(owner, tenant) is not binding or suites.get(tenant) is not suite:
                raise ConflictError("Review authority changed.")
            prompt_approval.authorize(approvers, binding, owner, header)
            return {"valid": True} if verify else data

    @app.post("/admin/prompts/{tenant}/approve")
    async def approve_prompt(
        tenant: str,
        body: dict[str, Any],
        request: Request,
        response: Response,
        owner: str = Depends(authenticate),
    ) -> dict[str, Any]:
        response.headers["Cache-Control"] = "no-store"
        return review_current(tenant, owner, request, body, approve=True)

    @app.post("/admin/prompts/{tenant}/handoff")
    async def prompt_handoff(
        tenant: str,
        body: dict[str, Any],
        request: Request,
        response: Response,
        owner: str = Depends(authenticate),
    ) -> dict[str, Any]:
        response.headers["Cache-Control"] = "no-store"
        return review_current(tenant, owner, request, body)

    @app.post("/admin/prompts/{tenant}/handoff/verify")
    async def verify_prompt(
        tenant: str,
        body: dict[str, Any],
        request: Request,
        response: Response,
        owner: str = Depends(authenticate),
    ) -> dict[str, Any]:
        response.headers["Cache-Control"] = "no-store"
        return review_current(tenant, owner, request, body, verify=True)

    @app.post("/admin/prompts/{tenant}/{action}")
    async def update(
        tenant: str,
        action: str,
        body: dict[str, Any],
        response: Response,
        owner: str = Depends(authenticate),
    ) -> dict[str, Any]:
        response.headers["Cache-Control"] = "no-store"
        binding = require(owner, tenant)
        scope = _scope(binding)
        schemas: dict[str, type[Draft] | type[Restore]] = {
            "draft": Draft,
            "preview": Preview,
            "restore": Restore,
        }
        schema = schemas.get(action)
        if schema is None:
            raise HTTPException(404, "Unknown prompt action")
        try:
            request = schema.model_validate(body)
            with store.connect() as db:
                db.execute("BEGIN IMMEDIATE" if action != "preview" else "BEGIN")
                latest = db.execute(
                    "SELECT COALESCE(MAX(revision),0) FROM prompt_history WHERE scope=?", (scope,)
                ).fetchone()[0]
                if request.base != _base(binding) or request.revision != latest:
                    raise ConflictError(
                        "The draft or tenant configuration changed. Reload before continuing."
                    )
                if isinstance(request, Restore):
                    prior = db.execute(
                        "SELECT base,steps,candidate FROM prompt_history "
                        "WHERE scope=? AND revision=?",
                        (scope, request.source),
                    ).fetchone()
                    if not prior or prior[0] != _base(binding):
                        raise ConflictError("This version requires revalidation.")
                    steps = [StepGuidance.model_validate(item) for item in json.loads(prior[1])]
                    event = "restored"
                else:
                    steps = request.steps
                    event = "saved" if steps else "reset"
                candidate = _candidate(binding, steps)
                if isinstance(request, Preview):
                    return dict(
                        candidate=candidate.prompt_manifest_digest,
                        prompts=render_preview(binding, candidate, request),
                    )
                if isinstance(request, Restore) and prior[2] != candidate.prompt_manifest_digest:
                    raise ConflictError("Historical prompt digest changed.")
                db.execute(
                    "INSERT INTO prompt_history VALUES(?,?,?,?,?,?,?,?)",
                    (
                        scope,
                        latest + 1,
                        _base(binding),
                        candidate.prompt_manifest_digest,
                        owner,
                        event,
                        datetime.now(UTC).isoformat(),
                        json.dumps(_steps(candidate)),
                    ),
                )
        except ValueError:
            raise HTTPException(
                422, "Check prompt fields, pack references, conflicts and size limits."
            ) from None
        return view(binding, owner)

    return runs
