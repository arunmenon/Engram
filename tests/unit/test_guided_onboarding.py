"""Source-derived expectations through the local operator API and real memory sandbox."""

import asyncio
import json

import httpx
import pytest

from context_graph.workbench.api import create_app
from context_graph.workbench.models import Proposal


def example(entity, target, wrong):
    event = f"{entity.lower()}.created"
    left, right = entity.lower() + "_id", target.lower() + "_id"
    schema = {
        "version": 1,
        "additional_fields": "preserve",
        "properties": {
            key: {"type": "string", "required": True} for key in (left, right, "other_id")
        },
    }
    statement = f"Each {entity} links to the {target} referenced by {right}."
    payload = {left: "P17", right: "C42", "other_id": "C99"}
    inputs = dict(
        name="Sample",
        environment="test",
        scope=statement,
        data_policy="provider_allowed",
        redaction_confirmed=True,
        decisions={"identity": "Use the IDs in this event."},
        sources=[
            dict(id="policy", kind="specification", name="Guide", text=statement),
            dict(id="schema", kind="schema", name="Schema", text=json.dumps(schema)),
            dict(
                id="sample",
                kind="samples",
                name="Events",
                text=json.dumps(dict(event_type=event, payload=payload)),
            ),
        ],
    )
    start = {"type": entity, "key": {left: "$." + left}}
    end = {"type": target, "key": {right: "$.other_id" if wrong else "$." + right}}
    pack = {
        "pack": {"name": "business", "version": "1.0.0", "requires": ["core>=1.1"]},
        "types": {
            "nodes": {
                kind: {"key": [key], "properties": {key: "string"}}
                for kind, key in ((entity, left), (target, right))
            },
            "edges": {"REFERS_TO_ACCOUNT": {"from": [entity], "to": [target]}},
        },
        "events": {event: {"payload_contract": schema, "handling": "processed"}},
        "projection": [
            {
                "event": event,
                "upsert": [start, end],
                "edges": [{"type": "REFERS_TO_ACCOUNT", "from": start, "to": end}],
            }
        ],
        "retrieval": {
            "seed_types": [entity],
            "intents": {
                "find_owner": {
                    "description": "Find the referenced record",
                    "examples": ["Which record is referenced?"],
                    "keywords": [target.lower()],
                    "weights": {"REFERS_TO_ACCOUNT": 1},
                }
            },
        },
    }
    proposal = Proposal.model_validate(
        dict(
            summary=statement,
            pack=json.loads(json.dumps(pack)),
            facts=[
                dict(
                    id="relationship",
                    basis="source",
                    concept="Reference",
                    explanation=statement,
                    citations=[dict(source_id="policy", quote=statement)],
                    pack_paths=["/types/edges/REFERS_TO_ACCOUNT"],
                )
            ],
        )
    )
    return inputs, proposal


async def wait(client, root):
    for _ in range(200):
        d = (await client.get(root)).raise_for_status().json()
        if d["job"]["status"] != "running":
            assert d["job"]["status"] == "completed", d["job"]
            return d
        await asyncio.sleep(0.01)
    pytest.fail("no completion")


