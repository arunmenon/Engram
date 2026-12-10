"""Approved handoff is separate from draft preview and refuses stale or altered packages (#104)."""

from __future__ import annotations

import copy
import json

import httpx
import pytest

from context_graph.workbench import handoff
from context_graph.workbench.api import create_app
from context_graph.workbench.engine import digest
from context_graph.workbench.models import Proposal
from tests.unit.test_workbench import reviewable_incident_fixture, wait_job


def _app(tmp_path, monkeypatch, fixture, engine="engine-one"):
    async def author(content):
        return Proposal.model_validate(fixture["proposal"])

    monkeypatch.setattr("context_graph.workbench.api.engine_revision", lambda: engine)
    return create_app(
        database=tmp_path / "drafts.db", operators={"a": "alice", "b": "bob"}, author=author
    )


def _http(app, token="a"):
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    return httpx.AsyncClient(
        transport=httpx.ASGITransport(app), base_url="http://test", headers=headers
    )


async def _client(tmp_path, monkeypatch, engine="engine-one"):
    fixture = reviewable_incident_fixture()
    return _http(_app(tmp_path, monkeypatch, fixture, engine)), fixture


async def _tested_draft(client, fixture):
    """Author, review, validate and run the examples; stop before approval."""
    draft = (await client.post("/admin/tenants", json=fixture["content"])).json()
    root = f"/admin/tenants/{draft['id']}"
    await client.post(root + "/author", json={"revision": draft["revision"]})
    draft = await wait_job(client, draft["id"])
    draft = (
        await client.post(
            root + "/review",
            json={
                "revision": draft["revision"],
                "accepted_facts": ["incident", "relationship-adoption"],
                "pack_accepted": True,
            },
        )
    ).json()
    draft = (await client.post(root + "/validate", json={"revision": draft["revision"]})).json()
    await client.post(root + "/sandbox", json={"revision": draft["revision"]})
    draft = await wait_job(client, draft["id"])
    assert draft["readiness"]["approve"]["ready"], draft["readiness"]
    return root, draft


@pytest.mark.asyncio
async def test_preview_stays_available_and_is_not_a_handoff(tmp_path, monkeypatch):
    client, fixture = await _client(tmp_path, monkeypatch)
    async with client:
        root, draft = await _tested_draft(client, fixture)
        preview = (await client.get(root + "/export")).json()
        assert preview["kind"] == "draft-preview" and preview["approved_handoff"] is False
        assert preview["pack_yaml"] and preview["record"]["approval"] is None
        refused = await client.get(root + "/handoff")
        assert refused.status_code == 409 and "not approved" in refused.json()["detail"]
        # A preview offered as a handoff is refused by both checks.
        assert handoff.check_package(preview)
        verdict = (await client.post(root + "/handoff/verify", json=preview)).json()
        assert verdict["verified"] is False


@pytest.mark.asyncio
async def test_approved_handoff_verifies_and_refuses_tampering(tmp_path, monkeypatch):
    client, fixture = await _client(tmp_path, monkeypatch)
    async with client:
        root, draft = await _tested_draft(client, fixture)
        draft = (await client.post(root + "/approve", json={"revision": draft["revision"]})).json()
        response = await client.get(root + "/handoff")
        assert response.status_code == 200, response.text
        package = response.json()
        assert package["kind"] == handoff.KIND
        assert package["approved_by"] == "alice"
        assert package["approval_digest"] == draft["approval"]["digest"]
        assert package["engine_revision"] == "engine-one"
        assert package["activation"] == "not_requested"
        assert "INC-1042" in package["eval_yaml"]
        assert package["version"] == 2
        assert package["roots"] == draft["content"]["roots"]
        assert package["existing_packs"] == draft["content"]["existing_packs"]
        assert package["trusted_ids"] == draft["content"]["trusted_ids"]
        assert package["bundle_digest"] == draft["validation"]["bundle_digest"]
        assert package["input_digest"] == digest(draft["content"])
        assert package["sandbox_backend"] == "isolated-memory"
        assert handoff.check_package(package, "engine-one") == []
        assert (await client.post(root + "/handoff/verify", json=package)).json() == {
            "verified": True,
            "problems": [],
        }
        # The preview remains available after approval and is still labelled a preview.
        assert (await client.get(root + "/export")).json()["kind"] == "draft-preview"

        edited = copy.deepcopy(package)
        edited["pack_yaml"] += "\n# extra rule\n"
        assert "pack_yaml does not match its recorded digest" in handoff.check_package(edited)
        assert not (await client.post(root + "/handoff/verify", json=edited)).json()["verified"]

        # Recomputing every digest makes a forged file self-consistent; only the
        # issuing workbench can refuse it.
        forged = {k: v for k, v in edited.items() if k != "handoff_digest"}
        forged["pack_sha256"] = handoff._sha256(forged["pack_yaml"])
        forged["handoff_digest"] = handoff._seal(forged)
        assert handoff.check_package(forged, "engine-one") == []
        verdict = (await client.post(root + "/handoff/verify", json=forged)).json()
        assert verdict == {
            "verified": False,
            "problems": ["The package does not match the currently approved draft"],
        }

        saved = tmp_path / "handoff.json"
        saved.write_text(json.dumps(package))
        monkeypatch.setattr(handoff, "engine_revision", lambda: "engine-one")
        assert handoff.main(["verify", str(saved)]) == 0

        assert handoff.check_package(package, "engine-two") == [
            "The package was approved on a different engine build"
        ]


