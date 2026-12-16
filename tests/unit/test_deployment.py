"""Customer target selection and fail-closed operator contracts; no cloud proof."""

import json
import os
import sys
from unittest.mock import MagicMock, patch

import pytest

from context_graph import deployment as operator
from context_graph.adapters.registry import open_stores
from context_graph.adapters.spanner.tenant_control import TenantFenceError
from context_graph.tenancy import TenantAuthorizationError, TenantConfigurationError
from tests.unit.test_tenant_store_binding import Database


def manifest():
    return dict(
        version=1,
        tenants=[
            dict(
                tenant_id="customer-a",
                binding_id="customer-a-v1",
                settings=dict(
                    spanner=dict(
                        project="customer-project",
                        instance="customer-instance",
                        database="customer-a",
                    ),
                    storage=dict.fromkeys(operator.PORTS, "spanner"),
                    ontology=dict(packs=[], builtin_packs=[]),
                    llm=dict(model_id="gpt-6-luna"),
                    embedding=dict(model_name="all-MiniLM-L6-v2", dimensions=384),
                    archive=dict(enabled=False),
                ),
            )
        ],
        credentials=[
            dict(
                credential_id="producer-a",
                tenant_id="customer-a",
                roles=["api"],
                source_id="customer-producer",
                token_env="CUSTOMER_A_TOKEN",
            )
        ],
    )


@pytest.fixture
def prepared(tmp_path, monkeypatch):
    monkeypatch.delenv("SPANNER_EMULATOR_HOST", raising=False)
    source = tmp_path / "manifest.json"
    target = tmp_path / "customer.engram-resolved.json"
    source.write_text(json.dumps(manifest()))
    operator.prepare(source, target)
    return source, target


def test_prepare_has_no_sdk_calls_and_pins_private_settings(prepared, monkeypatch):
    _, path = prepared
    original = operator.Deployment(path)
    expected = original.bindings[0].bundle_digest
    monkeypatch.setenv("CG_SPANNER_PROJECT", "unrelated-project")
    monkeypatch.setenv("CG_LLM_MODEL_ID", "unrelated-model")
    monkeypatch.setenv("CG_STORAGE_GRAPH", "redis")
    again = operator.Deployment(path)
    assert again.bindings[0].bundle_digest == expected
    assert again.bindings[0].settings().spanner.project == "customer-project"
    assert again.bindings[0].settings().llm.model_id == "gpt-6-luna"
    assert os.stat(path).st_mode & 0o777 == 0o600


def test_atomic_prepare_refuses_overwrite_without_changing_original(prepared):
    source, target = prepared
    before = target.read_bytes()
    with pytest.raises(operator.DeploymentError, match="exists"):
        operator.prepare(source, target)
    assert target.read_bytes() == before
    assert not list(target.parent.glob(".customer.engram-resolved.json.*"))


def test_private_file_and_source_drift_refused(prepared, monkeypatch):
    _, target = prepared
    target.chmod(0o644)
    with pytest.raises(operator.DeploymentError, match="private"):
        operator.Deployment(target)
    target.chmod(0o600)
    monkeypatch.setattr(operator, "runtime_identity", lambda: ("different-runtime", "test"))
    with pytest.raises(operator.DeploymentError, match="runtime differs"):
        operator.Deployment(target)


def test_resolved_setting_or_pack_drift_refused(prepared):
    _, target = prepared
    data = json.loads(target.read_text())
    data["tenants"][0]["settings"]["spanner"]["database"] = "unrelated-database"
    target.write_text(json.dumps(data))
    with pytest.raises(operator.DeploymentError, match="settings or pack"):
        operator.Deployment(target)


def test_token_refs_resolve_only_for_catalog_and_rotate_without_rebinding(prepared, monkeypatch):
    _, target = prepared
    deployment = operator.Deployment(target)
    monkeypatch.delenv("CUSTOMER_A_TOKEN", raising=False)
    with pytest.raises(operator.DeploymentError, match="Missing credential"):
        deployment.catalog()
    first, second = "first-customer-token-123", "rotated-customer-token-456"
    monkeypatch.setenv("CUSTOMER_A_TOKEN", first)
    before = deployment.bindings[0].bundle_digest
    assert deployment.catalog().authenticate(first).tenant_id == "customer-a"
    monkeypatch.setenv("CUSTOMER_A_TOKEN", second)
    catalog = deployment.catalog()
    assert catalog.authenticate(second).tenant_id == "customer-a"
    with pytest.raises(TenantAuthorizationError):
        catalog.authenticate(first)
    assert deployment.bindings[0].bundle_digest == before
    assert first not in target.read_text() and second not in json.dumps(deployment.inspect())


