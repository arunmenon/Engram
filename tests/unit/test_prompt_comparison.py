"""Comparison controls use the runtime paths and synthetic data only."""

from dataclasses import replace

import pytest

from context_graph.domain.prompt_revision import PromptRevision, StepGuidance
from context_graph.workbench.prompt_comparison import compare, fixture_suite
from tests.unit.test_workbench_prompts import target


def edited(binding):
    return binding.with_prompt_revision(
        PromptRevision(
            tenant_id=binding.tenant_id,
            revision="r2",
            steps=(StepGuidance(step="intent", guidance="Use explicit evidence"),),
        )
    )


@pytest.mark.parametrize("pack", ["pdlc", "procurement_ops"])
async def test_isolated_arms_measure_real_graph_and_scripted_calls(pack):
    binding = target("a", pack)
    suite = fixture_suite(pack)
    report = await compare(binding, edited(binding), suite)
    assert report["mode"] == "scripted" and not report["approval_eligible"]
    assert not report["baseline_variance"]
    first, repeat, candidate = report["arms"]
    assert len({a["run_id"] for a in report["arms"]}) == 3
    assert first["manifest"] == repeat["manifest"] == binding.prompt_manifest_digest
    assert candidate["manifest"] == edited(binding).prompt_manifest_digest
    for arm in report["arms"]:
        assert arm["checks_passed"], arm["questions"]
        assert not arm["missing"] and not arm["unexpected"]
        assert arm["questions"][0]["ranked"]
        assert arm["questions"][0]["missing"] == []
        assert [item["step"] for item in arm["dispatches"]] == (
            ["extraction", "intent"] if pack == "pdlc" else ["intent"]
        )
        assert [item["outcome"] for item in arm["outcomes"]] == [
            "generated" if pack == "pdlc" else "skipped",
            "skipped",
            "generated",
        ]
        assert all(item["transport"] == "scripted" for item in arm["dispatches"])
        assert all(item["manifest_digest"] == arm["manifest"] for item in arm["dispatches"])
    assert (
        first["dispatches"][-1]["request_digest"] != candidate["dispatches"][-1]["request_digest"]
    )
    assert first["dispatches"][-1]["request_digest"] == repeat["dispatches"][-1]["request_digest"]
    assert "Use explicit evidence" not in str(report)
    if pack == "pdlc":
        assert any("Decision:" in n for n in first["entities"])
        assert any("DERIVED_FROM" in e for e in first["links"])
    else:
        assert any("Supplier:" in n for n in first["entities"])


async def test_fallback_and_unexpected_facts_are_not_success():
    binding = target("a", "pdlc")
    suite = replace(fixture_suite("pdlc"), intent_answer="malformed", expected=("unobserved",))
    report = await compare(binding, edited(binding), suite)
    for arm in report["arms"]:
        assert arm["missing"] == ["unobserved"]
        assert arm["unexpected"]
        assert any(row["outcome"] == "fallback" for row in arm["outcomes"])
        assert not arm["checks_passed"]


@pytest.mark.parametrize("pack", ["pdlc", "procurement_ops"])
async def test_generated_answer_without_dispatch_fails(monkeypatch, pack):
    from context_graph.prompt_audit import PromptDispatch

    monkeypatch.setattr(PromptDispatch, "emit", lambda *args, **kwargs: None)
    binding = target("a", pack)
    report = await compare(binding, edited(binding), fixture_suite(pack))
    assert all(not arm["checks_passed"] for arm in report["arms"])
    for arm in report["arms"]:
        assert {"code": "dispatch_missing", "step": "intent", "pack": None} in arm["issues"]
        assert all(not row["dispatched"] for row in arm["outcomes"])


