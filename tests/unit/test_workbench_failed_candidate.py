"""Engine-invalid agent repairs must not replace the current usable saved pack."""

import asyncio
import copy
import json
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest

from context_graph.workbench.api import create_app
from context_graph.workbench.authoring import ModelAuthor
from context_graph.workbench.engine import digest, engine_revision, validate
from context_graph.workbench.models import Content
from context_graph.workbench.store import Store

FIXTURE = Path(__file__).parents[1] / "fixtures/workbench/incident.json"


def inputs():
    data = json.loads(FIXTURE.read_text())
    data["content"]["decisions"]["relationship"] = "An Incident affects its referenced Service."
    data["proposal"]["facts"].append(
        {
            "id": "relationship",
            "concept": "Explicit operator adoption",
            "explanation": "Synthetic control adopts the existing relationship.",
            "basis": "operator",
            "decision_ids": ["relationship"],
            "pack_paths": ["/types/edges/AFFECTS"],
            "citations": [],
        }
    )
    return data


async def finished(client, root):
    for _ in range(200):
        row = (await client.get(root)).json()
        if row.get("job", {}).get("status") != "running":
            return row
        await asyncio.sleep(0.01)
    pytest.fail("Fixture author did not finish")


@pytest.mark.asyncio
@pytest.mark.parametrize("cycles", [1, 2])
async def test_three_invalid_repair_replies_preserve_current_pack_and_failed_attempt(
    tmp_path, monkeypatch, cycles
):
    data = inputs()
    good = copy.deepcopy(data["proposal"])
    bad = copy.deepcopy(good)
    bad["pack"]["types"]["nodes"]["Incident"]["properties"]["severity"] = "number"
    calls = []
    response = bad

    async def completion(**kwargs):
        calls.append(kwargs)
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content=json.dumps(response)))]
        )

    monkeypatch.setattr("litellm.acompletion", completion)
    path = tmp_path / "drafts.sqlite3"
    store = Store(path)
    record = store.create("alice", data["content"])
    checks = validate(Content.model_validate(data["content"]), good["pack"])
    assert checks["passed"]
    checks.update(engine_revision=engine_revision(), input_digest=digest(data["content"]))
    record.update(
        proposal=good,
        validation=checks,
        review={"pack_accepted": True, "accepted_facts": [f["id"] for f in good["facts"]]},
    )
    record = store.put("alice", record, record["revision"], "valid-prior-control")
    persisted = store.get("alice", record["id"])
    checks = copy.deepcopy(persisted["validation"])
    good = copy.deepcopy(persisted["proposal"])
    app = create_app(database=path, operators={"test": "alice"}, author=ModelAuthor("fixture-only"))
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app),
        base_url="http://test",
        headers={"Authorization": "Bearer test"},
    ) as client:
        root = "/admin/tenants/" + record["id"]
        for cycle in range(cycles):
            started = await client.post(root + "/author", json={"revision": record["revision"]})
            assert started.status_code == 202
            record = await finished(client, root)
            assert len(calls) == 3 * (cycle + 1)
            assert record["proposal"]["pack"] == good["pack"]
            assert record["proposal"] == good
            assert record["validation"] == checks
            assert record["review"]["pack_accepted"]
            assert record["job"]["status"] == "failed"
            rejected = record["failed_author_candidate"]
            assert rejected["proposal"]["pack"] == bad["pack"]
            assert not rejected["validation"]["passed"]
            assert rejected["revision"] == record["revision"]
            assert store.get("alice", record["id"])["proposal"] == good
            exported = (await client.get(root + "/export")).json()
            assert exported["record"]["proposal"] == good
        # A process/new API instance reads the retained working pack and failed attempt.
        reloaded = create_app(database=path, operators={"test": "alice"})
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(reloaded),
            base_url="http://test",
            headers={"Authorization": "Bearer test"},
        ) as reader:
            shown = (await reader.get(root)).json()
            assert (
                shown["proposal"] == good
                and shown["failed_author_candidate"] == record["failed_author_candidate"]
            )
        # Successful replacement still uses the normal review path and clears the old rejection.
        response = copy.deepcopy(good)
        response["summary"] = "A successful fixture replacement for review."
        response["pack"]["types"]["nodes"]["Incident"]["properties"]["note"] = "string"
        assert (
            await client.post(root + "/author", json={"revision": record["revision"]})
        ).status_code == 202
        replaced = await finished(client, root)
        assert replaced["job"]["status"] == "completed"
        assert replaced["proposal"]["pack"] == response["pack"]
        assert replaced["review"] is None and replaced["approval"] is None
        assert not replaced.get("failed_author_candidate")