@pytest.mark.asyncio
@pytest.mark.parametrize("entity,target", [("Payment", "Customer"), ("Deal", "Account")])
@pytest.mark.parametrize("wrong", [False, True])
async def test_source_controls_expected_answer_even_with_bad_mapping(
    tmp_path, entity, target, wrong
):
    content, proposal = example(entity, target, wrong)
    content["decisions"]["role"] = f"The {target.lower()} made the {entity.lower()}."

    async def author(inputs):
        return proposal

    app = create_app(database=tmp_path / "api.db", operators={"a": "demo"}, author=author)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app),
        base_url="http://test",
        headers={"Authorization": "Bearer a"},
    ) as client:
        draft = (await client.post("/admin/tenants", json=content)).raise_for_status().json()
        root = "/admin/tenants/" + draft["id"]
        await client.post(root + "/author", json={"revision": draft["revision"]})
        draft = await wait(client, root)
        assert draft["validation"]["passed"], draft["validation"]["problems"]
        draft = (
            (
                await client.post(
                    root + "/review",
                    json=dict(
                        revision=draft["revision"],
                        accepted_facts=["relationship"],
                        pack_accepted=True,
                    ),
                )
            )
            .raise_for_status()
            .json()
        )
        guidance = (await client.get(root + "/guidance")).raise_for_status().json()
        [case] = guidance["cases"]
        assert case["source_id"] == "sample" and case["record"] == 1
        q = case["question"]
        assert q["expected"] == [target + ":C42"] and not q["reviewed"]
        assert q["query"] == f"Which {target.lower()} made {entity.lower()} P17?"
        (
            await client.post(
                root + "/confirm-and-run", json=dict(revision=draft["revision"], case_ids=[q["id"]])
            )
        ).raise_for_status()
        result = await wait(client, root)
        assert result["content"]["questions"][0]["expected"] == [target + ":C42"]
        assert result["sandbox"]["passed"] is not wrong, result["sandbox"]["evaluation"]
        assert result["sandbox"]["evaluation"]["questions"][0]["found"] == [
            target + (":C99" if wrong else ":C42")
        ]


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", ["samples", "schema", "specification"])
async def test_single_source_preview_stays_local(tmp_path, kind):
    content, _ = example("Payment", "Customer", False)
    content.update(
        sources=[s for s in content["sources"] if s["kind"] == kind],
        data_policy="local_only",
        redaction_confirmed=False,
    )

    async def author(inputs):
        pytest.fail("no model call")

    app = create_app(database=tmp_path / "api.db", operators={"a": "demo"}, author=author)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app),
        base_url="http://test",
        headers={"Authorization": "Bearer a"},
    ) as client:
        draft = (await client.post("/admin/tenants", json=content)).raise_for_status().json()
        root = "/admin/tenants/" + draft["id"]
        preview = (await client.get(root + "/guidance")).raise_for_status().json()["preview"]
        assert preview["verified"] is False
        if kind == "samples":
            assert preview["schema"]["payment.created"]["customer_id"] == ["string"]
            assert "required" not in json.dumps(preview["schema"])
        if kind == "schema":
            assert preview["synthetic"]["customer_id"] == "example-customer_id"
        if kind == "specification":
            assert "Payment" in preview["description"]
        assert not draft["readiness"]["run"]["ready"]
        assert (await client.get(root)).json()["content"] == draft["content"]


@pytest.mark.asyncio
async def test_conflict_invalidates_only_affected_case_and_keeps_operator_answer(tmp_path):
    content, proposal = example("Deal", "Account", False)
    samples = content["sources"][-1]
    event = json.loads(samples["text"])
    other = json.loads(samples["text"])
    other["payload"]["deal_id"] = "D2"
    samples["text"] = json.dumps([event, other])

    async def author(inputs):
        return proposal

    app = create_app(database=tmp_path / "api.db", operators={"a": "demo"}, author=author)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app),
        base_url="http://test",
        headers={"Authorization": "Bearer a"},
    ) as client:
        draft = (await client.post("/admin/tenants", json=content)).json()
        root = "/admin/tenants/" + draft["id"]
        await client.post(root + "/author", json={"revision": draft["revision"]})
        draft = await wait(client, root)
        draft = (
            await client.post(
                root + "/review",
                json=dict(
                    revision=draft["revision"], accepted_facts=["relationship"], pack_accepted=True
                ),
            )
        ).json()
        cases = (await client.get(root + "/guidance")).json()["cases"]
        assert len(cases) == 2
        response = await client.post(
            root + "/confirm-and-run",
            json=dict(revision=draft["revision"], case_ids=[cases[0]["question"]["id"]]),
        )
        response.raise_for_status()
        first_run = await wait(client, root)
        assert first_run["sandbox"]["passed"]
        draft = (
            (await client.post(root + "/approve", json={"revision": first_run["revision"]}))
            .raise_for_status()
            .json()
        )
        assert draft["approval"]
        pending = (
            (
                await client.post(
                    root + "/confirm-and-run",
                    json=dict(revision=draft["revision"], case_ids=[cases[1]["question"]["id"]]),
                )
            )
            .raise_for_status()
            .json()
        )
        assert pending["sandbox"] is None and pending["approval"] is None
        assert pending["previous_sandbox"]["result"] == first_run["sandbox"]
        assert not pending["readiness"]["approve"]["ready"]
        result = await wait(client, root)
        for kind, text in [("samples", "not json"), ("schema", "type: object")]:
            bad = dict(id="bad", name="Bad", kind=kind, text=text)
            broken = {**result["content"], "sources": [*result["content"]["sources"], bad]}
            assert (
                await client.put(root, json=dict(revision=result["revision"], content=broken))
            ).status_code == 422
        changed = result["content"]
        event["payload"]["account_id"] = "C99"
        changed["sources"].append(
            dict(id="later", kind="samples", name="Later file", text=json.dumps(event))
        )
        saved = (
            (await client.put(root, json=dict(revision=result["revision"], content=changed)))
            .raise_for_status()
            .json()
        )
        first, second = saved["content"]["questions"]
        assert not first["reviewed"] and second["reviewed"]
        assert first["expected"] == ["Account:C42"]
        assert not saved["content"]["graph_reviewed"]
        assert saved["affected_questions"] == [first["id"]]


