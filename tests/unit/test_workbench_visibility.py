"""#204 discovery probes for the existing operator boundary and catalog."""

import json
from pathlib import Path

import httpx
import pytest

from context_graph.workbench.api import create_app
from context_graph.workbench.store import Store


@pytest.mark.asyncio
@pytest.mark.parametrize("template", ["crm", "pdlc"])
async def test_catalog_is_shared_but_draft_visibility_follows_owner(tmp_path, template):
    db = tmp_path / "visibility.db"
    app = create_app(database=db, operators={"first": "alice", "alias": "alice", "second": "bob"})
    store = Store(db)
    fixture = json.loads(
        (Path(__file__).parents[1] / "fixtures/workbench/incident.json").read_text()
    )
    content = fixture["content"]
    content.update(name="private-example", existing_packs=[template])
    draft = store.create("alice", content)
    draft["proposal"] = fixture["proposal"]
    draft["proposal"]["pack"]["pack"]["name"] = "private-extension"
    draft["proposal"]["pack"]["pack"]["requires"].append("private-dependency>=1.0")
    saved = store.put("alice", draft, 1, "fixture")
    root = "/admin/tenants"
    path = root + "/" + saved["id"]
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        catalogs = []
        for credential in ("first", "alias", "second"):
            client.headers["Authorization"] = "Bearer " + credential
            capabilities = (await client.get("/admin/capabilities")).raise_for_status()
            assert "private-" not in capabilities.text
            catalog = capabilities.json()["pack_catalog"]
            assert template in {item["name"] for item in catalog}
            catalogs.append(catalog)
            listing = (await client.get(root)).raise_for_status()
            if credential == "second":
                assert listing.json() == []
                for suffix in ("", "/guidance", "/evidence", "/export", "/handoff"):
                    denied = await client.get(path + suffix)
                    unknown = await client.get(root + "/missing" + suffix)
                    assert denied.status_code == unknown.status_code == 404
                    assert denied.json() == unknown.json()
                response = await client.post(
                    root, json={**content, "existing_packs": ["private-extension"]}
                )
                unavailable = await client.post(
                    root, json={**content, "existing_packs": ["unknown-template"]}
                )
                assert response.status_code == unavailable.status_code == 422
                assert (await client.post(root, json=content)).status_code == 201
            else:
                assert len(listing.json()) == 1
                for suffix in ("", "/guidance", "/evidence"):
                    assert (await client.get(path + suffix)).status_code == 200
                assert (await client.get(path + "/handoff")).status_code == 409
                preview = (await client.get(path + "/export")).raise_for_status()
                assert "private-dependency" in preview.json()["pack_yaml"]
        assert catalogs[0] == catalogs[1] == catalogs[2]
