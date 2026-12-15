"""One executable pack with reviewed document and entity assignments."""

import httpx
import pytest
import yaml

from context_graph.workbench.api import create_app
from context_graph.workbench.engine import composed
from context_graph.workbench.handoff import check_package
from context_graph.workbench.models import Content, Proposal
from tests.unit.test_guided_onboarding import example, wait


@pytest.mark.asyncio
@pytest.mark.parametrize("left,right", [("Payment", "Customer"), ("Deal", "Account")])
async def test_shared_sources_and_link_survive_author_review_and_handoff(tmp_path, left, right):
    data, proposal = example(left, right, False)
    data["sources"].extend(
        [
            dict(id="ledger", name="Ledger", kind="specification", text=f"{left} ledger."),
            dict(
                id="owners", name="Owner details", kind="specification", text=f"{right} directory."
            ),
        ]
    )
    groups = [
        dict(
            id="transactions",
            name=left,
            source_ids=["policy", "sample", "ledger"],
            entities=[left],
            reason="The event identifies the transaction.",
        ),
        dict(
            id="owners",
            name=right,
            source_ids=["schema", "policy", "owners"],
            entities=[right],
            reason="The schema identifies its owner.",
        ),
    ]

    async def author(_):
        return Proposal.model_validate({**proposal.model_dump(), "groups": groups})

    app = create_app(
        database=tmp_path / "groups.db", operators={"fixture": "tester"}, author=author
    )
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://test",
        headers={"Authorization": "Bearer fixture"},
    ) as client:
        draft = (await client.post("/admin/tenants", json=data)).raise_for_status().json()
        root = "/admin/tenants/" + draft["id"]

        async def submit(action, **changes):
            return (
                (
                    await client.post(
                        root + "/" + action, json=dict(revision=draft["revision"], **changes)
                    )
                )
                .raise_for_status()
                .json()
            )

        await submit("author")
        draft = await wait(client, root)
        assert draft["proposal"]["groups"] == groups
        [link] = draft["group_review"]["links"]
        assert (link["source"], link["target"]) == ("transactions", "owners")
        draft = await submit(
            "review", pack_accepted=True, accepted_facts=["relationship"], groups_confirmed=True
        )
        [case] = (await client.get(root + "/guidance")).json()["cases"]
        await submit("confirm-and-run", case_ids=[case["question"]["id"]])
        draft = await wait(client, root)
        assert draft["sandbox"]["evaluation"]["questions"][0]["found"] == [right + ":C42"]
        draft = await submit("approve")
        package = (await client.get(root + "/handoff")).raise_for_status().json()
        assert check_package(package) == []
        assert package["ontology_groups"]["groups"] == groups
        assert package["ontology_groups"]["links"] == [link]
        with composed(Content.model_validate(data), yaml.safe_load(package["pack_yaml"])) as (
            _,
            bundle,
            _,
        ):
            assert {left, right} <= set(bundle.registry.node_types)
        assert all(row["questions"] for row in draft["group_review"]["coverage"])
        assert check_package({**package, "ontology_groups": {}})
        from copy import deepcopy

        from context_graph.workbench.groups import describe
        from context_graph.workbench.handoff import _shape_problems

        dual = deepcopy(package)
        raw = yaml.safe_load(dual["pack_yaml"])
        raw["types"]["edges"]["ALSO_LINKS"] = {"from": [right], "to": [left]}
        dual["pack_yaml"] = yaml.safe_dump(raw, sort_keys=False)
        dual["ontology_groups"]["links"] = describe(
            groups, raw, set(dual["ontology_groups"]["sources"])
        )["links"]
        assert [x["edge"] for x in dual["ontology_groups"]["links"]] == [
            "ALSO_LINKS",
            "REFERS_TO_ACCOUNT",
        ]
        assert _shape_problems(dual) == []
        bad = [{**groups[0], "entities": [left, right]}, groups[1]]
        assert (
            await client.post(root + "/groups", json=dict(revision=draft["revision"], groups=bad))
        ).status_code == 422
        merged = [
            dict(
                groups[0],
                name="Business",
                entities=[left, right],
                source_ids=["schema", "policy", "sample", "ledger", "owners"],
            )
        ]
        draft = await submit("groups", groups=merged)
        assert draft["sandbox"] is None and draft["approval"] is None
        assert draft["group_review"]["links"] == []
        assert draft["group_review"]["changes"]["removed"] == ["owners"]
        await submit("author")
        draft = await wait(client, root)
        assert draft["proposal"]["groups"] == merged
        assert draft["group_review"]["warnings"]
        draft = await submit("restore-groups")
        assert draft["proposal"]["groups"] == groups
        assert draft["content"]["data_policy"] == "local_only"
        assert draft["approval"] is None
        assert (await client.get(root + "/handoff")).status_code == 409