def test_authorized_comparison_is_versioned_and_ineligible_after_edit(tmp_path):
    from fastapi.testclient import TestClient

    from context_graph.workbench.api import create_app

    binding = target("a", "pdlc")
    other = target("b", "pdlc")
    suite = fixture_suite("pdlc")

    def app(selected, active=binding):
        return create_app(
            database=tmp_path / "db.sqlite3",
            operators={"alpha": "alice", "beta": "bob"},
            prompt_grants={"alice": [active], "bob": [other]},
            prompt_suites={"a": selected},
        )

    path = "/admin/prompts/a"
    with TestClient(app(suite), headers={"Authorization": "Bearer alpha"}) as api:
        body = dict(revision=0, base=api.get(path).json()["base"])
        draft = api.post(
            path + "/draft",
            json=dict(body, steps=[dict(step="intent", guidance="Ask about refunds")]),
        ).json()
        request = dict(body, revision=1, dataset=suite.digest)
        assert (
            api.post(
                path + "/compare", json=request, headers={"Authorization": "Bearer beta"}
            ).status_code
            == 404
        )
        assert api.post(path + "/compare", json=dict(request, dataset="stale")).status_code == 409
        assert api.post(path + "/compare", json=dict(request, samples=[])).status_code == 422
        response = api.post(path + "/compare", json=request)
        assert response.status_code == 200, response.text[:300]
        run = response.json()["comparison"]
        assert run["status"] == "complete" and run["author"] == "alice"
        assert run["candidate"] == draft["candidate"]
        assert run["report"]["arms"][0]["checks_passed"] and not run["report"]["approval_eligible"]
        assert api.get(path).json()["comparison"] == run
    with TestClient(
        app(suite, replace(binding, epoch=binding.epoch + 1)),
        headers={"Authorization": "Bearer alpha"},
    ) as api:
        assert api.get(path).json()["comparison"]["status"] == "stale"
        assert api.post(path + "/compare", json=request).status_code == 409
    with TestClient(
        app(replace(suite, version="v2")), headers={"Authorization": "Bearer alpha"}
    ) as api:
        assert api.get(path).json()["comparison"]["status"] == "stale"
    with TestClient(app(suite), headers={"Authorization": "Bearer alpha"}) as api:
        edited_record = api.post(path + "/draft", json=dict(body, revision=1, steps=[])).json()
        assert edited_record["comparison"]["status"] == "stale"
        assert api.post(path + "/compare", json=request).status_code == 409


