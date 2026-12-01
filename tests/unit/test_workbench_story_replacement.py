"""A failed story replacement must retain its last candidate and accepted input basis."""

import asyncio
import copy

import httpx
import pytest

from context_graph.workbench.api import create_app
from context_graph.workbench.journey_authoring import JourneyOutline


@pytest.mark.parametrize("phase", ["outline", "generate"])
@pytest.mark.parametrize("failure", ["failed", "cancelled"])
async def test_story_replacement_keeps_candidate_and_origin(tmp_path, monkeypatch, phase, failure):
    entered = asyncio.Event()
    release = asyncio.Event()
    mode = "success"
    counter = 0

    async def propose(model, baseline, brief, outline=None, decisions=""):
        nonlocal counter
        counter += 1
        if mode != "success":
            entered.set()
            if mode == "failed":
                raise RuntimeError("Synthetic story replacement refusal")
            try:
                await release.wait()
            except asyncio.CancelledError:
                # An uncooperative provider returns after cancellation; CAS must fence it.
                await release.wait()
        if outline is None:
            return JourneyOutline(
                title=f"Outline {counter}",
                story=brief["goal"],
                steps=["Replay unchanged reviewed events"],
                sources=["operator-specification"],
            )
        variant = baseline.model_copy(deep=True)
        variant.id = f"variant-{counter}"
        variant.title = f"Variant {counter}"
        variant.expectations_reviewed = False
        return variant

    monkeypatch.setattr("context_graph.workbench.api.propose_journey", propose)
    path = tmp_path / "stories.sqlite3"
    app = create_app(database=path, operators={"token": "operator"}, model_label="fixture")
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app),
        base_url="http://test",
        headers={"Authorization": "Bearer token"},
    ) as client:
        draft = (await client.post("/admin/journeys/implementation")).json()
        root = f"/admin/tenants/{draft['id']}"
        baseline = copy.deepcopy(draft["journey"])
        brief = {
            "goal": "Keep the original reviewed scenario",
            "specification": "Preserve every original expected outcome",
            "provider_allowed": True,
        }

        async def finish():
            for _ in range(200):
                row = (await client.get(root)).json()
                if row.get("job", {}).get("status") != "running":
                    return row
                await asyncio.sleep(0.01)
            pytest.fail("Fixture task did not finish")

        assert (
            await client.post(
                root + "/journey-outline", json={**brief, "revision": draft["revision"]}
            )
        ).status_code == 202
        draft = await finish()
        decisions = "Keep the original events and all reviewed expectations."
        assert (
            await client.post(
                root + "/journey-generate",
                json={
                    "revision": draft["revision"],
                    "decisions": decisions,
                    "outline_reviewed": True,
                },
            )
        ).status_code == 202
        draft = await finish()
        retained = {
            k: copy.deepcopy(draft[k])
            for k in ("journey_brief", "journey_outline", "journey_decisions", "journey_proposal")
        }
        mode = failure
        changed_brief = {**brief, "goal": "A new requested scenario that has not succeeded"}
        body = (
            changed_brief
            if phase == "outline"
            else {
                "decisions": "A new requested correction that has not succeeded",
                "outline_reviewed": True,
            }
        )
        started = await client.post(
            root + f"/journey-{phase}", json={**body, "revision": draft["revision"]}
        )
        assert started.status_code == 202, started.text
        await asyncio.wait_for(entered.wait(), timeout=2)
        if failure == "cancelled":
            running = (await client.get(root)).json()
            assert (
                await client.post(root + "/cancel", json={"revision": running["revision"]})
            ).status_code == 200
            release.set()
            await asyncio.sleep(0.05)
        draft = await finish()
        assert draft["job"]["status"] == failure
        assert {k: draft.get(k) for k in retained} == retained
        assert draft["journey"] == baseline
        assert draft["journey_request"]["kind"] == phase
        # Process reload retains both the last usable candidate and attempted inputs.
        reload_app = create_app(
            database=path, operators={"token": "operator"}, model_label="fixture"
        )
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(reload_app),
            base_url="http://test",
            headers={"Authorization": "Bearer token"},
        ) as reader:
            reloaded = (await reader.get(root)).json()
            assert {k: reloaded.get(k) for k in retained} == retained
            assert reloaded["journey_request"] == draft["journey_request"]
        # Saving the retained candidate records its original basis, never the failed new brief.
        accepted = await client.post(
            root + "/journey-accept",
            json={
                "revision": draft["revision"],
                "accepted_checks": [c["id"] for c in retained["journey_proposal"]["checks"]],
            },
        )
        assert accepted.status_code == 201, accepted.text
        assert accepted.json()["journey_origin"]["brief"] == retained["journey_brief"]
        assert accepted.json()["journey_origin"]["decisions"] == retained["journey_decisions"]
        mode = "success"
        assert (
            await client.post(
                root + f"/journey-{phase}", json={**body, "revision": draft["revision"]}
            )
        ).status_code == 202
        updated = await finish()
        assert updated["job"]["status"] == "completed"
        assert not updated.get("journey_request")
        assert updated["journey"] == baseline
        if phase == "outline":
            assert updated["journey_brief"] == changed_brief
            assert updated["journey_outline"] != retained["journey_outline"]
            assert not updated.get("journey_proposal")
        else:
            assert updated["journey_proposal"] != retained["journey_proposal"]
            assert updated["journey_decisions"] == body["decisions"]