@pytest.mark.parametrize(
    "mutation",
    [
        lambda m: m.update(unrecognized="secret-value-do-not-print"),
        lambda m: m["tenants"][0]["settings"]["spanner"].pop("project"),
        lambda m: m["tenants"][0]["settings"]["storage"].update(graph="memory"),
        lambda m: m["tenants"][0]["settings"]["spanner"].update(check_schema=False),
        lambda m: m["tenants"][0]["settings"]["spanner"].update(create_if_missing=True),
        lambda m: m["tenants"][0]["settings"]["spanner"].update(emulator_host="localhost:9010"),
        lambda m: m["tenants"][0]["settings"]["embedding"].update(dimensions=768),
        lambda m: m["credentials"][0].update(roles=["superuser"]),
        lambda m: m["credentials"][0].update(tenant_id="unknown"),
        lambda m: m["credentials"][0].update(token_env="not-an-env-name"),
    ],
)
def test_invalid_manifest_refused_before_cloud(tmp_path, mutation, monkeypatch):
    monkeypatch.delenv("SPANNER_EMULATOR_HOST", raising=False)
    data = manifest()
    mutation(data)
    path = tmp_path / "bad.json"
    path.write_text(json.dumps(data))
    with patch("google.cloud.spanner.Client") as client:
        with pytest.raises((operator.DeploymentError, TenantConfigurationError)):
            operator.prepare(path, tmp_path / "bad.engram-resolved.json")
        client.assert_not_called()


def test_unknown_nested_setting_and_duplicates_are_refused(tmp_path):
    source = tmp_path / "manifest.json"
    data = manifest()
    data["tenants"][0]["settings"]["spanner"]["wrong_field"] = "private-data"
    source.write_text(json.dumps(data))
    with pytest.raises(operator.DeploymentError):
        operator.prepare(source, tmp_path / "one.json")
    data = manifest()
    data["tenants"].append(data["tenants"][0].copy())
    source.write_text(json.dumps(data))
    with pytest.raises(operator.DeploymentError, match="Duplicate"):
        operator.prepare(source, tmp_path / "two.json")


def test_ambient_emulator_never_redirects_customer_binding(prepared, monkeypatch):
    source, target = prepared
    monkeypatch.setenv("SPANNER_EMULATOR_HOST", "localhost:9010")
    with pytest.raises(operator.DeploymentError, match="EMULATOR"):
        operator.Deployment(target)
    with pytest.raises(operator.DeploymentError, match="EMULATOR"):
        operator.prepare(source, target.with_name("another.json"))


async def test_all_five_ports_share_the_selected_customer_handle(prepared):
    binding = operator.Deployment(prepared[1]).bindings[0]
    database = Database(binding)
    with (
        patch(
            "context_graph.adapters.spanner.schema.open_database", return_value=database
        ) as opener,
        patch("context_graph.adapters.spanner.lifecycle.close_database") as close,
    ):
        stores = await open_stores(binding.settings(), tenant_binding=binding)
        try:
            assert opener.call_args.args[0].project == "customer-project"
            assert stores.event_log.database is database
            assert stores.graph._database is database
            assert stores.subscription("custom-group", "worker")._database is database
            assert stores.keyword_index._event_log is stores.event_log
            assert stores.vector_index._graph_store is stores.graph
        finally:
            await stores.close()
        close.assert_called_once_with(database)


def test_google_sdk_uses_configured_project_instance_database_and_adc(prepared):
    from context_graph.adapters.spanner.schema import open_database

    settings = operator.Deployment(prepared[1]).bindings[0].settings().spanner
    with (
        patch("google.cloud.spanner.Client") as client,
        patch("context_graph.adapters.spanner.lifecycle.prepare_cleanup"),
        patch("context_graph.adapters.spanner.schema.schema_differences", return_value=[]),
    ):
        client.return_value.instance.return_value.database.return_value.exists.return_value = True
        database = open_database(settings)
        client.assert_called_once_with(project="customer-project")  # ADC, no pilot token injection
        client.return_value.instance.assert_called_once_with("customer-instance")
        assert client.return_value.instance.return_value.database.call_args.args == ("customer-a",)
        assert database is client.return_value.instance.return_value.database.return_value