@pytest.mark.asyncio
async def test_incremental_review_and_extension(tmp_path):
    data, proposal = example("Payment", "Customer", False)
    data["sources"][0]["ontology_hint"] = "Payments"

    async def author(content):
        sources = [s.id for s in content.sources]
        groups = [
            dict(
                id="pay",
                name="Payments",
                entities=["Payment", "Customer"],
                source_ids=sources,
                reason="The policy and samples describe payments.",
            )
        ]
        if "customers" in sources:
            groups[0]["entities"] = ["Payment"]
            groups[0]["source_ids"] = sources[:-1]
            groups.append(
                dict(
                    id="customers",
                    name="Customers",
                    entities=["Customer"],
                    source_ids=["policy", "customers"],
                    reason="New customer evidence",
                )
            )
        return Proposal.model_validate({**proposal.model_dump(), "groups": groups})

    app = create_app(database=tmp_path / "test.db", operators={"fixture": "tester"}, author=author)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://test",
        headers={"Authorization": "Bearer fixture"},
    ) as client:
        draft = (await client.post("/admin/tenants", json=data)).raise_for_status().json()
        root = "/admin/tenants/" + draft["id"]
        for extra in (None, "payment-ledger", "customers"):
            if extra:
                data["sources"].append(
                    dict(id=extra, name=extra, kind="specification", text=extra + " records")
                )
                draft = (
                    (await client.put(root, json=dict(revision=draft["revision"], content=data)))
                    .raise_for_status()
                    .json()
                )
                assert not draft["content"]["redaction_confirmed"]
                draft = (
                    (await client.put(root, json=dict(revision=draft["revision"], content=data)))
                    .raise_for_status()
                    .json()
                )
            (
                await client.post(root + "/author", json=dict(revision=draft["revision"]))
            ).raise_for_status()
            draft = await wait(client, root)
            info = draft["group_review"]
            if extra == "customers":
                assert info["changes"]["added"] == ["customers"]
                assert info["links"][0]["target"] == "customers"
                assert (
                    await client.post(
                        root + "/review",
                        json=dict(
                            revision=draft["revision"],
                            pack_accepted=True,
                            accepted_facts=["relationship"],
                        ),
                    )
                ).status_code == 409
            else:
                assert len(info["groups"]) == 1
                if extra:
                    assert info["changes"]["changed"] == ["pay"]
                draft = (
                    (
                        await client.post(
                            root + "/review",
                            json=dict(
                                revision=draft["revision"],
                                pack_accepted=True,
                                accepted_facts=["relationship"],
                            ),
                        )
                    )
                    .raise_for_status()
                    .json()
                )


def test_confirmed_groups_and_replaced_evidence():
    from context_graph.workbench.groups import retain_choices

    data, proposal = example("Payment", "Customer", False)
    a = dict(
        id="a",
        name="Payments",
        reason="evidence",
        entities=["Payment"],
        source_ids=["policy", "sample"],
    )
    b = dict(id="b", name="Customer", reason="schema", entities=["Customer"], source_ids=["schema"])
    record = {"content": data, "accepted_groups": [a, b]}
    for suggestion in [
        [],
        [dict(a, entities=["Payment", "Customer"], source_ids=["policy", "schema", "sample"])],
    ]:
        candidate = dict(proposal.model_dump(), groups=suggestion)
        assert retain_choices(record, candidate)
        assert candidate["groups"] == [a, b]
    record["manual_groups"] = [a, b]
    data["sources"] = [dict(id="new")]
    new = dict(a, id="replacement", source_ids=["new"], entities=["Payment", "Customer"])
    candidate = dict(proposal.model_dump(), groups=[new])
    assert retain_choices(record, candidate)
    assert candidate["groups"] == [new]


def test_unknown_group_references():
    from context_graph.workbench.groups import retain_choices

    data, proposal = example("Payment", "Customer", False)
    group = dict(
        id="a",
        name="Payments",
        reason="evidence",
        entities=["Payment", "Customer", "Refund"],
        source_ids=["policy", "sample", "schema", "unknown"],
    )
    candidate = dict(proposal.model_dump(), groups=[group])
    assert retain_choices({"content": data}, candidate)
    assert candidate["groups"][0]["entities"] == ["Payment", "Customer"]
    assert "unknown" not in candidate["groups"][0]["source_ids"]