@pytest.mark.asyncio
async def test_handoff_stops_when_the_draft_changes_after_approval(tmp_path, monkeypatch):
    client, fixture = await _client(tmp_path, monkeypatch)
    async with client:
        root, draft = await _tested_draft(client, fixture)
        draft = (await client.post(root + "/approve", json={"revision": draft["revision"]})).json()
        package = (await client.get(root + "/handoff")).json()
        content = copy.deepcopy(draft["content"])
        content["scope"] += " Exclude billing."
        draft = (
            await client.put(root, json={"revision": draft["revision"], "content": content})
        ).json()
        assert draft["approval"] is None
        assert (await client.get(root + "/handoff")).status_code == 409
        verdict = (await client.post(root + "/handoff/verify", json=package)).json()
        assert verdict == {"verified": False, "problems": ["This draft is not approved"]}
        # The earlier file is still internally consistent, which is why the
        # workbench check exists.
        assert handoff.check_package(package, "engine-one") == []


def _approved_record(content=None):
    content = content or reviewable_incident_fixture()["content"]
    record = {
        "id": "d1",
        "content": content,
        "proposal": {"pack": {"pack": {"name": "p", "version": "1.0.0"}}},
        "validation": {
            "passed": True,
            "engine_revision": "e",
            "input_digest": digest(content),
            "bundle_digest": "bundle-1",
        },
        "sandbox": {
            "passed": True,
            "engine_revision": "e",
            "input_digest": digest(content),
            "backend": "spanner",
        },
    }
    record["approval"] = {
        "digest": handoff.approval_digest(record),
        "operator": "alice",
        "revision": 3,
    }
    return record


def _reapprove(record):
    record["approval"]["digest"] = handoff.approval_digest(record)
    return record


def test_build_refuses_a_stored_record_altered_under_its_approval():
    record = _approved_record()
    package = handoff.build(record, "e")
    assert handoff.check_package(package, "e") == []
    assert package["sandbox_backend"] == "spanner" and package["bundle_digest"] == "bundle-1"

    record["proposal"]["pack"]["pack"]["version"] = "9.9.9"
    with pytest.raises(handoff.HandoffError, match="changed after it was approved"):
        handoff.build(record, "e")
    record["proposal"]["pack"]["pack"]["version"] = "1.0.0"
    with pytest.raises(handoff.HandoffError, match="different engine build"):
        handoff.build(record, "other")


def test_build_refuses_failed_validation_and_results_for_other_inputs():
    failed = _approved_record()
    failed["validation"]["passed"] = False
    with pytest.raises(handoff.HandoffError, match="did not pass validation"):
        handoff.build(_reapprove(failed), "e")

    for stage in ("validation", "sandbox"):
        stale = _approved_record()
        stale[stage]["input_digest"] = "digest-of-earlier-inputs"
        with pytest.raises(
            handoff.HandoffError, match=f"{stage} result was produced for different"
        ):
            handoff.build(_reapprove(stale), "e")

    without_inputs = _approved_record()
    without_inputs["content"] = None
    with pytest.raises(handoff.HandoffError, match="no inputs"):
        handoff.build(_reapprove(without_inputs), "e")

    invalid_inputs = _approved_record()
    invalid_inputs["content"] = {"name": "x"}
    for stage in ("validation", "sandbox"):
        invalid_inputs[stage]["input_digest"] = digest(invalid_inputs["content"])
    with pytest.raises(handoff.HandoffError, match="inputs are not valid"):
        handoff.build(_reapprove(invalid_inputs), "e")


def test_package_names_the_composition_it_was_approved_with():
    content = reviewable_incident_fixture()["content"]
    content.update(roots=["memory"], existing_packs=["pdlc"])
    package = handoff.build(_approved_record(content), "e")
    assert package["roots"] == ["memory"]
    assert package["existing_packs"] == ["pdlc"]
    assert package["trusted_ids"] == content["trusted_ids"]
    assert handoff.check_package(package, "e") == []


def _reseal(package):
    body = {key: value for key, value in package.items() if key != "handoff_digest"}
    return {**body, "handoff_digest": handoff._seal(body)}


