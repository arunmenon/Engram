"""Control-plane behavior with a simulated durable runner, not live Spanner."""

import asyncio
from types import SimpleNamespace

import httpx
import pytest

from context_graph.workbench.api import create_app
from context_graph.workbench.models import Proposal
from tests.unit.test_workbench import reviewable_incident_fixture, wait_job


@pytest.mark.asyncio
@pytest.mark.parametrize("endpoint", ["journey-run", "sandbox"])
async def test_capacity_auth_and_cancel_remains_running_until_cleanup(
    tmp_path, monkeypatch, endpoint
):
    started = asyncio.Event()
    cleaning = asyncio.Event()
    release = asyncio.Event()
    execution = SimpleNamespace(
        pool=SimpleNamespace(
            status=lambda: {"backend": "spanner", "capacity": 1, "available": 0, "slots": []}
        )
    )

    async def run(*_args, execution: object, progress):
        assert execution is not None
        progress({"backend": "spanner", "phase": "running", "cleanup": "pending"})
        started.set()
        try:
            await asyncio.Event().wait()
        finally:
            progress({"backend": "spanner", "phase": "cleaning", "cleanup": "pending"})
            cleaning.set()
            await release.wait()
            progress({"backend": "spanner", "phase": "released", "cleanup": "verified"})

    monkeypatch.setattr("context_graph.workbench.api.run_journey", run)
    monkeypatch.setattr("context_graph.workbench.api.run_sandbox", run)
    fixture = reviewable_incident_fixture()

    async def author(_content):
        return Proposal.model_validate(fixture["proposal"])

    app = create_app(
        database=tmp_path / "drafts.db",
        operators={"a": "alice", "b": "bob"},
        execution=execution,
        author=author,
    )
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app), base_url="http://test"
    ) as client:
        assert (await client.get("/admin/sandbox-capacity")).status_code == 401
        client.headers["Authorization"] = "Bearer a"
        assert (await client.get("/admin/capabilities")).json()["sandbox"] == "spanner"
        assert (await client.get("/admin/sandbox-capacity")).json()["available"] == 0
        if endpoint == "sandbox":
            draft = (await client.post("/admin/tenants", json=fixture["content"])).json()
            root = f"/admin/tenants/{draft['id']}"
            assert (
                await client.post(root + "/author", json={"revision": draft["revision"]})
            ).status_code == 202
            draft = await wait_job(client, draft["id"])
            review_response = await client.post(
                root + "/review",
                json={
                    "revision": draft["revision"],
                    "accepted_facts": ["incident", "relationship-adoption"],
                    "pack_accepted": True,
                },
            )
            assert review_response.is_success, review_response.text
            draft = review_response.json()
            draft = (
                await client.post(root + "/validate", json={"revision": draft["revision"]})
            ).json()
            assert draft["readiness"]["run"]["ready"]
        else:
            draft = (await client.post("/admin/journeys/implementation")).json()
        root = f"/admin/tenants/{draft['id']}"
        response = await client.post(root + "/" + endpoint, json={"revision": draft["revision"]})
        assert response.status_code == 202
        launch_revision = response.json()["revision"]
        await asyncio.wait_for(started.wait(), 2)
        draft = (await client.get(root)).json()
        assert draft["revision"] > launch_revision
        for unrelated_revision in (launch_revision - 1, draft["revision"] + 1):
            assert (
                await client.post(root + "/cancel", json={"revision": unrelated_revision})
            ).status_code == 409
        assert (
            await client.post(
                root + "/cancel",
                headers={"Authorization": "Bearer b"},
                json={"revision": launch_revision},
            )
        ).status_code == 404
        response = await client.post(root + "/cancel", json={"revision": launch_revision})
        if response.status_code != 200:
            release.set()
            raise AssertionError(f"Same-run cancellation returned {response.status_code}")
        assert response.json()["job"]["status"] == "running"
        assert response.json()["job"]["cancelling"]
        await asyncio.wait_for(cleaning.wait(), 2)
        draft = (await client.get(root)).json()
        assert (
            await client.post(root + "/cancel", json={"revision": draft["revision"]})
        ).status_code == 200
        draft = (await client.get(root)).json()
        assert draft["storage_run"]["phase"] == "cleaning"
        assert (
            await client.post(root + "/" + endpoint, json={"revision": draft["revision"]})
        ).status_code == 409
        release.set()
        for _ in range(100):
            await asyncio.sleep(0.01)
            draft = (await client.get(root)).json()
            if draft["job"]["status"] != "running":
                break
        assert draft["job"]["status"] == "cancelled"
        assert draft["storage_run"]["cleanup"] == "verified"
        assert not draft.get("journey_result")

        assert not draft.get("sandbox")
        terminal_revision = draft["revision"]
        for revision in (launch_revision, terminal_revision):
            assert (
                await client.post(root + "/cancel", json={"revision": revision})
            ).status_code == 409
        assert (await client.get(root)).json()["revision"] == terminal_revision

        started.clear()
        cleaning.clear()
        response = await client.post(root + "/" + endpoint, json={"revision": terminal_revision})
        assert response.status_code == 202, response.text
        await asyncio.wait_for(started.wait(), 2)
        for revision in (launch_revision, terminal_revision):
            assert (
                await client.post(root + "/cancel", json={"revision": revision})
            ).status_code == 409
        assert not cleaning.is_set()
        assert (
            await client.post(root + "/cancel", json={"revision": response.json()["revision"]})
        ).status_code == 200
        draft = await wait_job(client, draft["id"])
        assert draft["job"]["status"] == "cancelled"
        assert draft["storage_run"]["cleanup"] == "verified"
