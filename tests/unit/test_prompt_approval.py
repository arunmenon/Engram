"""Synthetic review evidence only. No live approval, storage or model calls."""

import json
import sqlite3
from dataclasses import replace
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from context_graph.tenancy import CredentialGrant, Principal, TenantCatalog
from context_graph.workbench.api import create_app
from context_graph.workbench.engine import engine_revision
from context_graph.workbench.prompt_comparison import fingerprint, fixture_suite
from context_graph.workbench.prompt_openai import MODEL
from tests.unit.test_workbench_execution import Slot, runner
from tests.unit.test_workbench_prompts import target


@pytest.fixture(params=["pdlc", "procurement_ops"])
def review(tmp_path, request):
    from context_graph.domain.prompt_revision import StepGuidance
    from context_graph.workbench.execution import _source_fingerprint
    from context_graph.workbench.prompt_comparison import call_budget
    from context_graph.workbench.prompts import _candidate

    pack = request.param
    binding = replace(target("a", pack, MODEL), engine_revision=engine_revision())
    suite = fixture_suite(pack)
    database = tmp_path / "reviews.sqlite"
    tokens = {
        person: person + "-synthetic-credential"
        for person in ["author", "reviewer", "reader", "second"]
    }
    grants = {person: [binding] for person in tokens}

    def catalog(admin=True, active=binding, other=None):
        return TenantCatalog(
            (active, other) if other else (active,),
            tuple(
                CredentialGrant.from_token(
                    Principal(
                        person,
                        other.tenant_id if other and person == "reviewer" else active.tenant_id,
                        frozenset(
                            {
                                "admin"
                                if person in {"author", "second"} or person == "reviewer" and admin
                                else "api"
                            }
                        ),
                        "test",
                    ),
                    token,
                )
                for person, token in tokens.items()
            ),
        )

    current = [catalog()]
    app = create_app(
        database=database,
        operators={token: name for name, token in tokens.items()},
        prompt_grants=grants,
        prompt_suites={"a": suite},
        execution=runner(Slot()),
        prompt_approvers=lambda: current[0],
    )
    path = "/admin/prompts/a"

    def headers(person):
        return {"Authorization": "Bearer " + tokens[person]}

    with TestClient(app, headers=headers("author")) as client:
        base = client.get(path).json()["base"]
        draft = client.post(
            path + "/draft",
            json=dict(
                base=base, revision=0, steps=[dict(step="intent", guidance="Use explicit evidence")]
            ),
        ).json()

        def post(action, body, person="reviewer"):
            return client.post(path + "/" + action, json=body, headers=headers(person))

        def get():
            return client.get(path, headers=headers("reviewer")).json()

        def publish(*, omit_intent=False, **changes):
            # Inject server-side evidence to test the conditional write, never via a public API.
            with sqlite3.connect(database) as db:
                scope = db.execute("SELECT scope FROM prompt_history").fetchone()[0]
                arms = []
                for name in ("baseline", "repeat", "candidate"):
                    candidate = _candidate(
                        binding, [StepGuidance.model_validate(s) for s in draft["steps"]]
                    )
                    target_binding = candidate if name == "candidate" else binding
                    pin = target_binding.prompt_manifest_digest
                    source = _source_fingerprint(target_binding)
                    count = call_budget(binding, suite) // 3
                    arms.append(
                        dict(
                            name=name,
                            run_id="slot-" + name + "-" + source,
                            backend="spanner",
                            manifest=pin,
                            checks_passed=True,
                            sandbox=dict(
                                source_fingerprint=source,
                                cleanup="verified",
                                epoch=2,
                                slot_manifest="slot-pin",
                                slot_bundle="slot-bundle",
                            ),
                            issues=[],
                            verified=count,
                            attempted=count,
                            receipts=[
                                dict(
                                    model=MODEL,
                                    completion_digest=f"{name}-{i}",
                                    request_digest=str(i),
                                )
                                for i in range(count)
                            ],
                            dispatches=[
                                dict(
                                    step="hyde" if omit_intent else draft["steps"][0]["step"],
                                    pack=draft["steps"][0].get("pack"),
                                    manifest_digest=pin,
                                    transport="sdk",
                                    request_digest=str(i),
                                )
                                for i in range(count)
                            ],
                        )
                    )
                report = dict(
                    mode="openai",
                    approval_eligible=True,
                    baseline_comparable=True,
                    graph_changes=False,
                    dataset=suite.digest,
                    arms=arms,
                )
                report.update(changes)
                record = dict(
                    attempts=3 * count,
                    openai_calls=3 * count,
                    id="run",
                    scope=scope,
                    revision=draft["revision"],
                    base=base,
                    candidate=draft["candidate"],
                    dataset=suite.digest,
                    author="author",
                    backend="spanner",
                    report=report,
                )
                record["seal"] = fingerprint(record)
                db.execute(
                    "INSERT INTO prompt_runs VALUES (?,?,'complete',?)",
                    ("run", scope, json.dumps(record)),
                )
                return dict(
                    base=base, revision=draft["revision"], run_id="run", seal=record["seal"]
                )

        yield SimpleNamespace(
            post=post,
            get=get,
            publish=publish,
            base=base,
            current=current,
            catalog=catalog,
            grants=grants,
            binding=binding,
            pack=pack,
            draft=draft,
            database=database,
        )