def test_check_package_refuses_incomplete_or_mistyped_packages_without_raising():
    package = handoff.build(_approved_record(), "e")

    minimal = {
        key: package[key]
        for key in ("kind", "version", "engine_revision", "pack_yaml", "pack_sha256")
    }
    minimal.update(eval_yaml=package["eval_yaml"], eval_sha256=package["eval_sha256"])
    problems = handoff.check_package(_reseal(minimal), "e")
    assert problems and problems[0].startswith("Missing fields: activation, approval_digest")

    activated = _reseal({**package, "activation": "active"})
    assert "activation must be not_requested" in handoff.check_package(activated, "e")[0]

    assert handoff.check_package(_reseal({**package, "version": True}), "e") == [
        "Unsupported handoff version"
    ]
    assert handoff.check_package(_reseal({**package, "approved_revision": 0}), "e") == [
        "approved_revision must be a positive integer"
    ]
    assert handoff.check_package(_reseal({**package, "trusted_ids": "pagerduty"}), "e") == [
        "trusted_ids must be a list of strings"
    ]
    unexpected = {**package, "extra": object()}
    assert handoff.check_package(unexpected, "e") == ["Unexpected fields: extra"]
    not_serialisable = {**package, "draft_id": object()}
    assert handoff.check_package(not_serialisable, "e") == ["draft_id must be a non-empty string"]


def test_command_line_verify_refuses_an_incomplete_sealed_file(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(handoff, "engine_revision", lambda: "e")
    package = handoff.build(_approved_record(), "e")
    incomplete = _reseal({k: v for k, v in package.items() if k != "pack_name"})
    path = tmp_path / "handoff.json"
    path.write_text(json.dumps(incomplete), encoding="utf-8")
    assert handoff.main(["verify", str(path)]) == 1
    assert "REFUSED: Missing fields: pack_name" in capsys.readouterr().out


@pytest.mark.asyncio
async def test_handoff_routes_require_the_owning_operator(tmp_path, monkeypatch):
    fixture = reviewable_incident_fixture()
    app = _app(tmp_path, monkeypatch, fixture)
    async with _http(app) as alice, _http(app, "b") as bob, _http(app, None) as anonymous:
        root, draft = await _tested_draft(alice, fixture)
        await alice.post(root + "/approve", json={"revision": draft["revision"]})
        package = (await alice.get(root + "/handoff")).json()
        assert (await anonymous.get(root + "/handoff")).status_code == 401
        assert (await anonymous.post(root + "/handoff/verify", json=package)).status_code == 401
        assert (await bob.get(root + "/handoff")).status_code == 404
        assert (await bob.post(root + "/handoff/verify", json=package)).status_code == 404


@pytest.mark.asyncio
async def test_handoff_refuses_after_the_engine_build_changes(tmp_path, monkeypatch):
    fixture = reviewable_incident_fixture()
    async with _http(_app(tmp_path, monkeypatch, fixture, "engine-one")) as client:
        root, draft = await _tested_draft(client, fixture)
        await client.post(root + "/approve", json={"revision": draft["revision"]})
        package = (await client.get(root + "/handoff")).json()
    # The same drafts served by a restarted workbench on another engine build.
    async with _http(_app(tmp_path, monkeypatch, fixture, "engine-two")) as client:
        refused = await client.get(root + "/handoff")
        assert refused.status_code == 409 and "different engine build" in refused.json()["detail"]
        verdict = (await client.post(root + "/handoff/verify", json=package)).json()
        assert verdict["verified"] is False
        assert "The package was approved on a different engine build" in verdict["problems"]


@pytest.mark.asyncio
async def test_verify_refuses_another_drafts_package_and_a_superseded_approval(
    tmp_path, monkeypatch
):
    client, fixture = await _client(tmp_path, monkeypatch)
    async with client:
        first_root, first = await _tested_draft(client, fixture)
        second_root, second = await _tested_draft(client, fixture)
        for root, draft in ((first_root, first), (second_root, second)):
            await client.post(root + "/approve", json={"revision": draft["revision"]})
        first_package = (await client.get(first_root + "/handoff")).json()
        verdict = (await client.post(second_root + "/handoff/verify", json=first_package)).json()
        assert verdict == {
            "verified": False,
            "problems": ["The package does not match the currently approved draft"],
        }

        # Validate, test and approve the first draft again: the earlier package is superseded.
        draft = (await client.get(first_root)).json()
        draft = (
            await client.post(first_root + "/validate", json={"revision": draft["revision"]})
        ).json()
        await client.post(first_root + "/sandbox", json={"revision": draft["revision"]})
        draft = await wait_job(client, draft["id"])
        await client.post(first_root + "/approve", json={"revision": draft["revision"]})
        current = (await client.get(first_root + "/handoff")).json()
        assert current["approved_revision"] > first_package["approved_revision"]
        verdict = (await client.post(first_root + "/handoff/verify", json=first_package)).json()
        assert verdict == {
            "verified": False,
            "problems": ["The package does not match the currently approved draft"],
        }


def test_command_line_verify_reports_refusal(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(handoff, "engine_revision", lambda: "e")
    path = tmp_path / "handoff.json"
    path.write_text(json.dumps({"kind": "draft-preview", "pack_yaml": "pack: {}"}))
    assert handoff.main(["verify", str(path)]) == 1
    assert "REFUSED: Not an approved pack handoff" in capsys.readouterr().out
    path.write_text("not json")
    assert handoff.main(["verify", str(path)]) == 1
