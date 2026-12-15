"""Tenant-specific constraints over one pinned shared pack."""

import pytest
import yaml

from context_graph.domain.pack_admission import compile_admission_policy
from context_graph.workbench.catalog import CATALOG_DIR, entries
from context_graph.workbench.engine import composed
from context_graph.workbench.handoff import check_package
from context_graph.workbench.models import Content
from tests.unit.test_guided_onboarding import example
from tests.unit.test_workbench import reviewable_incident_fixture
from tests.unit.test_workbench_handoff import _app, _http, _tested_draft

EVENT = "crm.account.created"
RULE = {"event": EVENT, "field": "industry"}


def pin(custom=True):
    crm = next(e for e in entries() if e["name"] == "crm")
    return dict(
        version=crm["version"], digest=crm["digest"], required_fields=[RULE] if custom else []
    )


def test_projections_are_private_and_resettable():
    raw = example("Payment", "Customer", False)[1].pack
    with (
        pytest.raises(Exception, match="AFFECTS"),
        composed(
            Content(
                name="Duplicate",
                environment="test",
                existing_packs=["crm", "pdlc"],
                pack_pins={"crm": pin()},
            ),
            reviewable_incident_fixture()["proposal"]["pack"],
        ),
    ):
        pass
    path = CATALOG_DIR / "crm.pack.yaml"
    original = path.read_bytes()
    identities = []
    for custom in [True, False, True, False]:
        content = Content(
            name="A" if custom else "B",
            environment="test",
            existing_packs=["crm", "pdlc"],
            pack_pins={"crm": pin(custom)},
        )
        with composed(content, raw) as (_, bundle, _):
            policy = compile_admission_policy(bundle)
            assert policy.decide(EVENT, {"account_id": "A"}).allowed is not custom
            assert policy.decide(EVENT, {"account_id": "A", "industry": "Retail"}).allowed
            assert not policy.decide(EVENT, {"industry": "Retail"}).allowed
            assert sum("Account" in p.types.nodes for p in bundle.registry.packs) == 1
            identities.append(bundle.identity)
    assert identities[0] != identities[1] and identities[:2] == identities[2:]
    assert path.read_bytes() == original


@pytest.mark.asyncio
async def test_owner_and_approved_handoff(tmp_path, monkeypatch):
    fixture = reviewable_incident_fixture()
    fixture["content"].update(existing_packs=["crm"], pack_pins={"crm": pin()})
    app = _app(tmp_path, monkeypatch, fixture)
    async with _http(app) as a, _http(app, "b") as b:
        root, draft = await _tested_draft(a, fixture)
        assert (await b.get(root)).status_code == 404
        assert (await b.get(root + "/export")).status_code == 404
        assert (
            await a.post(root + "/approve", json={"revision": draft["revision"]})
        ).status_code == 200
        package = (await a.get(root + "/handoff")).raise_for_status().json()
        assert check_package(package) == []
        item = package["inherited"]["crm"]
        assert item["pin"] == pin()
        assert item["effective"]["events"][EVENT]["payload_contract"]["properties"]["industry"][
            "required"
        ]
        assert (await a.get(root + "/export")).json()["inherited"] == package["inherited"]
        content = Content.model_validate((await a.get(root)).json()["content"])
        with composed(content, yaml.safe_load(package["pack_yaml"])) as (_, bundle, _):
            assert bundle.identity == package["bundle_digest"]
        item["pin"]["required_fields"] = []
        assert check_package(package)


def test_incompatible_changes_are_blocked():
    raw = reviewable_incident_fixture()["proposal"]["pack"]
    for edit in (
        dict(digest="0" * 64),
        dict(version="2.0.0"),
        dict(required_fields=[RULE, RULE]),
        dict(required_fields=[dict(event=EVENT, field="missing")]),
        dict(identity="other_id"),
    ):
        with pytest.raises(ValueError):
            content = Content(
                name="A",
                environment="test",
                existing_packs=["crm"],
                pack_pins={"crm": {**pin(), **edit}},
            )
            with composed(content, raw):
                pass


