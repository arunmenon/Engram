"""Private, tenant-bound authoring and previews with no infrastructure calls."""

import pytest
from fastapi.testclient import TestClient

from context_graph.workbench.api import create_app
from tests.unit.test_tenant_catalog import bind, configuration


def target(tenant, pack, model="sample"):
    settings = configuration("tenant-" + tenant)
    settings.ontology.packs = [pack]
    settings.ontology.pack_dirs = ["docs/examples/procurement"]
    settings.llm.model_id = model
    settings.intent.use_llm = True
    return bind(tenant, settings)


def client(tmp_path, grants):
    return TestClient(
        create_app(
            database=tmp_path / "drafts.sqlite3",
            operators={"alpha": "alice", "beta": "bob", "none": "other"},
            prompt_grants=grants,
        ),
        headers={"Authorization": "Bearer alpha"},
    )


@pytest.mark.parametrize("pack", ["pdlc", "procurement_ops"])
def test_library_uses_only_granted_bindings_and_runtime_renderers(tmp_path, pack):
    from context_graph.domain.intent_prompt import build_intent_prompt
    from context_graph.domain.query_expansion import build_hyde_prompt

    a, b = target("a", pack), target("b", pack)
    url = "/admin/prompts/a"
    with client(tmp_path, {"alice": [a], "bob": [b]}) as api:
        assert api.get("/admin/prompts").json() == ["a"]
        assert api.get("/admin/prompts", headers={"Authorization": "Bearer none"}).json() == []
        assert api.get("/admin/prompts/b").status_code == 404
        assert api.get(url, headers={"Authorization": "Bearer beta"}).status_code == 404
        record = api.get(url).json()
        assert record["revision"] == 0 and not record["can_approve"]
        assert record["manifest"] == a.prompt_manifest_digest
        assert "portiq-mvp" not in str(record)
        steps = [{"step": "intent", "guidance": "Prioritize purchase approval"}]
        body = dict(revision=0, base=record["base"], steps=steps)
        assert (
            api.post(
                url + "/draft", json=body, headers={"Authorization": "Bearer beta"}
            ).status_code
            == 404
        )
        res = api.post(url + "/preview", json=dict(body, query="approval", text="A decision"))
        assert res.status_code == 200
        preview = res.json()
        rows = {r["step"]: r for r in preview["prompts"]}
        assert ("extraction" in rows) == (pack == "pdlc")
        if pack == "pdlc":
            criteria = {"step": "extraction", "pack": pack, "guidance": "Skip proposals."}
            result = api.post(
                url + "/preview",
                json=dict(body, steps=[criteria], query="approval", text="A decision"),
            )
            assert result.status_code == 200
            row = next(r for r in result.json()["prompts"] if r["step"] == "extraction")
            assert row["candidate"].startswith("Apply the guidance field")
            assert "Skip proposals." in row["candidate"]
            assert row["candidate"].endswith(row["baseline"])
        assert rows["intent"]["enabled"] and not rows["hyde"]["enabled"]
        assert rows["intent"]["baseline"] == build_intent_prompt("approval")
        assert rows["intent"]["candidate"].endswith(build_intent_prompt("approval"))
        assert "Prioritize purchase approval" in rows["intent"]["candidate"]
        assert rows["hyde"]["candidate"] == build_hyde_prompt("approval")
        assert api.get(url).json()["revision"] == 0
        saved = api.post(url + "/draft", json=body).json()
        assert saved["revision"] == 1 and saved["author"] == "alice"
        assert saved["candidate"] == preview["candidate"] != record["manifest"]
        assert a.prompt_revision is None
        assert api.post(url + "/draft", json=body).status_code == 409
        assert (
            api.post(url + "/draft", json=dict(body, revision=1, tenant_id="b")).status_code == 422
        )
        bad = api.post(
            url + "/draft",
            json=dict(
                body,
                revision=1,
                steps=[{"step": "intent", "pack": "pdlc", "guidance": "private-bad"}],
            ),
        )
        assert bad.status_code == 422 and "private-bad" not in bad.text
        assert (
            api.get("/admin/prompts/b", headers={"Authorization": "Bearer beta"}).json()["revision"]
            == 0
        )
    with client(tmp_path, {"alice": [a]}) as api:
        reset = api.post(url + "/draft", json=dict(body, revision=1, steps=[])).json()
        assert reset["candidate"] == record["manifest"]
        restored = api.post(
            url + "/restore", json=dict(base=record["base"], revision=2, source=1)
        ).json()
        assert restored["candidate"] == saved["candidate"]
        assert [row["action"] for row in restored["history"]] == ["saved", "reset", "restored"]
    with client(tmp_path, {"alice": [target("a", pack, "upgraded")]}) as api:
        assert api.get(url).json()["stale"]
        assert api.post(url + "/draft", json=dict(body, revision=3)).status_code == 409
        assert (
            api.post(
                url + "/restore", json=dict(base=api.get(url).json()["base"], revision=3, source=1)
            ).status_code
            == 409
        )


@pytest.mark.parametrize("pack", ["pdlc", "procurement_ops"])
def test_base_is_bound_to_tenant_and_epoch(tmp_path, pack):
    from dataclasses import replace

    a, b = target("a", pack), target("b", pack)
    path = "/admin/prompts/a"
    with client(tmp_path, {"alice": [a, b]}) as api:
        body = dict(revision=0, base=api.get(path).json()["base"], steps=[])
        assert api.post("/admin/prompts/b/draft", json=body).status_code == 409
        assert api.post(path + "/draft", json=body).status_code == 200
    with client(tmp_path, {"alice": [replace(a, epoch=a.epoch + 1)]}) as api:
        assert api.get(path).json()["stale"]
        assert api.post(path + "/draft", json=dict(body, revision=1)).status_code == 409