async def test_api_and_worker_refuse_same_mismatched_owner_and_close(prepared, monkeypatch):
    from context_graph.api.tenants import create_tenant_app
    from context_graph.worker.__main__ import _build_consumer

    deployment = operator.Deployment(prepared[1])
    binding = deployment.bindings[0]
    database = Database(binding)
    database.row[3] += 1
    monkeypatch.setenv("CUSTOMER_A_TOKEN", "customer-owner-test-token-1234")
    with (
        patch("context_graph.adapters.spanner.schema.open_database", return_value=database),
        patch("context_graph.adapters.spanner.lifecycle.close_database") as close,
        patch("context_graph.adapters.embedding.service.SentenceTransformerEmbedder"),
        patch("context_graph.adapters.llm.client.LLMExtractionClient"),
    ):
        with pytest.raises(TenantFenceError):
            await create_tenant_app(deployment.catalog())._start()
        with pytest.raises(TenantFenceError):
            await _build_consumer("projection", binding.settings(), tenant_binding=binding)
        assert close.call_count == 2


def test_initialize_requires_exact_confirmation_before_database_open(prepared, monkeypatch):
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "deploy",
            "initialize",
            "--config",
            str(prepared[1]),
            "--tenant",
            "customer-a",
            "--confirm-database",
            "wrong",
        ],
    )
    with patch.object(operator, "check_binding") as check:
        with pytest.raises(SystemExit) as error:
            operator.main()
        assert error.value.code == 1
        check.assert_not_called()


def test_bootstrap_is_nonadopting_and_failure_closes_handle(prepared):
    binding = operator.Deployment(prepared[1]).bindings[0]
    database = MagicMock(name="customer-database")
    database.name = binding.database_resource
    with (
        patch("context_graph.adapters.spanner.schema.open_database", return_value=database),
        patch("context_graph.adapters.spanner.tenant_control.verify_control_schema"),
        patch(
            "context_graph.adapters.spanner.tenant_control.TenantFence.bootstrap",
            side_effect=TenantFenceError("Populated tenant database requires explicit adoption"),
        ) as boot,
        patch("context_graph.adapters.spanner.lifecycle.close_database") as close,
    ):
        with pytest.raises(TenantFenceError):
            operator.check_binding(binding, initialize=True)
        boot.assert_called_once_with(database)
        close.assert_called_once_with(database)
        database.update_ddl.assert_not_called()


def test_inspection_and_cli_errors_never_print_credentials(prepared, monkeypatch, capsys):
    secret = "do-not-print-token-123456"
    monkeypatch.setenv("CUSTOMER_A_TOKEN", secret)
    monkeypatch.setattr(sys, "argv", ["deploy", "inspect", "--config", str(prepared[1])])
    operator.main()
    assert secret not in capsys.readouterr().out
    monkeypatch.setattr(sys, "argv", ["deploy", "check", "--config", str(prepared[1])])
    with (
        patch.object(operator, "check_binding", side_effect=PermissionError(secret)),
        pytest.raises(SystemExit),
    ):
        operator.main()
    output = capsys.readouterr()
    assert secret not in output.out + output.err
    assert "PermissionError" in output.err


@pytest.mark.parametrize("command", ["serve", "worker", "schema"])
def test_operator_delegates_same_resolved_binding(prepared, monkeypatch, capsys, command):
    _, target = prepared
    monkeypatch.setenv("CUSTOMER_A_TOKEN", "operator-producer-token-123")
    args = ["deployment", command, "--config", str(target)]
    if command != "serve":
        args += ["--tenant", "customer-a"]
    if command == "worker":
        args += ["--consumer", "projection"]
    monkeypatch.setattr(sys, "argv", args)
    if command == "serve":
        with patch("uvicorn.run") as launch:
            operator.main()
            assert launch.call_args.kwargs == {"host": "127.0.0.1", "port": 8000}
    elif command == "worker":
        from unittest.mock import AsyncMock

        with patch("context_graph.worker.__main__.run_worker", new_callable=AsyncMock) as launch:
            operator.main()
            assert launch.call_args.args == ("projection",)
            binding = launch.call_args.kwargs["tenant_binding"]
            assert binding.settings().spanner.project == "customer-project"
    else:
        operator.main()
        ddl = capsys.readouterr().out
        assert "CREATE TABLE Events" in ddl
        assert "Tenant" in ddl


