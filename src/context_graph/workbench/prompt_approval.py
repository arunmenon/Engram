"""Conditional prompt review and read-only #197 transfer. No runtime control writes."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

from fastapi import HTTPException

from context_graph.workbench.execution import _source_fingerprint
from context_graph.workbench.prompt_comparison import (
    call_budget,
    candidate_warning,
    exercised_changes,
    fingerprint,
    synthetic_suite,
)
from context_graph.workbench.prompt_openai import MODEL
from context_graph.workbench.store import ConflictError

if TYPE_CHECKING:
    from collections.abc import Callable
    from sqlite3 import Connection

    from context_graph.tenancy import TenantBinding, TenantCatalog
    from context_graph.workbench.prompt_comparison import PromptSuite


def authorize(
    catalog: Callable[[], TenantCatalog] | None, binding: TenantBinding, owner: str, header: str
) -> None:
    if catalog and header.startswith("Bearer "):
        try:
            current = catalog()
            principal = current.authenticate(header[7:], tenant_hint=binding.tenant_id)
            active = current.binding(binding.tenant_id)
            if (
                principal.credential_id == owner
                and "admin" in principal.roles
                and _source_fingerprint(active) == _source_fingerprint(binding)
            ):
                return
        except Exception:
            pass
    raise HTTPException(403, "Current tenant prompt administrator required.")


def eligible(
    run: dict[str, Any] | None,
    binding: TenantBinding,
    candidate: TenantBinding,
    suite: PromptSuite | None,
) -> bool:
    if not run or not suite or run.get("status") != "complete" or run.get("backend") != "spanner":
        return False
    try:
        report = run["report"]
        arms = report["arms"]
        budget = call_budget(binding, suite)
        if not (
            synthetic_suite(suite)
            and not candidate_warning(suite, candidate)
            and report["approval_eligible"] is True
            and report["mode"] == "openai"
            and report["baseline_comparable"] is True
            and report["graph_changes"] is False
            and report["dataset"] == run["dataset"] == suite.digest
            and binding.settings().llm.model_id == MODEL
            and budget > 0
            and run["attempts"] == run["openai_calls"] == budget
            and [a["name"] for a in arms] == ["baseline", "repeat", "candidate"]
            and exercised_changes(binding, candidate, arms[2]["dispatches"])
            and len({a["run_id"] for a in arms}) == 3
            and len({r["completion_digest"] for a in arms for r in a["receipts"]}) == budget
        ):
            return False
        for arm, target in zip(arms, (binding, binding, candidate), strict=True):
            sandbox = arm["sandbox"]
            if not (
                arm["backend"] == "spanner"
                and arm["checks_passed"] is True
                and not arm["issues"]
                and arm["manifest"] == target.prompt_manifest_digest
                and sandbox["source_fingerprint"] == _source_fingerprint(target)
                and arm["run_id"].endswith("-" + sandbox["source_fingerprint"])
                and sandbox["cleanup"] == "verified"
                and sandbox["epoch"] > 0
                and sandbox["slot_manifest"]
                and sandbox["slot_bundle"]
                and arm["attempted"]
                == arm["verified"]
                == len(arm["receipts"])
                == len(arm["dispatches"])
                == budget // 3
                and all(
                    r["model"] == MODEL
                    and r["request_digest"] == d["request_digest"]
                    and d["transport"] == "sdk"
                    and d["manifest_digest"] == arm["manifest"]
                    for d, r in zip(arm["dispatches"], arm["receipts"], strict=True)
                )
            ):
                return False
        return True
    except (KeyError, TypeError, ValueError, AttributeError):
        return False


def contributors(db: Connection, scope: str, base: str, candidate: str) -> list[str]:
    """Follow edits back to reset, including earlier copies of reused revisions."""
    authors: set[str] = set()
    inherited = {candidate}
    following = False
    for revision_base, digest, author, action in db.execute(
        "SELECT base,candidate,author,action FROM prompt_history "
        "WHERE scope=? AND (base=? OR candidate=?) ORDER BY revision DESC",
        (scope, base, candidate),
    ):
        if revision_base != base:
            # An identical candidate is still the author's work after a rebind.
            authors.add(author)
            following = False
            continue
        if not following and digest not in inherited:
            continue
        if action != "reset" or digest == candidate:
            authors.add(author)
        # A restore replaces the draft. Follow the original candidate instead
        # of attributing the overwritten draft to the restored one.
        following = action == "saved"
        if action != "reset":
            inherited.add(digest)
    return sorted(authors)


def package(
    db: Connection,
    scope: str,
    owner: str,
    binding: TenantBinding,
    candidate: TenantBinding,
    draft: dict[str, Any],
    run: dict[str, Any],
    *,
    approve: bool,
) -> dict[str, Any]:
    authors = contributors(db, scope, draft["base"], draft["candidate"])
    if owner in authors:
        raise HTTPException(403, "An administrator who did not contribute must review this draft.")
    existing = db.execute(
        "SELECT package FROM prompt_approvals WHERE scope=? AND run_id=?", (scope, run["id"])
    ).fetchone()
    if not existing and not approve:
        raise ConflictError("Approve the current comparison before handoff.")
    previous = json.loads(existing[0]) if existing else None
    if previous and previous["approved_by"] != owner:
        raise HTTPException(403, "The approving administrator must authorize this transfer.")
    data = dict(
        kind="engram.approved-prompt-handoff",
        version=1,
        tenant=binding.tenant_id,
        binding_id=binding.binding_id,
        epoch=binding.epoch,
        base=draft["base"],
        bundle_digest=candidate.bundle_digest,
        engine_revision=binding.engine_revision,
        author=draft["author"],
        contributors=authors,
        approved_by=owner,
        approved_at=previous["approved_at"] if previous else datetime.now(UTC).isoformat(),
        revision=draft["revision"],
        manifest=candidate.prompt_manifest_digest,
        prompt_revision=candidate.prompt_revision.model_dump(mode="json")
        if candidate.prompt_revision
        else None,
        dataset=run["dataset"],
        run_id=run["id"],
        seal=run["seal"],
        activation="none",
    )
    data["handoff_digest"] = fingerprint(data)
    if previous:
        if fingerprint(previous) != fingerprint(data):
            raise ConflictError("Approved prompt package no longer matches.")
    else:
        db.execute(
            "INSERT INTO prompt_approvals VALUES(?,?,?)", (scope, run["id"], json.dumps(data))
        )
    return data
