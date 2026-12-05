import asyncio, json, secrets, sys
from pathlib import Path
import httpx
from google.cloud import spanner
from google.cloud.spanner_v1 import KeySet
from context_graph.api.tenants import create_tenant_app
from context_graph.workbench.pool_config import configured_execution
from context_graph.workbench.execution import sandbox_source_id
from context_graph.tenancy import TenantBinding, TenantCatalog, Principal, CredentialGrant
from context_graph.domain.pack_bundle import resolve_bundle
from context_graph.workbench.journey_runner import (
    frozen_registry,
    OntologyRegistry,
    load_pack_file,
    ProjectionConsumer,
    PackProjector,
    SourceTrustPolicy,
)
from context_graph.workbench.storage_views import observed_dead_letters
from context_graph.ontology.versioning import record_state
from rehearse_workbench_lifecycle import existing_gcloud_credentials
from contextlib import AsyncExitStack

d = Path(__file__).parent
cols = {
    "Events": "event_id",
    "GraphNodes": "label,node_id",
    "GraphEdges": "src_label,src_id,edge_type,dst_label,dst_id",
    "ConsumerGroups": "group_name",
    "ConsumerDeliveries": "group_name,event_id",
    "ConsumerCursors": "group_name,shard",
    "ConsumerDeadLetters": "group_name,event_id",
}
control = "tenant_id,database_resource,binding_id,epoch,bundle_digest,serving_state"
res = {}


def save():
    (Path("/tmp/decision-eight-dual-result.json")).write_text(
        json.dumps(res, indent=2, default=str)
    )


def rows(tx, t, c):
    return [tuple(x) for x in tx.execute_sql(f"SELECT {c} FROM {t}")]


