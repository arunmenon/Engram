"""Saved/imported relationship traceability at the real API and durable-store seam."""

import copy
import json
from pathlib import Path

import httpx
import pytest

from context_graph.workbench.api import create_app
from context_graph.workbench.store import Store

FIXTURE = Path(__file__).parents[1] / "fixtures/workbench/incident.json"


def seed(tmp_path, support=None, *, legacy_accepted=False):
    fixture = json.loads(FIXTURE.read_text())
    if support:
        fact = {
            "id": "relationship",
            "concept": "Incident affects service",
            "explanation": "Synthetic relationship specification for this positive control.",
            "pack_paths": ["/types/edges/AFFECTS"],
        }
        statement = "An Incident affects the Service identified by its service reference."
        if support == "source":
            fixture["content"]["sources"].append(
                {
                    "id": "relationship-spec",
                    "name": "Synthetic relationship specification",
                    "kind": "specification",
                    "text": statement,
                }
            )
            fact.update(
                basis="source", citations=[{"source_id": "relationship-spec", "quote": statement}]
            )
        else:
            fact.update(basis="operator", citations=[])
            if support == "decision":
                fixture["content"]["decisions"]["relationship"] = statement
                fact["decision_ids"] = ["relationship"]
            else:
                fixture["content"]["instruction"] = statement
                fact["instruction_quote"] = statement
        fixture["proposal"]["facts"].append(fact)
    path = tmp_path / "drafts.sqlite3"
    store = Store(path)
    record = store.create("alice", fixture["content"])
    record.update(proposal=fixture["proposal"], validation={"passed": True})
    if legacy_accepted:
        record["review"] = {"pack_accepted": True, "accepted_facts": ["incident"]}
    record = store.put("alice", record, record["revision"], "saved-imported-control")
    app = create_app(database=path, operators={"test": "alice"})
    return store, record, app


def review(record):
    return {
        "revision": record["revision"],
        "pack_accepted": True,
        "accepted_facts": [f["id"] for f in record["proposal"]["facts"]],
    }


@pytest.mark.asyncio
async def test_missing_relationship_support_cannot_be_accepted_or_mutate_saved_pack(tmp_path):
    store, record, app = seed(tmp_path)
    before = copy.deepcopy(record)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app),
        base_url="http://test",
        headers={"Authorization": "Bearer test"},
    ) as client:
        root = "/admin/tenants/" + record["id"]
        result = await client.post(root + "/review", json=review(record))
        assert result.status_code == 409
        shown = (await client.get(root)).json()
        assert not shown["proposal_evidence"]["ready"]
        assert "AFFECTS" in " ".join(shown["proposal_evidence"]["problems"])
    assert store.get("alice", record["id"]) == before


@pytest.mark.asyncio
@pytest.mark.parametrize("support", ["source", "decision", "instruction"])
async def test_explicit_traceable_source_or_operator_support_can_be_accepted(tmp_path, support):
    store, record, app = seed(tmp_path, support)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app),
        base_url="http://test",
        headers={"Authorization": "Bearer test"},
    ) as client:
        root = "/admin/tenants/" + record["id"]
        shown = (await client.get(root)).json()
        assert shown["proposal_evidence"]["ready"]
        response = await client.post(root + "/review", json=review(record))
        assert response.status_code == 200, response.text
        assert response.json()["review"]["pack_accepted"]
        assert store.get("alice", record["id"])["proposal"] == record["proposal"]


@pytest.mark.asyncio
async def test_literal_quote_mismatch_and_unreviewed_support_cannot_satisfy_gate(tmp_path):
    store, record, app = seed(tmp_path, "source")
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app),
        base_url="http://test",
        headers={"Authorization": "Bearer test"},
    ) as client:
        root = "/admin/tenants/" + record["id"]
        body = review(record)
        body["accepted_facts"] = ["incident"]
        assert (await client.post(root + "/review", json=body)).status_code == 409
        record["proposal"]["facts"][-1]["citations"][0]["quote"] = (
            "An unrelated assertion that is not in the supplied source."
        )
        record = store.put("alice", record, record["revision"], "invalid-imported-quote")
        assert (await client.post(root + "/review", json=review(record))).status_code == 409
        assert not (await client.get(root)).json()["proposal_evidence"]["ready"]


@pytest.mark.asyncio
async def test_unresolved_draft_can_be_retained_but_legacy_acceptance_is_not_run_permission(
    tmp_path,
):
    store, record, app = seed(tmp_path, legacy_accepted=True)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app),
        base_url="http://test",
        headers={"Authorization": "Bearer test"},
    ) as client:
        root = "/admin/tenants/" + record["id"]
        shown = (await client.get(root)).json()
        assert "relationship" in " ".join(shown["readiness"]["run"]["missing"]).lower()
        assert not shown["proposal_evidence"]["ready"]
        body = review(record)
        body["pack_accepted"] = False
        result = await client.post(root + "/review", json=body)
        assert result.status_code == 200
        assert store.get("alice", record["id"])["proposal"] == record["proposal"]


@pytest.mark.asyncio
async def test_workflow_positive_control_requires_its_separate_operator_adoption(tmp_path):
    from tests.unit.test_workbench import reviewable_incident_fixture

    fixture = reviewable_incident_fixture()
    original = json.loads(FIXTURE.read_text())["proposal"]["facts"][0]
    assert fixture["proposal"]["facts"][0] == original
    path = tmp_path / "positive-control.sqlite3"
    store = Store(path)
    record = store.create("alice", fixture["content"])
    record.update(proposal=fixture["proposal"], validation={"passed": True})
    record = store.put("alice", record, record["revision"], "explicit-operator-positive-control")
    app = create_app(database=path, operators={"test": "alice"})
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app),
        base_url="http://test",
        headers={"Authorization": "Bearer test"},
    ) as client:
        root = "/admin/tenants/" + record["id"]
        body = review(record)
        body["accepted_facts"] = ["incident"]
        assert (await client.post(root + "/review", json=body)).status_code == 409
        assert (await client.post(root + "/review", json=review(record))).status_code == 200
