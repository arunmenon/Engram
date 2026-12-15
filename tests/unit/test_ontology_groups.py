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
    groups = [
        dict(
            id="transactions",
            name=left,
            source_ids=["policy", "sample"],
            entities=[left],
            reason="The event identifies the transaction.",
        ),
        dict(
            id="owners",
            name=right,
            source_ids=["schema", "policy"],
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
        bad = [{**groups[0], "entities": [left, right]}, groups[1]]
        assert (
            await client.post(root + "/groups", json=dict(revision=draft["revision"], groups=bad))
        ).status_code == 422
        merged = [
            dict(
                groups[0],
                name="Business",
                entities=[left, right],
                source_ids=["schema", "policy", "sample"],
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