@pytest.mark.asyncio
async def test_explicit_rejection_supports_exclusion_but_missing_values_do_not(tmp_path):
    content, proposal = example("Payment", "Customer", False)
    source = content["sources"][-1]
    accepted = json.loads(source["text"])
    negative = {
        "event_type": "payment.created",
        "payload": {"payment_id": "P18"},
        "expect_admitted": False,
    }
    source["text"] = json.dumps([accepted, negative])

    async def author(inputs):
        return proposal

    app = create_app(database=tmp_path / "api.db", operators={"a": "demo"}, author=author)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app),
        base_url="http://test",
        headers={"Authorization": "Bearer a"},
    ) as client:
        draft = (await client.post("/admin/tenants", json=content)).json()
        root = "/admin/tenants/" + draft["id"]
        await client.post(root + "/author", json={"revision": draft["revision"]})
        draft = await wait(client, root)
        assert draft["validation"]["passed"]
        draft = (
            await client.post(
                root + "/review",
                json=dict(
                    revision=draft["revision"], accepted_facts=["relationship"], pack_accepted=True
                ),
            )
        ).json()
        suggestions = (await client.get(root + "/guidance")).json()
        assert "is linked to" in suggestions["cases"][0]["question"]["query"]
        [negative] = suggestions["exclusions"]
        assert negative["node"] == "Payment:P18" and negative["record"] == 2
        body = dict(
            revision=draft["revision"],
            case_ids=[suggestions["cases"][0]["question"]["id"]],
            exclude_ids=["Payment:P18"],
        )
        response = await client.post(root + "/confirm-and-run", json=body)
        assert response.status_code == 202, response.text
        result = await wait(client, root)
        assert result["sandbox"]["passed"] and result["content"]["forbidden_nodes"] == [
            "Payment:P18"
        ]
        assert (await client.post(root + "/confirm-and-run", json=body)).status_code == 409


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "producer,approved", [(None, False), ("billing", False), ("billing", True)]
)
async def test_only_an_identified_source_affecting_an_answer_needs_review(producer, approved):
    from context_graph.workbench.models import Content
    from context_graph.workbench.sandbox import run_sandbox

    data, proposal = example("Payment", "Customer", False)
    pack = proposal.pack
    pack["types"]["nodes"]["Customer"]["properties"]["source_trust"] = "string"
    pack["retrieval"]["admission"] = {
        "untrusted_uncorroborated": {
            "default": "exclude_from_action_context",
            "available_via": "lookup_untrusted",
        }
    }
    sample = data["sources"][-1]
    if producer:
        sample["text"] = json.dumps({**json.loads(sample["text"]), "producer_id": producer})
    if approved:
        data.update(producer_ids=[producer], trusted_ids=[producer], trust_reviewed=True)
    data.update(
        questions=[
            dict(
                id="payment",
                query="Who made payment P17?",
                seed_mode="explicit",
                seed_node_ids=["Payment:P17"],
                expected=["Customer:C42"],
                node_type="Customer",
                intent="find_owner",
            )
        ]
    )
    result = await run_sandbox(Content.model_validate(data), pack)
    assert result["passed"] is approved
    assert result["authority_checks"] == (
        {"billing": ["Customer:C42"]} if producer and not approved else {}
    )


def test_named_link_into_selected_crm_pack_only():
    from context_graph.workbench.guidance import guidance

    data, proposal = example("Payment", "Account", False)
    data["existing_packs"] = ["crm"]
    pack = proposal.pack
    del pack["types"]["nodes"]["Account"]
    pack["types"]["edges"]["REFERS_TO_ACCOUNT"]["to"] = ["crm:Account"]
    pack["projection"][0]["upsert"][1]["type"] = "crm:Account"
    pack["projection"][0]["edges"][0]["to"]["type"] = "crm:Account"
    pack["pack"]["requires"].append("crm>=1.0")
    draft = dict(
        content=data, revision=1, proposal=proposal.model_dump(), validation={"passed": True}
    )
    [case] = guidance(draft)["cases"]
    assert case["question"]["expected"] == ["Account:C42"]
    draft["content"]["existing_packs"] = []
    assert not guidance(draft)["cases"]
