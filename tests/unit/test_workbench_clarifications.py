"""Operator decisions across real API revisions, with only the provider scripted."""

import asyncio
import json
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest
import pytest_asyncio

from context_graph.workbench.api import create_app
from context_graph.workbench.authoring import ModelAuthor

FIXTURE = Path(__file__).parents[1] / "fixtures/workbench/incident.json"
INCIDENT = "Which service does an incident affect?"
DEAL = "Which account owns the deal?"


def ask(key, question, **extra):
    return dict(id=key, question=question, effect="Determines the related record.", **extra)


class Operator:
    def __init__(self, database, monkeypatch):
        self.database = database
        self.inputs = []
        self.reply = None

        async def respond(**kwargs):
            self.inputs.append(json.loads(kwargs["messages"][1]["content"]))
            message = SimpleNamespace(content=json.dumps(self.reply))
            return SimpleNamespace(choices=[SimpleNamespace(message=message)])

        monkeypatch.setattr("litellm.acompletion", respond)

    async def open(self, question):
        app = create_app(
            database=self.database, operators={"a": "alice"}, author=ModelAuthor("test")
        )
        self.client = httpx.AsyncClient(
            transport=httpx.ASGITransport(app),
            base_url="http://test",
            headers={"Authorization": "Bearer a"},
        )
        if question is None:
            self.draft = (await self.client.get(self.root)).raise_for_status().json()
            return
        content = json.loads(FIXTURE.read_text())["content"]
        if question == DEAL:
            content.update(
                scope="Sales deals and account ownership",
                existing_packs=["crm"],
                sources=[
                    dict(
                        id="sales",
                        name="Sales",
                        kind="specification",
                        text="Deals have account owners.",
                    )
                ],
                decisions={},
                questions=[],
                expected_nodes=[],
            )
        self.draft = (
            (await self.client.post("/admin/tenants", json=content)).raise_for_status().json()
        )
        self.root = "/admin/tenants/" + self.draft["id"]
        await self.author(ask("link", question))

    async def save(self, **updates):
        self.draft = (
            (
                await self.client.put(
                    self.root,
                    json=dict(
                        revision=self.draft["revision"],
                        content={**self.draft["content"], **updates},
                    ),
                )
            )
            .raise_for_status()
            .json()
        )

    async def answer(self, value="Yes", key="link"):
        await self.save(decisions={**self.draft["content"]["decisions"], key: value})

    async def author(self, *questions, raw=None):
        # When combined with #201, an upload requires fresh operator consent.
        if not self.draft["content"]["redaction_confirmed"]:
            await self.save(redaction_confirmed=True)
        fact = json.loads(FIXTURE.read_text())["proposal"]["facts"][0]
        if self.draft["content"]["existing_packs"]:
            fact.update(
                concept="Deal",
                id="deal",
                explanation="Deal ownership",
                citations=[dict(source_id="sales", quote="Deals have account owners.")],
            )
        self.reply = raw or dict(
            facts=[fact], summary="Review the proposed mapping.", decisions=list(questions)
        )
        (
            await self.client.post(
                self.root + "/author", json=dict(revision=self.draft["revision"])
            )
        ).raise_for_status()
        for _ in range(200):
            self.draft = (await self.client.get(self.root)).raise_for_status().json()
            if self.draft["job"]["status"] != "running":
                break
            await asyncio.sleep(0.01)
        assert self.draft["job"]["status"] == "completed", self.draft["job"]
        return self.draft["proposal"]["decisions"]


@pytest_asyncio.fixture
async def operator(tmp_path, monkeypatch):
    user = Operator(tmp_path / "draft.db", monkeypatch)
    yield user
    await user.client.aclose()


@pytest.mark.asyncio
@pytest.mark.parametrize("question", [INCIDENT, DEAL])
async def test_short_answer_keeps_its_question_after_revision_restart_and_upload(
    operator, question
):
    await operator.open(question)
    await operator.answer()
    await operator.author()
    await operator.client.aclose()
    await operator.open(None)
    await operator.save(
        sources=[
            *operator.draft["content"]["sources"],
            dict(id="tz", name="Time", kind="specification", text="Display dates in UTC."),
        ]
    )
    await operator.author()
    request = operator.inputs[-1]
    assert request["inputs"]["decisions"]["link"] == "Yes"
    assert question in json.dumps(request)
    assert (
        request["previous_review_and_engine_feedback"]["resolved_decisions"]["link"]["revision"] > 0
    )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "question,repeat,distinct",
    [
        (
            INCIDENT,
            "What service is linked to the incident?",
            "Which team does an incident affect?",
        ),
        (DEAL, "Which account owns this deal?", "Which account owns the contact?"),
    ],
)
async def test_rewording_is_not_a_new_choice_but_reused_id_can_be(
    operator, question, repeat, distinct
):
    await operator.open(question)
    await operator.answer()
    await operator.author()
    choices = await operator.author(ask("retry", repeat), ask("link", distinct))
    assert [d["question"] for d in choices] == [distinct]
    assert choices[0]["id"] not in operator.draft["content"]["decisions"]
    assert "Resolve: " + distinct in operator.draft["readiness"]["run"]["missing"]
    assert operator.draft["clarifications"]["repeats"] == 1
    assert operator.draft["clarifications"]["rounds"] == 3


