"""Approved handoff is separate from draft preview and refuses stale or altered packages (#104)."""

from __future__ import annotations

import copy
import json

import httpx
import pytest

from context_graph.workbench import handoff
from context_graph.workbench.api import create_app
from context_graph.workbench.models import Proposal
from tests.unit.test_workbench import reviewable_incident_fixture, wait_job


async def _client(tmp_path, monkeypatch, engine="engine-one"):
    fixture = reviewable_incident_fixture()

    async def author(content):
        return Proposal.model_validate(fixture["proposal"])

    monkeypatch.setattr("context_graph.workbench.api.engine_revision", lambda: engine)
    app = create_app(database=tmp_path / "drafts.db", operators={"a": "alice"}, author=author)
    client = httpx.AsyncClient(
        transport=httpx.ASGITransport(app),
        base_url="http://test",
        headers={"Authorization": "Bearer a"},
    )
    return client, fixture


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


def test_build_refuses_a_stored_record_altered_under_its_approval():
    record = {
        "id": "d1",
        "content": {"name": "x"},
        "proposal": {"pack": {"pack": {"name": "p", "version": "1.0.0"}}},
        "validation": {"engine_revision": "e"},
        "sandbox": {"engine_revision": "e", "passed": True},
    }
    record["approval"] = {
        "digest": handoff.approval_digest(record),
        "operator": "alice",
        "revision": 3,
    }
    record["proposal"]["pack"]["pack"]["version"] = "9.9.9"
    with pytest.raises(handoff.HandoffError, match="changed after it was approved"):
        handoff.build(record, "e")
    record["proposal"]["pack"]["pack"]["version"] = "1.0.0"
    with pytest.raises(handoff.HandoffError, match="different engine build"):
        handoff.build(record, "other")


def test_command_line_verify_reports_refusal(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(handoff, "engine_revision", lambda: "e")
    path = tmp_path / "handoff.json"
    path.write_text(json.dumps({"kind": "draft-preview", "pack_yaml": "pack: {}"}))
    assert handoff.main(["verify", str(path)]) == 1
    assert "REFUSED: Not an approved pack handoff" in capsys.readouterr().out
    path.write_text("not json")
    assert handoff.main(["verify", str(path)]) == 1