async def main():
    existing_gcloud_credentials("/Users/arunmenon/google-cloud-sdk/bin/gcloud")
    db = (
        spanner.Client(project="portiq-mvp")
        .instance("engram-experiment")
        .database("engram-tenant-b-20261030")
    )
    from uuid import uuid5, NAMESPACE_URL
    from context_graph.ontology.__main__ import evaluate_graph
    import os

    registry = OntologyRegistry(
        [
            *[p for p in frozen_registry().packs if p.name in {"core", "pdlc"}],
            *[load_pack_file(path) for path in sorted(d.glob("*.pack.yaml"))],
        ]
    )
    bundle = resolve_bundle(registry)
    assert bundle.identity == json.loads((d / "manifest.json").read_text())["bundle"]
    fixtures = []
    for i in range(2):
        records = json.loads((d / "topology-control-events.json").read_text())
        for r in records:
            r["event_id"] = str(
                uuid5(NAMESPACE_URL, f"eight-domain-isolation-{i}-" + r["event_id"])
            )
            if r["event_type"] == "hr.employment.recorded":
                r["payload"]["employment_status"] = ("departed", "active")[i]
        fixtures.append(records)
    aliases = ["decision-fixture"]
    ex = configured_execution(Path(os.environ["ENGRAM_POOL_CONFIG"]))
    ids = {r["event_id"] for r in fixtures[1]}
    async with ex.open(bundle, aliases) as a:
        cfg = a.binding.settings()
        cfg.spanner.database = db.database_id
        starting_epoch = int(os.environ["ENGRAM_FIXTURE_EPOCH"])
        b = TenantBinding(
            "tenant-b-20261030",
            "binding-b-20261030",
            starting_epoch + 1,
            a.binding.engine_revision,
            cfg.model_dump_json(),
            bundle,
        )
        new = (b.tenant_id, b.database_resource, b.binding_id, b.epoch, b.bundle_digest, "active")
        old = (
            *new[:3],
            starting_epoch,
            "sha256:b410eb7576b72b378ecc08a0f79da90c21f370240aa53a0dbf1c5bbb413ddd78",
            "active",
        )

        def move(tx):
            owner = rows(tx, "TenantControl", control)
            assert owner in ([old], [new]), owner
            assert all(not rows(tx, t, c) for t, c in cols.items()), "existing data"
            if owner == [old]:
                tx.update(
                    "TenantControl",
                    ["control_id", "epoch", "bundle_digest"],
                    [["active", b.epoch, b.bundle_digest]],
                )

        db.run_in_transaction(move)
        res.update(
            previous_binding=old,
            new_binding=new,
            engine_revision=b.engine_revision,
            packs=[p.name for p in bundle.registry.packs],
            tenant_a=a.binding.tenant_id,
        )
        save()
        tokens = [[secrets.token_hex(24) for _ in aliases] for _ in fixtures]
        bindings = [a.binding, b]
        catalog = TenantCatalog(
            tuple(bindings),
            tuple(
                CredentialGrant.from_token(
                    Principal(
                        f"user-{i}-{j}",
                        bind.tenant_id,
                        frozenset({"api"}),
                        sandbox_source_id(alias),
                    ),
                    tokens[i][j],
                )
                for i, bind in enumerate(bindings)
                for j, alias in enumerate(aliases)
            ),
        )
        gateway = create_tenant_app(catalog)
        try:
            await gateway._start()
            try:
                async with httpx.AsyncClient(
                    transport=httpx.ASGITransport(app=gateway), base_url="http://test"
                ) as api:
                    for i, bind in enumerate(bindings):
                        child = gateway._children[bind.tenant_id]
                        st = child.state.stores
                        await st.graph.ensure_pack_schema(
                            bundle.registry, child.state.settings.embedding.dimensions
                        )
                        for j, r in enumerate(fixtures[i]):
                            response = await api.post(
                                "/v1/events/batch",
                                json={"events": [r]},
                                headers={"Authorization": "Bearer " + tokens[i][0]},
                            )
                            assert response.status_code == 201, response.text
                        sub = st.subscription("isolation-probe-20261205", "test")
                        await sub.ensure_group()
                        worker = ProjectionConsumer(
                            sub,
                            st.event_log,
                            st.graph,
                            child.state.settings,
                            PackProjector(
                                bundle.registry,
                                frozenset(aliases),
                                source_policy=SourceTrustPolicy.from_binding(bind),
                            ),
                        )
                        task = asyncio.create_task(worker.run())
                        try:
                            async with asyncio.timeout(240):
                                while await sub.lag() or await sub.delivery_counts(100):
                                    if task.done():
                                        await task
                                    await asyncio.sleep(0.25)
                            assert not await observed_dead_letters(sub)
                        finally:
                            task.cancel()
                            await asyncio.gather(task, return_exceptions=True)
                        await record_state(
                            st.graph,
                            bundle.registry,
                            applied="decision-isolation",
                            extra={"eval_pending": ["procure"]},
                        )
                        reports = await evaluate_graph(
                            child.state.settings, st.graph, bundle.registry, [d], record=True
                        )
                        assert reports and all(report.passed for report in reports)
                    res["reads"] = []
                    for i, bind in enumerate(bindings):
                        headers = {"Authorization": "Bearer " + tokens[i][0]}
                        response = await api.post(
                            "/v1/query/artifacts",
                            headers=headers,
                            json={"query": "Who approved APR-42?"},
                        )
                        res.setdefault("discovery_status", []).append({"tenant": bind.tenant_id, "status": response.status_code})
                        save()
                        if response.status_code == 504:
                            response = await api.post("/v1/query/artifacts", headers=headers, json={
                                "query":"Who approved APR-42?", "seed_mode":"explicit",
                                "seed_node_ids":["Approval:APR-42"], "intent":"approval",
                            })
                            res.setdefault("explicit_seed_status", []).append({"tenant": bind.tenant_id, "status":response.status_code})
                            save()
                        assert response.status_code == 200, response.status_code
                        nodes = response.json()["nodes"]
                        cited = {
                            n["provenance"]["event_id"]
                            for n in nodes.values()
                            if n.get("provenance")
                        }
                        assert {
                            r["event_id"]
                            for r in fixtures[i]
                            if r["event_type"]
                            in {"hr.employment.recorded", "procure.approval.recorded"}
                        } <= cited
                        assert cited.isdisjoint({r["event_id"] for r in fixtures[1 - i]})
                        status = nodes["Employee:EMP-21"]["attributes"]["employment_status"]
                        assert status == ("departed", "active")[i]
                        res["reads"].append(
                            dict(
                                tenant=bind.tenant_id,
                                approval="APR-42",
                                employee_status=status,
                                cited=sorted(cited),
                            )
                        )
                    save()
            finally:
                await gateway._stop()
        finally:

            def clean(tx):
                assert rows(tx, "TenantControl", control) == [new]
                keys = {t: rows(tx, t, c) for t, c in cols.items()}
                assert set(k[0] for k in keys["Events"]) <= ids
                assert all(
                    k[0] == "isolation-probe-20261205"
                    for t in cols
                    if t.startswith("Consumer")
                    for k in keys[t]
                )
                for t, ks in keys.items():
                    if ks:
                        tx.delete(t, KeySet(keys=[list(k) for k in ks]))
                tx.update(
                    "TenantControl",
                    ["control_id", "epoch", "bundle_digest"],
                    [["active", starting_epoch + 2, old[4]]],
                )
                return {t: len(ks) for t, ks in keys.items()}

            res["removed"] = db.run_in_transaction(clean)
            with db.snapshot(multi_use=True) as tx:
                assert all(not rows(tx, t, c) for t, c in cols.items()) and rows(
                    tx, "TenantControl", control
                ) == [(*old[:3], starting_epoch + 2, *old[4:])]
            res["b_cleanup"] = "verified"
            save()
    res["a_cleanup"] = a.evidence
    save()


asyncio.run(main())