@pytest.mark.asyncio
async def test_host_fallback_stops_when_answer_does_not_repair_intent(operator):
    await operator.open(INCIDENT)
    raw = json.loads(FIXTURE.read_text())["proposal"]
    pack = raw["pack"]
    pack["types"]["edges"] = {}
    pack["projection"][0].pop("edges")
    pack.pop("retrieval")
    [decision] = await operator.author(raw=raw)
    assert not raw["decisions"]
    await operator.answer("The incident affects the service named by account.", decision["id"])
    assert await operator.author(raw=raw) == []
    assert operator.draft["proposal"]["pack"] is None
    assert not operator.draft["readiness"]["run"]["ready"]
    assert "incident" in operator.draft["clarifications"]["blocker"].lower()
    await operator.save()
    response = await operator.client.post(
        operator.root + "/author", json={"revision": operator.draft["revision"]}
    )
    assert response.status_code == 409
    assert len(operator.inputs) == 3
    await operator.save(instruction="I have changed the scope. Defer the incident question.")
    await operator.author()
    assert not operator.draft["clarifications"].get("blocker")


@pytest.mark.asyncio
@pytest.mark.parametrize("question", [INCIDENT, DEAL])
async def test_contradictory_document_reopens_one_choice_once(operator, question):
    await operator.open(question)
    await operator.answer("Always use the originating account.")
    await operator.author()
    text = "Use the billing account instead of the originating account."
    doc = dict(id="policy", name="Policy change", kind="specification", text=text)
    await operator.save(sources=[*operator.draft["content"]["sources"], doc])
    conflict = dict(source_id="policy", quote=text)
    [choice] = await operator.author(
        ask("retry", question, conflict=conflict), ask("more", question, conflict=conflict)
    )
    assert choice["conflict"] == conflict
    assert choice["id"] != "link"
    assert "originating account" in choice["effect"]
    await operator.answer("Use billing.", choice["id"])
    assert await operator.author(ask("more", question, conflict=conflict)) == []
    assert operator.inputs[-1]["inputs"]["decisions"][choice["id"]] == "Use billing."


@pytest.mark.asyncio
async def test_removed_source_cannot_return_in_later_prompt(operator):
    await operator.open(INCIDENT)
    await operator.answer()
    await operator.author()
    await operator.save(
        sources=[s for s in operator.draft["content"]["sources"] if s["id"] != "schema"]
    )
    await operator.author()
    assert INCIDENT not in json.dumps(operator.inputs[-1])


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "entity,target,left,right",
    [("payment", "customer", "P17", "C42"), ("deal", "account", "D12", "A3")],
)
async def test_link_suggestion_is_cited_and_not_silently_accepted(
    operator, entity, target, left, right
):
    await operator.open(DEAL)
    event = {
        "event_type": entity + ".created",
        "payload": {entity + "_id": left, target + "_id": right},
    }
    doc = dict(id="events", name="Example", kind="samples", text=json.dumps(event))
    await operator.save(sources=[*operator.draft["content"]["sources"], doc])
    [question] = await operator.author(ask("mapping", f"Which {target} is linked to the {entity}?"))
    suggested = operator.draft["clarifications"]["suggestions"]["mapping"]
    assert suggested["source_id"] == "events" and suggested["record"] == 1
    assert left in suggested["example"] and right in suggested["example"]
    assert "mapping" not in operator.draft["content"]["decisions"]
    await operator.save(sources=operator.draft["content"]["sources"][:-1])
    assert not operator.draft["clarifications"].get("suggestions")


@pytest.mark.asyncio
async def test_two_roles_and_two_record_ids_stay_independent(operator):
    await operator.open(DEAL)
    await operator.answer()
    choices = await operator.author(
        ask("a1", "Which account owns deal A?"),
        ask("b1", "Which account owns deal B?"),
        ask("owner", "Which account bills the deal?"),
    )
    assert len(choices) == 3


@pytest.mark.asyncio
async def test_unrelated_scope_cannot_inherit_old_decision(operator):
    await operator.open(DEAL)
    await operator.answer("Yes, this applies to the existing US scope only.")
    await operator.author()
    await operator.save(scope="International sales with independently assigned accounts")
    [new] = await operator.author(ask("link", DEAL))
    assert new["id"] not in operator.draft["content"]["decisions"]
    assert "existing US scope" not in json.dumps(operator.inputs[-1])


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "question, passive",
    [
        (INCIDENT, "Which service is affected by the incident?"),
        (DEAL, "Which account is the deal owned by?"),
    ],
)
async def test_upload_before_answer_and_passive_voice(operator, question, passive):
    await operator.open(question)
    await operator.save(
        sources=[
            *operator.draft["content"]["sources"],
            dict(id="time", name="Clock", kind="specification", text="Timezone is UTC."),
        ]
    )
    await operator.answer()
    assert await operator.author(ask("again", passive)) == []
    assert question in json.dumps(operator.inputs[-1])
    assert operator.draft["clarifications"]["blocker"]