@pytest.mark.asyncio
async def test_same_version_change_requires_review_and_preserves_approval(tmp_path, monkeypatch):
    from context_graph.workbench import inheritance

    fixture = reviewable_incident_fixture()
    fixture["content"].update(existing_packs=["crm"], pack_pins={"crm": pin()})
    app = _app(tmp_path, monkeypatch, fixture)
    async with _http(app) as a:
        root, draft = await _tested_draft(a, fixture)
        revision = (await a.post(root + "/approve", json={"revision": draft["revision"]})).json()[
            "revision"
        ]
        old = (await a.get(root + "/handoff")).json()
        current = inheritance.template("crm")
        current["events"][EVENT]["payload_contract"]["properties"]["industry"]["required"] = True
        monkeypatch.setattr(inheritance, "template", lambda name: current)
        stale = (await a.get(root)).json()
        assert not stale["readiness"]["approve"]["ready"]
        assert (
            await a.put(root, json=dict(revision=revision, content=stale["content"]))
        ).status_code == 409
        assert (await a.get(root + "/handoff")).json() == old
        assert check_package(old) == []
        from context_graph.workbench.inheritance import rebuild
        from tests.unit.test_workbench_handoff import _reseal

        assert rebuild(old).identity == old["bundle_digest"]
        assert not compile_admission_policy(rebuild(old)).decide(EVENT, {"account_id": "A"}).allowed
        item = old["inherited"]["crm"]
        item["pin"]["required_fields"] = []
        item["effective"] = item["base"]
        item["identity"] = item["pin"]["digest"]
        assert check_package(_reseal(old))


@pytest.mark.asyncio
async def test_two_independent_operator_drafts_and_reset(tmp_path, monkeypatch):
    fixture = reviewable_incident_fixture()
    app = _app(tmp_path, monkeypatch, fixture)
    async with _http(app) as alice, _http(app, "b") as bob:
        pair = []
        for client, name in [(alice, "North"), (bob, "South")]:
            row = (
                (
                    await client.post(
                        "/admin/tenants",
                        json={
                            **fixture["content"],
                            "name": name,
                            "existing_packs": ["crm"],
                            "pack_pins": {"crm": pin(False)},
                        },
                    )
                )
                .raise_for_status()
                .json()
            )
            pair.append(("/admin/tenants/" + row["id"], row))
        (a, first), (b, second) = pair
        for custom in [True, False]:
            first["content"]["pack_pins"]["crm"] = pin(custom)
            first = (
                (
                    await alice.put(
                        a, json=dict(revision=first["revision"], content=first["content"])
                    )
                )
                .raise_for_status()
                .json()
            )
            assert (await bob.get(a)).status_code == 404
            assert (await alice.get(b)).status_code == 404
            for client, key, allowed in [(alice, a, not custom), (bob, b, True)]:
                current = (await client.get(key)).json()
                if client is bob:
                    assert current == second
                with composed(
                    Content.model_validate(current["content"]), fixture["proposal"]["pack"]
                ) as (_, bundle, _):
                    assert (
                        compile_admission_policy(bundle).decide(EVENT, {"account_id": "A"}).allowed
                        is allowed
                    )


def test_distinct_tenant_bindings_preserve_crm_policy_after_draft_cleanup():
    """A alone requires industry. A credential may never select B to bypass it."""
    from context_graph.tenancy import TenantAuthorizationError, TenantCatalog
    from tests.unit.test_tenant_catalog import bind, configuration, grant

    raw = example("Payment", "Customer", False)[1].pack
    bindings = []
    for tenant in ("a", "b"):
        content = Content(
            name="Example",
            environment="test",
            existing_packs=["crm", "pdlc"],
            pack_pins={"crm": pin(tenant == "a")},
        )
        with composed(content, raw) as (pack, bundle, directory):
            settings = configuration("tenant-" + tenant)
            settings.ontology.packs = [*content.existing_packs, pack.name]
            settings.ontology.pack_dirs = [str(directory), str(CATALOG_DIR)]
            binding = bind(tenant, settings)
            assert binding.bundle.identity == bundle.identity
            bindings.append(binding)

    catalog = TenantCatalog(tuple(bindings), (grant("a"), grant("b")))
    assert bindings[0].bundle.identity != bindings[1].bundle.identity
    for tenant, other in (("a", "b"), ("b", "a")):
        principal = catalog.authenticate(tenant * 32)
        with pytest.raises(TenantAuthorizationError):
            catalog.authenticate(tenant * 32, tenant_hint=other)
        with pytest.raises(TenantAuthorizationError):
            catalog.binding(other).admission_context(principal)
        own = catalog.binding(principal.tenant_id)
        assert own.admission_context(principal).tenant_id == tenant
        policy = compile_admission_policy(own.bundle)
        assert policy.decide(EVENT, {"account_id": "A"}).allowed == (tenant == "b")
        assert policy.decide(EVENT, {"account_id": "A", "industry": "Retail"}).allowed