def test_duplicate_consumer_groups_refused(tmp_path, monkeypatch):
    monkeypatch.delenv("SPANNER_EMULATOR_HOST", raising=False)
    data = manifest()
    data["tenants"][0]["settings"]["consumer"] = {
        "group_projection": "shared",
        "group_enrichment": "shared",
    }
    source = tmp_path / "manifest.json"
    source.write_text(json.dumps(data))
    with pytest.raises(operator.DeploymentError, match="distinct"):
        operator.prepare(source, tmp_path / "private.engram-resolved.json")


def test_prepared_prompt_revision_survives_restart_and_rejects_tampering(prepared, tmp_path):
    from context_graph.domain.prompt_revision import PromptRevision, StepGuidance

    source, initial = prepared
    original = operator.Deployment(initial).binding("customer-a")
    revision = PromptRevision(
        tenant_id="customer-a",
        revision="v2",
        steps=(StepGuidance(step="intent", guidance="Prioritize incident chronology"),),
    )
    data = manifest()
    tenant = data["tenants"][0]
    tenant["prompt_revision"] = revision.model_dump(mode="json")
    pin = revision.digest(original.prompt_manifest_digest)
    tenant["settings"]["llm"]["prompt_manifest_digest"] = pin
    source.write_text(json.dumps(data))
    target = tmp_path / "pinned.json"
    operator.prepare(source, target)
    for _ in range(2):
        bound = operator.Deployment(target).binding("customer-a")
        assert bound.prompt_revision == revision
        assert bound.prompt_manifest_digest == pin
    frozen = json.loads(target.read_text())
    frozen["tenants"][0]["prompt_revision"]["steps"][0]["guidance"] = "altered"
    target.write_text(json.dumps(frozen))
    with pytest.raises(operator.DeploymentError):
        operator.Deployment(target)


@pytest.mark.parametrize("pack", ["pdlc", "procurement_ops"])
def test_retained_prompt_candidates_are_private_and_scoped(
    prepared, tmp_path, pack, monkeypatch, capsys
):
    from context_graph.domain.prompt_revision import PromptRevision, StepGuidance

    source, _ = prepared
    data = manifest()
    tenant = data["tenants"][0]
    settings = tenant["settings"]
    settings["ontology"].update(packs=[pack], pack_dirs=["docs/examples/procurement"])
    source.write_text(json.dumps(data))
    baseline = tmp_path / "baseline.json"
    operator.prepare(source, baseline)
    base = operator.Deployment(baseline).binding("customer-a")
    assert not (tmp_path / ".engram-prompts").exists()

    def prepare_revision(label):
        revision = (
            None
            if label == "default"
            else PromptRevision(
                tenant_id="customer-a",
                revision=label,
                steps=(StepGuidance(step="intent", guidance="private-" + label),)
                + (
                    (StepGuidance(step="extraction", pack="pdlc", guidance="private-" + label),)
                    if pack == "pdlc"
                    else ()
                ),
            )
        )
        candidate = base.with_prompt_revision(revision)
        tenant["prompt_revision"] = revision.model_dump(mode="json") if revision else None
        settings["llm"]["prompt_manifest_digest"] = candidate.prompt_manifest_digest
        source.write_text(json.dumps(data))
        path = tmp_path / f"{label}.json"
        operator.prepare(source, path)
        deployment = operator.Deployment(path)
        record = deployment.inspect()["tenants"][0]
        assert "private-" not in repr(record)
        assert record["prompt_manifest_digest"] == candidate.prompt_manifest_digest
        return path, candidate, record["prompt_archive_digest"]

    _, default, default_key = prepare_revision("default")
    _, prior, key = prepare_revision("first")
    latest, current, _ = prepare_revision("second")
    deployment = operator.Deployment(latest)
    assert deployment.restore_candidate("customer-a", key).bundle_digest == prior.bundle_digest
    assert (
        deployment.restore_candidate("customer-a", default_key).bundle_digest
        == default.bundle_digest
    )
    assert deployment.binding("customer-a").bundle_digest == current.bundle_digest
    before = latest.read_bytes()
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "deploy",
            "check-prompt-restore",
            "--config",
            str(latest),
            "--tenant",
            "customer-a",
            "--archive-digest",
            key,
        ],
    )
    capsys.readouterr()
    operator.main()
    output = capsys.readouterr().out
    assert output.startswith("{"), output[:300]
    report = json.loads(output)
    assert report["candidate_digest"] == prior.prompt_manifest_digest
    assert report["current_digest"] == current.prompt_manifest_digest
    assert report["activated"] is False
    assert report["extraction_changed"] == (pack == "pdlc")
    assert "private-" not in repr(report)
    assert latest.read_bytes() == before
    archive = tmp_path / ".engram-prompts" / (key.removeprefix("sha256:") + ".json")
    assert archive.stat().st_mode & 0o777 == 0o600
    assert "CUSTOMER_A_TOKEN" not in archive.read_text()
    assert "settings" not in json.loads(archive.read_text())
    for bad_key in ("../first.json", "sha256:" + "f" * 64):
        with pytest.raises(operator.DeploymentError):
            deployment.restore_candidate("customer-a", bad_key)

    for field in ("tenant_id", "database", "model_id"):
        other = manifest()
        spec = other["tenants"][0]
        spec["settings"]["ontology"] = settings["ontology"]
        if field == "tenant_id":
            spec[field] = other["credentials"][0][field] = "customer-b"
        elif field == "database":
            spec["settings"]["spanner"][field] = "customer-b"
        else:
            spec["settings"]["llm"][field] = "different-model"
        source.write_text(json.dumps(other))
        path = tmp_path / (field + ".json")
        operator.prepare(source, path)
        with pytest.raises(operator.DeploymentError):
            operator.Deployment(path).restore_candidate(spec["tenant_id"], key)

    moved = archive.rename(tmp_path / "away.json")
    with pytest.raises(operator.DeploymentError):
        operator.Deployment(tmp_path / "first.json").binding("customer-a")
    damaged = operator.Deployment(tmp_path / "first.json")
    assert damaged.inspect()["tenants"][0]["archive_unavailable"]
    assert (
        damaged.restore_candidate("customer-a", default_key).bundle_digest == default.bundle_digest
    )
    archive.symlink_to(moved)
    with pytest.raises(operator.DeploymentError):
        deployment.restore_candidate("customer-a", key)
    archive.unlink()
    moved.rename(archive)
    archive.chmod(0o644)
    with pytest.raises(operator.DeploymentError):
        deployment.restore_candidate("customer-a", key)
    archive.chmod(0o600)
    archive.write_text(archive.read_text().replace("private-first", "altered"))
    with pytest.raises(operator.DeploymentError):
        deployment.restore_candidate("customer-a", key)
    with pytest.raises(operator.DeploymentError):
        operator.Deployment(tmp_path / "first.json").binding("customer-a")