@pytest.mark.asyncio
async def test_rename_and_scope_punctuation_preserve_decisions(operator):
    await operator.open(DEAL)
    await operator.answer()
    await operator.author()
    [source] = operator.draft["content"]["sources"]
    await operator.save(
        sources=[dict(source, name="Sales v2")], scope=operator.draft["content"]["scope"] + "."
    )
    assert operator.draft["content"]["decisions"] == {"link": "Yes"}
    assert await operator.author(ask("link", DEAL)) == []


@pytest.mark.asyncio
async def test_changed_role_must_not_suppress_a_new_decision(operator):
    await operator.open(INCIDENT)
    await operator.answer()
    [new] = await operator.author(ask("link", "Which service owns the incident?"))
    assert new["id"] != "link"
    # A specific effect overrides superficially similar wording.
    [second] = await operator.author(
        dict(
            id="other",
            question="Which service is linked to the incident?",
            effect="Identifies the responsible owner.",
        )
    )
    assert second["id"] == "other"


@pytest.mark.asyncio
async def test_identical_conceptual_rounds_stop_without_a_question(operator):
    await operator.open(DEAL)
    await operator.answer()
    await operator.author()
    await operator.author()
    assert operator.draft["clarifications"]["blocker"]


@pytest.mark.asyncio
async def test_repeated_validation_failure_has_a_limit_and_preserves_answer(operator):
    await operator.open(INCIDENT)
    await operator.answer()
    operator.reply = dict(summary="Uncited output", facts=[])
    for _ in range(2):
        await operator.client.post(
            operator.root + "/author", json={"revision": operator.draft["revision"]}
        )
        for _ in range(100):
            operator.draft = (await operator.client.get(operator.root)).json()
            if operator.draft["job"]["status"] != "running":
                break
            await asyncio.sleep(0.01)
        assert operator.draft["job"]["status"] == "failed"
    assert operator.draft["content"]["decisions"]["link"] == "Yes"
    response = await operator.client.post(
        operator.root + "/author", json={"revision": operator.draft["revision"]}
    )
    assert response.status_code == 409


@pytest.mark.asyncio
async def test_legacy_same_id_and_distinct_conflict_question(operator):
    await operator.open(DEAL)
    await operator.author()
    await operator.answer()
    assert await operator.author(ask("link", DEAL)) == []


@pytest.mark.asyncio
async def test_cleared_answer_is_not_suppressed(operator):
    await operator.open(DEAL)
    await operator.answer()
    await operator.author()
    await operator.save(decisions={})
    [again] = await operator.author(ask("link", DEAL))
    assert again["question"] == DEAL


@pytest.mark.asyncio
async def test_stale_text_edit_rejects_orphan_answer(operator):
    await operator.open(INCIDENT)
    sources = operator.draft["content"]["sources"]
    sources[0]["text"] += " Reviewed."
    await operator.save(sources=sources)
    content = operator.draft["content"]
    rejected = await operator.client.put(
        operator.root,
        json=dict(
            revision=operator.draft["revision"],
            content={**content, "decisions": {**content["decisions"], "link": "Yes"}},
        ),
    )
    assert rejected.status_code == 409
    [different] = await operator.author(ask("link", "Which team owns the incident?"))
    assert different["question"] == "Which team owns the incident?"
    assert "link" not in operator.inputs[-1]["inputs"]["decisions"]


@pytest.mark.asyncio
async def test_unrecognized_wordings_cannot_ask_forever(operator):
    await operator.open(INCIDENT)
    for i in range(3):
        await operator.answer(
            "Use the service with the matching account.", "link" if not i else "round" + str(i)
        )
        await operator.author(
            ask("round" + str(i + 1), f"Clarify the impact as interpreted by source {i}?")
        )
    assert operator.draft["clarifications"]["blocker"]
    response = await operator.client.post(
        operator.root + "/author", json={"revision": operator.draft["revision"]}
    )
    assert response.status_code == 409
    await operator.answer("Use the matching account.", "round3")
    stopped = await operator.client.post(
        operator.root + "/author", json={"revision": operator.draft["revision"]}
    )
    assert stopped.status_code == 409
    assert "Four rounds" in stopped.json()["detail"]
    await operator.save(instruction="Use the newly documented impact mapping.")
    await operator.author(ask("new", "Which records should be excluded?"))
    assert not operator.draft["clarifications"].get("blocker")