@pytest.mark.asyncio
async def test_incident_groups_and_request(tmp_path, monkeypatch):
    from copy import deepcopy

    from context_graph.workbench.authoring import ModelAuthor
    from context_graph.workbench.handoff import approval_digest
    from tests.unit.test_workbench import reviewable_incident_fixture
    from tests.unit.test_workbench_clarifications import Operator

    fixture = reviewable_incident_fixture()
    op = Operator(tmp_path / "inc.db", monkeypatch)
    op.reply = fixture["proposal"]
    op.reply["groups"] = [
        dict(
            id="i",
            name="Incident",
            entities=["Incident"],
            source_ids=["runbook", "samples"],
            reason="Runbook",
        ),
        dict(
            id="s",
            name="Service",
            entities=["Service"],
            source_ids=["schema", "runbook"],
            reason="Schema",
        ),
    ]
    app = create_app(database=op.database, operators={"a": "alice"}, author=ModelAuthor("test"))
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://test",
        headers={"Authorization": "Bearer a"},
    ) as client:
        draft = (
            (await client.post("/admin/tenants", json=fixture["content"])).raise_for_status().json()
        )
        root = "/admin/tenants/" + draft["id"]

        async def submit(action, **kwargs):
            return (
                (
                    await client.post(
                        root + "/" + action, json=dict(revision=draft["revision"], **kwargs)
                    )
                )
                .raise_for_status()
                .json()
            )

        await submit("author")
        draft = await wait(client, root)
        assert draft["group_review"]["links"][0]["edge"] == "AFFECTS"
        draft = await submit(
            "review",
            groups_confirmed=True,
            accepted_facts=["incident", "relationship-adoption"],
            pack_accepted=True,
        )
        await submit("sandbox")
        draft = await wait(client, root)
        assert draft["sandbox"]["passed"]
        assert draft["proposal"]["pack"]["types"]["nodes"]["Incident"]["lifecycle"]
        assert draft["proposal"]["pack"]["types"]["nodes"]["Incident"]["key"] == ["account", "id"]
        draft = await submit("approve")
        changed = deepcopy(draft)
        changed["proposal"]["groups"][0]["name"] = "Other"
        assert approval_digest(changed) != approval_digest(draft)
        op.reply["groups"] = []
        await submit("author")
        draft = await wait(client, root)
        assert (
            op.inputs[-1]["previous_review_and_engine_feedback"]["ontology_baseline"][0]["id"]
            == "i"
        )
        assert draft["group_review"]["warnings"]
        assert len(draft["proposal"]["groups"]) == 2


@pytest.mark.asyncio
async def test_manual_then_new_group_acceptance_updates_authoritative_baseline(tmp_path):
    from context_graph.workbench.groups import baseline

    data, proposal = example("Payment", "Customer", False)
    calls = 0

    async def author(content):
        nonlocal calls
        calls += 1
        candidate = proposal.model_dump()
        names = ["Payment", "Customer"]
        group = dict(
            id="a",
            name="Billing",
            reason="Guide",
            source_ids=["policy", "sample", "schema"],
            entities=names,
        )
        candidate["groups"] = [group]
        if calls > 1:
            candidate["pack"]["types"]["nodes"]["Audit"] = {
                "key": ["id"],
                "properties": {"id": "string"},
            }
            candidate["pack"]["types"]["edges"]["AUDITS"] = {"from": ["Audit"], "to": ["Payment"]}
            candidate["facts"][0]["pack_paths"].append("/types/edges/AUDITS")
            if calls == 2:
                candidate["groups"].append(
                    dict(
                        id="c",
                        name="Audits",
                        reason="Ledger",
                        source_ids=["ledger"],
                        entities=["Audit"],
                    )
                )
            else:
                names.append("Audit")
                group["source_ids"].append("ledger")
        return Proposal.model_validate(candidate)

    app = create_app(database=tmp_path / "test.db", operators={"fixture": "tester"}, author=author)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://test",
        headers={"Authorization": "Bearer fixture"},
    ) as client:
        draft = (await client.post("/admin/tenants", json=data)).raise_for_status().json()
        root = "/admin/tenants/" + draft["id"]

        async def submit(action, **kwargs):
            return (
                (
                    await client.post(
                        root + "/" + action, json=dict(revision=draft["revision"], **kwargs)
                    )
                )
                .raise_for_status()
                .json()
            )

        await submit("author")
        draft = await wait(client, root)
        draft = await submit("groups", groups=draft["proposal"]["groups"])
        draft = await submit("review", pack_accepted=True, accepted_facts=["relationship"])
        data["sources"].append(
            dict(
                id="ledger", name="Ledger", kind="specification", text="Audit logs track payments."
            )
        )
        for _ in range(2):
            draft = (
                (await client.put(root, json=dict(revision=draft["revision"], content=data)))
                .raise_for_status()
                .json()
            )
        await submit("author")
        draft = await wait(client, root)
        assert len(draft["group_review"]["links"]) == 1
        draft = await submit(
            "review",
            pack_accepted=True,
            groups_confirmed=True,
            accepted_facts=["relationship"],
            accepted_changes=[c["id"] for c in draft["proposal_changes"]],
        )
        assert [g["id"] for g in baseline(draft)] == ["a", "c"]
        await submit("author")
        draft = await wait(client, root)
        assert draft["group_review"]["warnings"]
        assert len(draft["group_review"]["links"]) == 1
        merged = [
            dict(
                draft["proposal"]["groups"][0],
                source_ids=["ledger", "policy", "sample", "schema"],
                entities=["Payment", "Customer", "Audit"],
            )
        ]
        draft = await submit("groups", groups=merged)
        assert draft["group_review"]["requires_confirmation"]
        assert (
            await client.post(
                root + "/review",
                json=dict(
                    revision=draft["revision"], pack_accepted=True, accepted_facts=["relationship"]
                ),
            )
        ).status_code == 409