def test_separate_admin_and_revocation(review):
    body = review.publish()
    assert review.get()["can_approve"]
    assert review.post("approve", body, "author").status_code == 403
    assert review.post("approve", body, "reader").status_code == 403
    assert review.post("approve", dict(body, seal="old")).status_code == 409
    approved = review.post("approve", body)
    assert approved.status_code == 200, approved.text[:200]
    package = review.post("handoff", body).json()
    assert package["approved_by"] == "reviewer" and package["author"] == "author"
    assert package["manifest"] == review.draft["candidate"]
    assert package["prompt_revision"]["steps"] == review.draft["steps"]
    assert review.post("handoff", body, "second").status_code == 403
    assert review.post("handoff/verify", package, "second").status_code == 403
    assert package["activation"] == "none"
    assert review.post("handoff", body).json() == package
    assert review.post("handoff/verify", package).json()["valid"]
    assert review.post("handoff/verify", dict(package, author="other")).status_code == 409
    review.current[0] = review.catalog(False)
    assert review.post("handoff", body).status_code == 403
    assert review.post("handoff/verify", package).status_code == 403


@pytest.mark.parametrize(
    "changes",
    [
        dict(mode="scripted"),
        dict(mode="simulated-openai"),
        dict(graph_changes=True),
        dict(baseline_comparable=False),
        dict(approval_eligible=False),
    ],
)
def test_invalid_evidence(review, changes):
    body = review.publish(**changes)
    assert not review.get()["can_approve"]
    assert review.post("approve", body).status_code == 409


def test_edit_invalidates_approval(review):
    body = review.publish()
    review.post("approve", body).raise_for_status()
    review.post("draft", dict(base=review.base, revision=1, steps=[]), "author").raise_for_status()
    assert review.post("handoff", body).status_code == 409
    assert review.post("approve", body).status_code == 409
    with sqlite3.connect(review.database) as db:
        assert db.execute("SELECT count(*) FROM prompt_approvals").fetchone() == (1,)


def test_revoke_before_commit(review, monkeypatch):
    from context_graph.workbench import prompt_approval

    body = review.publish()
    original = prompt_approval.package

    def revoke(*args, **kwargs):
        result = original(*args, **kwargs)
        review.current[0] = review.catalog(False)
        return result

    monkeypatch.setattr(prompt_approval, "package", revoke)
    assert review.post("approve", body).status_code == 403
    with sqlite3.connect(review.database) as db:
        assert db.execute("SELECT count(*) FROM prompt_approvals").fetchone() == (0,)


def test_changed_scope_not_exercised(review):
    body = review.publish(omit_intent=True)
    assert review.post("approve", body).status_code == 409


