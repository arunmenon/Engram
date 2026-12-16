"""Intercept the OpenAI HTTP boundary. These are simulated responses only."""

import json

import httpx
import pytest

from context_graph.workbench.prompt_comparison import compare, fixture_suite
from context_graph.workbench.prompt_openai import MODEL, OpenAISandbox
from tests.unit.test_prompt_comparison import edited
from tests.unit.test_tenant_catalog import bind
from tests.unit.test_workbench_prompts import target


@pytest.mark.parametrize("pack", ["pdlc", "procurement_ops"])
@pytest.mark.parametrize("variance", [False, True])
async def test_openai_steps(pack, variance):
    settings = target("a", pack, MODEL).settings()
    settings.hyde.enabled = True
    binding = bind("a", settings)
    suite = fixture_suite(pack)
    answers = ([suite.extraction_answer] if pack == "pdlc" else []) + [
        suite.hyde_answer,
        suite.intent_answer,
    ]
    requests = []

    def respond(request):
        assert str(request.url) == "https://api.openai.com/v1/chat/completions"
        body = json.loads(request.content)
        assert body["model"] == MODEL and body["store"] is False
        answer = answers[len(requests) % len(answers)]
        if variance and len(requests) == 2 * len(answers) - 2:
            answer += " Another passage."
        requests.append(body)
        return httpx.Response(
            200,
            json=dict(
                id=f"chatcmpl-{len(requests)}",
                model=MODEL,
                choices=[dict(finish_reason="stop", message=dict(content=answer))],
                usage=dict(prompt_tokens=10, completion_tokens=5),
            ),
        )

    async with OpenAISandbox("test-only", transport=httpx.MockTransport(respond)) as provider:
        result = await compare(binding, edited(binding), suite, provider=provider)
    assert len(requests) == 3 * len(answers)
    assert result["mode"] == "simulated-openai" and not result["approval_eligible"]
    assert result["baseline_variance"] is variance
    assert result["output_changes"] == (["hyde"] if variance else [])
    for arm in result["arms"]:
        assert arm["checks_passed"]
        assert [r["request_digest"] for r in arm["receipts"]] == [
            d["request_digest"] for d in arm["dispatches"]
        ]
        assert len(arm["receipts"]) == len(answers)
        assert all(r["model"] == MODEL for r in arm["receipts"])
    assert "test-only" not in str(result)
    assert requests[-1] != requests[len(answers) - 1]


async def test_reject_unapproved_model():
    binding = target("a", "pdlc", "unapproved")
    async with OpenAISandbox(
        "test-only", transport=httpx.MockTransport(lambda r: pytest.fail("sent"))
    ) as provider:
        with pytest.raises(ValueError, match="model"):
            await compare(binding, edited(binding), fixture_suite("pdlc"), provider=provider)


@pytest.mark.parametrize("model,reason", [(MODEL, "length"), ("other", "stop")])
async def test_invalid_completion_cannot_pass(model, reason):
    def respond(request):
        return httpx.Response(
            200,
            json=dict(
                id="chatcmpl-example",
                model=model,
                choices=[dict(finish_reason=reason, message=dict(content="private"))],
            ),
        )

    async with OpenAISandbox("test-only", transport=httpx.MockTransport(respond)) as provider:
        with pytest.raises(ValueError, match="completion"):
            await provider.complete(
                model=MODEL,
                messages=[dict(role="user", content="sample")],
                max_tokens=256,
                temperature=0.0,
                timeout=10,
            )
        assert not provider.receipts


@pytest.mark.parametrize("fault", ["missing", "wrong_request", "duplicate"])
async def test_unverified_receipts_fail_even_with_valid_answers(fault, monkeypatch):
    binding = target("a", "procurement_ops", MODEL)
    suite = fixture_suite("procurement_ops")
    async with OpenAISandbox(
        "test-only", transport=httpx.MockTransport(lambda r: pytest.fail("sent"))
    ) as provider:

        async def fake(**options):
            import hashlib

            prompt = options["messages"][0]["content"]
            if fault != "missing":
                provider.receipts.append(
                    dict(
                        request_digest="wrong"
                        if fault == "wrong_request"
                        else "sha256:" + hashlib.sha256(prompt.encode()).hexdigest(),
                        completion_digest="duplicate",
                        output_digest="test",
                    )
                )
            return suite.intent_answer

        monkeypatch.setattr(provider, "complete", fake)
        report = await compare(binding, edited(binding), suite, provider=provider)
    for arm in report["arms"][1:]:
        assert not arm["checks_passed"]
        assert "unverified_completion" in [issue["code"] for issue in arm["issues"]]