def test_interrupted_run_requires_review_before_fresh_sandbox(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient

    from context_graph.workbench import prompts
    from context_graph.workbench.api import create_app
    from context_graph.workbench.prompt_runs import PromptRuns
    from context_graph.workbench.store import Store

    database = tmp_path / "control.sqlite"
    binding = target("a", "procurement_ops")
    suite = fixture_suite("procurement_ops")

    def app():
        return create_app(
            database=database,
            operators={"alpha": "alice"},
            prompt_grants={"alice": [binding]},
            prompt_suites={"a": suite},
        )

    headers = {"Authorization": "Bearer alpha"}
    path = "/admin/prompts/a"
    body = dict(revision=1, base=prompts._base(binding), dataset=suite.digest)

    async def fail(*args, progress):
        progress("baseline", 0, "projected")
        raise ValueError("private raw input")

    with TestClient(app(), headers=headers) as api:
        draft = api.post(
            path + "/draft",
            json=dict(
                revision=0,
                base=prompts._base(binding),
                steps=[dict(step="intent", guidance="Purchasing")],
            ),
        ).json()
        with monkeypatch.context() as patch:
            patch.setattr(prompts, "compare", fail)
            denied = api.post(path + "/compare", json=body)
            assert denied.status_code == 409 and "private raw input" not in denied.text
        failed = api.get(path).json()["comparison"]
        assert failed["status"] == "interrupted" and "report" not in failed
        assert failed["progress"]["baseline"]["phase"] == "projected"
        assert api.post(path + "/compare", json=body).status_code == 409
        runs = PromptRuns(Store(database))
        crashed = runs.start(
            prompts._scope(binding),
            "alice",
            prompts._base(binding),
            1,
            suite.digest,
            draft["candidate"],
            failed["id"],
        )
        assert api.post(path + "/compare", json=body).status_code == 409
    with TestClient(app(), headers=headers) as api:
        interrupted = api.get(path).json()["comparison"]
        assert interrupted["id"] == crashed["id"] and interrupted["status"] == "interrupted"
        assert (
            api.post(path + "/compare", json=dict(body, reviewed=failed["id"])).status_code == 409
        )
        recovered = api.post(path + "/compare", json=dict(body, reviewed=crashed["id"])).json()[
            "comparison"
        ]
        assert recovered["status"] == "complete" and recovered["id"] != crashed["id"]


@pytest.mark.parametrize("mutation", ["none", "missing_link", "punctuation"])
async def test_explicit_scope_diagnostic(mutation):
    import json

    from context_graph.workbench.prompt_comparison import explicit_scope_probe

    binding = target("a", "pdlc")
    suite = explicit_scope_probe()
    assert suite.digest != fixture_suite("pdlc").digest
    answer = json.loads(suite.extraction_answer)
    if mutation == "missing_link":
        answer["links"] = []
    if mutation == "punctuation":
        answer["nodes"][0]["statement"] = answer["nodes"][0]["statement"].rstrip(".")
    report = await compare(
        binding, edited(binding), replace(suite, extraction_answer=json.dumps(answer))
    )
    for arm in report["arms"]:
        assert arm["checks_passed"] is (mutation == "none")
        assert not arm["questions"][0]["missing"]
        if mutation == "missing_link":
            assert len(arm["missing"]) == 1 and " APPLIES_TO " in arm["missing"][0]
        if mutation == "punctuation":
            assert arm["missing"] and arm["unexpected"]
    assert not report["approval_eligible"]


@pytest.mark.parametrize(
    ("suffix", "link", "observed_id"),
    [
        ("with idempotency keys", False, None),
        ("with idempotency keys", True, None),
        (
            "with idempotency keys.",
            False,
            "7deb27a70eb9bb1966a76aa06ced50ab6bd351e6b5b7603b2eedcb776df464bb",
        ),
        (
            "with idempotency keys.",
            True,
            "7deb27a70eb9bb1966a76aa06ced50ab6bd351e6b5b7603b2eedcb776df464bb",
        ),
        (
            "using idempotency keys.",
            True,
            "405d42a57a0788fc431e0c4c9a6f1ef5026356a0a9c2582203c7e985660791fc",
        ),
    ],
)
async def test_delivery_identity_and_scope_fail_independently(suffix, link, observed_id):
    """Replay the two Spanner decision IDs with synthetic answers and exact v1 checks."""
    import json

    binding = target("a", "pdlc")
    suite = fixture_suite("pdlc")
    answer = json.loads(suite.extraction_answer)
    answer["nodes"][0]["statement"] = "Retry failed refunds " + suffix
    section = "DesignElement:refunds|retry|1"
    if link:
        answer["links"] = [{"type": "APPLIES_TO", "from": "n1", "to": section, "confidence": 0.9}]
    report = await compare(
        binding, edited(binding), replace(suite, extraction_answer=json.dumps(answer))
    )
    expected = next(
        item for item in suite.expected if item.startswith("Decision:") and " " not in item
    )
    actual = "Decision:" + observed_id if observed_id else expected
    provenance = next(
        item for item in suite.expected if item.startswith(expected + " DERIVED_FROM ")
    )
    for arm in report["arms"]:
        assert not arm["issues"]
        assert arm["checks_passed"] is (not observed_id and not link)
        assert arm["missing"] == (sorted([expected, provenance]) if observed_id else [])
        extra = [actual, provenance.replace(expected, actual)] if observed_id else []
        if link:
            extra.append(f"{actual} APPLIES_TO {section}")
        assert arm["unexpected"] == sorted(extra)
        (question,) = arm["questions"]
        assert not question["missing"] and not question["unexpected"] and not question["truncated"]
    assert not report["approval_eligible"]