def test_other_tenant_admin(review):
    body = review.publish()
    review.current[0] = review.catalog(other=target("b", review.pack, MODEL))
    assert not review.get()["can_approve"]
    assert review.post("approve", body).status_code == 403
    review.current[0] = review.catalog()
    package = review.post("approve", body).json()
    review.current[0] = review.catalog(other=target("b", review.pack, MODEL))
    assert review.post("handoff", body).status_code == 403
    assert review.post("handoff/verify", package).status_code == 403


def test_rebinding_after_approval(review):
    body = review.publish()
    package = review.post("approve", body).json()
    upgraded = replace(review.binding, epoch=review.binding.epoch + 1)
    review.current[0] = review.catalog(active=upgraded)
    assert not review.get()["can_approve"]
    assert review.post("handoff", body).status_code == 403
    review.grants["reviewer"][0] = upgraded
    assert review.get()["stale"]
    assert review.post("approve", body).status_code == 409
    assert review.post("handoff", body).status_code == 409
    assert review.post("handoff/verify", package).status_code == 409
    with sqlite3.connect(review.database) as db:
        assert (
            json.loads(db.execute("SELECT package FROM prompt_approvals").fetchone()[0]) == package
        )


def test_invalid_handoff_number(review):
    body = review.publish()
    package = review.post("approve", body).json()
    assert review.post("handoff/verify", dict(package, epoch=2**60)).status_code == 422
    assert review.post("handoff/verify", package).json()["valid"]


def test_prior_contributor_cannot_approve_combined_draft(review):
    steps = [dict(step="intent", guidance="Use explicit evidence\nKeep dates")]
    review.draft.update(
        review.post("draft", dict(base=review.base, revision=1, steps=steps), "second").json()
    )
    body = review.publish()
    assert review.post("approve", body, "author").status_code == 403
    assert review.post("approve", body, "second").status_code == 403
    package = review.post("approve", body, "reviewer").json()
    assert package["contributors"] == ["author", "second"]


@pytest.mark.parametrize(
    "rule", ["Save a decision only when it was approved.", "Only extract approved decisions."]
)
def test_approval_rule_conflicts_with_unapproved_delivery_fixture(review, rule):
    if review.pack != "pdlc":
        assert not review.get().get("comparison_warning")
        return
    steps = [dict(step="extraction", pack="pdlc", guidance=rule)]
    review.draft.update(
        review.post("draft", dict(base=review.base, revision=1, steps=steps), "author").json()
    )
    body = review.publish()
    assert review.post("approve", body).status_code == 409
    assert not review.get()["can_approve"]
    record = review.get()
    assert record["comparison_warning"]
    assert record["dataset"]["openai_calls"] == 0
    blocked = review.post(
        "compare",
        dict(
            base=review.base,
            revision=2,
            dataset=record["dataset"]["digest"],
            backend="spanner",
            openai_calls=9,
        ),
    )
    assert blocked.status_code == 409
    assert "Approval is blocked" in blocked.text


def test_reset_discards_unrelated_contributors(review):
    review.post("draft", dict(base=review.base, revision=1, steps=[]), "author").raise_for_status()
    steps = [dict(step="intent", guidance="Keep dates")]
    review.draft.update(
        review.post("draft", dict(base=review.base, revision=2, steps=steps), "second").json()
    )
    package = review.post("approve", review.publish(), "author")
    assert package.status_code == 200, package.text
    assert package.json()["contributors"] == ["second"]


def test_restore_keeps_original_contributors(review):
    steps = [dict(step="intent", guidance="Use explicit evidence\nKeep dates")]
    review.post(
        "draft", dict(base=review.base, revision=1, steps=steps), "second"
    ).raise_for_status()
    review.post("draft", dict(base=review.base, revision=2, steps=[]), "second").raise_for_status()
    review.draft.update(
        review.post("restore", dict(base=review.base, revision=3, source=2), "second").json()
    )
    assert review.post("approve", review.publish(), "author").status_code == 403