def test_unavailable_archive_isolated_from_other_tenants(prepared, tmp_path, monkeypatch):
    source, _ = prepared
    data = manifest()
    tenant = data["tenants"][0]
    tenant["settings"]["ontology"]["packs"] = ["pdlc"]
    source.write_text(json.dumps(data))
    initial = tmp_path / "initial.json"
    operator.prepare(source, initial)
    pin = operator.Deployment(initial).binding("customer-a").prompt_manifest_digest
    tenant["settings"]["llm"]["prompt_manifest_digest"] = pin
    other = manifest()
    b = other["tenants"][0]
    b.update(tenant_id="customer-b", binding_id="binding-b")
    b["settings"]["spanner"]["database"] = "customer-b"
    b["settings"]["ontology"].update(
        packs=["procurement_ops"], pack_dirs=["docs/examples/procurement"]
    )
    data["tenants"].append(b)
    data["credentials"].append(
        dict(
            data["credentials"][0],
            tenant_id="customer-b",
            credential_id="producer-b",
            token_env="CUSTOMER_B_TOKEN",
        )
    )
    source.write_text(json.dumps(data))
    both = tmp_path / "both.json"
    operator.prepare(source, both)
    (archive,) = (tmp_path / ".engram-prompts").glob("*.json")
    archive.rename(tmp_path / "unavailable.json")
    deployment = operator.Deployment(both)
    assert deployment.binding("customer-b").tenant_id == "customer-b"
    with pytest.raises(operator.DeploymentError):
        deployment.binding("customer-a")
    monkeypatch.setenv("CUSTOMER_A_TOKEN", "a" * 48)
    monkeypatch.setenv("CUSTOMER_B_TOKEN", "b" * 48)
    catalog = deployment.catalog()
    assert catalog.authenticate("b" * 48).tenant_id == "customer-b"
    with pytest.raises(TenantAuthorizationError):
        catalog.authenticate("a" * 48)
    monkeypatch.setenv("CUSTOMER_B_TOKEN", "a" * 48)
    with pytest.raises(TenantConfigurationError):
        deployment.catalog()