@pytest.mark.parametrize("pack,limit", [("pdlc", 9), ("procurement_ops", 6)])
def test_workbench_paid_authority(tmp_path, pack, limit):
    from fastapi.testclient import TestClient

    from context_graph.workbench.api import create_app

    settings = target("a", pack, MODEL).settings()
    settings.hyde.enabled = True
    binding = bind("a", settings)
    suite = fixture_suite(pack)
    answers = ([suite.extraction_answer] if pack == "pdlc" else []) + [
        suite.hyde_answer,
        suite.intent_answer,
    ]
    requests = []
    revoke = False

    def respond(request):
        answer = answers[len(requests) % len(answers)]
        requests.append(request)
        if revoke:
            providers.clear()
        return httpx.Response(
            200,
            json=dict(
                id=f"chatcmpl-{len(requests)}",
                model=MODEL,
                choices=[dict(finish_reason="stop", message=dict(content=answer))],
                usage=dict(prompt_tokens=10, completion_tokens=5),
            ),
        )

    providers = {
        ("alice", "a"): lambda: OpenAISandbox("test-only", transport=httpx.MockTransport(respond))
    }
    app = create_app(
        database=tmp_path / "workbench.sqlite",
        operators={"alpha": "alice", "beta": "bob"},
        prompt_grants={"alice": [binding], "bob": [binding]},
        prompt_suites={"a": suite},
        prompt_providers=providers,
    )
    path = "/admin/prompts/a"
    bob = {"Authorization": "Bearer beta"}
    with TestClient(app, headers={"Authorization": "Bearer alpha"}) as api:
        record = api.get(path).json()
        assert record["dataset"]["openai_calls"] == limit
        assert api.get(path, headers=bob).json()["dataset"]["openai_calls"] == 0
        body = dict(base=record["base"], revision=1, dataset=suite.digest)
        api.post(
            path + "/draft",
            json=dict(
                base=record["base"],
                revision=0,
                steps=[dict(step="intent", guidance="Use explicit evidence")],
            ),
        ).raise_for_status()
        paid = dict(body, openai_calls=limit)
        assert api.post(path + "/compare", json=paid, headers=bob).status_code == 403
        assert (
            api.post(path + "/compare", json=dict(body, openai_calls=limit + 1)).status_code == 409
        )
        assert (
            api.post(path + "/compare", json=body).json()["comparison"]["report"]["mode"]
            == "scripted"
        )
        assert not requests
        paid["previous_run"] = api.get(path).json()["comparison"]["id"]
        result = api.post(path + "/compare", json=paid).json()["comparison"]
        assert result["report"]["mode"] == "simulated-openai"
        assert result["report"]["baseline_comparable"] is True
        assert all(a["checks_passed"] for a in result["report"]["arms"])
        assert len(requests) == limit
        assert api.post(path + "/compare", json=paid).status_code == 409
        assert len(requests) == limit
        paid["previous_run"] = result["id"]
        revoke = True
        assert api.post(path + "/compare", json=paid).status_code == 409
        assert len(requests) == limit + 1
        assert api.get(path).json()["comparison"]["status"] == "interrupted"


@pytest.mark.parametrize("pack", ["pdlc", "procurement_ops"])
@pytest.mark.parametrize("failure", ["all", "first-hyde"])
async def test_incomplete_controls_not_comparable(pack, failure):
    settings = target("a", pack, MODEL).settings()
    settings.hyde.enabled = True
    binding = bind("a", settings)
    suite = fixture_suite(pack)
    answers = ([suite.extraction_answer] if pack == "pdlc" else []) + [
        suite.hyde_answer,
        suite.intent_answer,
    ]
    seen = []

    def respond(request):
        index = len(seen)
        seen.append(request)
        if failure == "all" or index == len(answers) - 2:
            return httpx.Response(401, json={"error": {"message": "unavailable"}})
        return httpx.Response(
            200,
            json=dict(
                id=f"chatcmpl-{index}",
                model=MODEL,
                choices=[
                    dict(finish_reason="stop", message=dict(content=answers[index % len(answers)]))
                ],
                usage=dict(prompt_tokens=10, completion_tokens=5),
            ),
        )

    async with OpenAISandbox("test-only", transport=httpx.MockTransport(respond)) as provider:
        if pack == "pdlc" and failure == "all":
            from context_graph.worker.pack_extraction import ModelUnavailableError

            with pytest.raises(ModelUnavailableError):
                await compare(binding, edited(binding), suite, provider=provider)
            assert len(seen) == 1 and not provider.receipts
            return
        report = await compare(binding, edited(binding), suite, provider=provider)
    assert report["baseline_variance"] is None
    assert not report["baseline_comparable"] and not report["output_changes"]
    baseline = report["arms"][0]
    assert baseline["attempted"] == len(answers)
    assert baseline["verified"] == (0 if failure == "all" else len(answers) - 1)
    assert not baseline["checks_passed"]


@pytest.mark.parametrize("pack", ["pdlc", "procurement_ops"])
async def test_provider_rejects_modified_questions_before_dispatch(pack):
    from dataclasses import replace

    binding = target("a", pack, MODEL)
    suite = fixture_suite(pack)
    changed = replace(suite, questions=(replace(suite.questions[0], text="Other question"),))
    calls = []

    def reject(request):
        calls.append(request)
        return httpx.Response(400)

    async with OpenAISandbox("test-only", transport=httpx.MockTransport(reject)) as provider:
        with pytest.raises(ValueError, match="synthetic"):
            await compare(binding, edited(binding), changed, provider=provider)
        assert provider.attempts == 0
    assert not calls
