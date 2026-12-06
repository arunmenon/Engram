"""Temporarily bind the existing empty experiment Tenant B, with fenced cleanup."""
import json
from contextlib import asynccontextmanager
from pathlib import Path

from google.cloud import spanner
from google.cloud.spanner_v1 import KeySet

from context_graph.adapters.registry import open_stores
from context_graph.settings import ConsumerSettings, Settings, StorageSettings
from context_graph.tenancy import TenantBinding
from context_graph.workbench.engine import engine_revision
from context_graph.workbench.execution import RunEnvironment, sandbox_source_id
from context_graph.workbench.spanner_pool import DATA_KEYS, OWNER_COLUMNS

ROOT = Path(__file__).resolve().parent


def owner(tx):
    rows = list(tx.execute_sql("SELECT " + ",".join(OWNER_COLUMNS) + " FROM TenantControl"))
    if len(rows) != 1:
        raise RuntimeError("Expected exactly one Tenant B binding")
    return list(rows[0])


def keys(tx):
    return {t: list(tx.execute_sql("SELECT " + ",".join(cols) + " FROM " + t)) for t, cols in DATA_KEYS.items()}


class TenantBExecution:
    @asynccontextmanager
    async def open(self, bundle, trusted_ids):
        name = "engram-tenant-b-20261030"
        baseline = json.loads((ROOT / "hosted-starting-state.json").read_text())["databases"][name]["owner"]
        allowed_ids = {r["event"]["event_id"] for r in json.loads((ROOT / "input-traces.json").read_text()) if r["tenant_alias"] == "B"}
        config = Settings()
        config.spanner.project, config.spanner.instance, config.spanner.database = "portiq-mvp", "engram-experiment", name
        config.spanner.create_if_missing = config.spanner.allow_create_on_instance = False
        config.spanner.check_schema = True
        config.spanner.emulator_host = None
        config.archive.enabled = False
        config.storage = StorageSettings(event_log="spanner", subscription="spanner", graph="spanner", keyword_index="spanner", vector_index="spanner", archive="")
        config.consumer = ConsumerSettings(projection_batch_size=1, block_timeout_ms=50)
        config.ontology.trusted_source_ids = sorted(sandbox_source_id(s) for s in trusted_ids)
        config.ontology.trusted_sources = []
        client = spanner.Client(project=config.spanner.project)
        db = client.instance(config.spanner.instance).database(name)
        def claim(tx):
            old = owner(tx)
            if any(old[i] != baseline[c] for i,c in enumerate(OWNER_COLUMNS) if c != "epoch") or any(keys(tx).values()):
                raise RuntimeError("Tenant B ownership or empty starting state differs")
            binding = TenantBinding(old[0], old[2], old[3]+1, engine_revision(), config.model_dump_json(), bundle)
            tx.update("TenantControl", ["control_id","epoch","bundle_digest"], [["active",binding.epoch,binding.bundle_digest]])
            return old, binding
        old, binding = db.run_in_transaction(claim)
        evidence = {"resource":binding.database_resource,"epoch":binding.epoch,"phase":"running","bundle_digest":binding.bundle_digest}
        try:
            stores = await open_stores(binding.settings(), prepare_ingest=True, bundle=bundle, tenant_binding=binding)
            try:
                yield RunEnvironment(binding.settings(), stores, binding, evidence)
            finally:
                await stores.close()
        finally:
            def clean(tx):
                expected = old.copy()
                expected[3:5] = [binding.epoch,binding.bundle_digest]
                if owner(tx) != expected:
                    raise RuntimeError("Tenant B fence changed")
                data = keys(tx)
                if any(k[0] not in allowed_ids for k in data["Events"]) or any(k[0] != "ingest-177-control" for t in data if t.startswith("Consumer") for k in data[t]):
                    raise RuntimeError("Unexpected Tenant B data; preserving for investigation")
                for table, rows in data.items():
                    if rows:
                        tx.delete(table, KeySet(keys=rows))
                tx.update("TenantControl", ["control_id","epoch","bundle_digest"], [["active",binding.epoch+1,old[4]]])
            db.run_in_transaction(clean)
            with db.snapshot(multi_use=True) as tx:
                restored = old.copy()
                restored[3] = binding.epoch + 1
                if owner(tx) != restored or any(keys(tx).values()):
                    raise RuntimeError("Tenant B cleanup verification failed")
            evidence.update(cleanup="verified",phase="released")
