"""Customer-owned Spanner setup and launch, without experiment harness imports.

Run ``python -m context_graph.deployment --help``. Preparation freezes private
settings once; all processes consume that artifact and verify packaged source.
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import os
import re
import stat
import sys
import tempfile
from contextlib import redirect_stdout
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Any, Literal

import rfc8785
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from context_graph.domain.prompt_revision import PromptRevision  # noqa: TC001 - deployment schema
from context_graph.settings import Settings
from context_graph.tenancy import (
    CredentialGrant,
    Principal,
    TenantBinding,
    TenantCatalog,
    TenantConfigurationError,
)

PORTS = ("event_log", "subscription", "graph", "keyword_index", "vector_index")


class DeploymentError(ValueError):
    """Operator error whose message contains no private configuration values."""


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class TenantSpec(_Strict):
    tenant_id: str
    binding_id: str
    epoch: Literal[1] = 1
    settings: dict[str, Any]
    prompt_revision: PromptRevision | None = Field(default=None, repr=False)


class CredentialSpec(_Strict):
    credential_id: str
    tenant_id: str
    roles: list[Literal["api", "admin"]] = Field(min_length=1)
    source_id: str
    token_env: str

    def principal(self) -> Principal:
        return Principal(self.credential_id, self.tenant_id, frozenset(self.roles), self.source_id)


class Manifest(_Strict):
    version: Literal[1]
    tenants: list[TenantSpec] = Field(min_length=1, max_length=32)
    credentials: list[CredentialSpec] = Field(min_length=1)


class ResolvedTenant(TenantSpec):
    bundle_digest: str


class Resolved(_Strict):
    version: Literal[1]
    runtime_sha256: str
    package_version: str
    tenants: list[ResolvedTenant] = Field(min_length=1, max_length=32)
    credentials: list[CredentialSpec] = Field(min_length=1)


def runtime_identity() -> tuple[str, str]:
    """Hash shipped Python/manifests; does not rely on a caller's version label or Git."""
    root = Path(__file__).resolve().parent
    files = sorted([*root.rglob("*.py"), *root.rglob("*.yaml")])
    if not files:
        raise DeploymentError("Cannot establish installed runtime source identity")
    entries = [
        (str(p.relative_to(root)), hashlib.sha256(p.read_bytes()).hexdigest()) for p in files
    ]
    digest = hashlib.sha256(json.dumps(entries, separators=(",", ":")).encode()).hexdigest()
    try:
        package_version = version("context-graph")
    except PackageNotFoundError:
        package_version = "unavailable (source fingerprint verified separately)"
    return digest, package_version


def _read(path: Path, model: type[Manifest] | type[Resolved]) -> Any:
    try:
        return model.model_validate_json(path.read_bytes())
    except (ValidationError, ValueError) as exc:
        # ValidationError can include secret-bearing input values. Never print it.
        raise DeploymentError("Invalid deployment JSON; check documented fields and types") from exc


def _binding(spec: TenantSpec, digest: str) -> TenantBinding:
    try:
        settings = Settings.model_validate_json(json.dumps(spec.settings))
        if settings.embedding.dimensions != settings.spanner.embedding_dimensions:
            raise DeploymentError("Embedding and Spanner vector dimensions must match")
        return TenantBinding.from_settings(
            spec.tenant_id,
            spec.binding_id,
            spec.epoch,
            settings,
            engine_revision="source-sha256:" + digest,
            prompt_revision=spec.prompt_revision,
        )
    except (ValueError, TypeError, KeyError) as exc:
        raise DeploymentError("Invalid tenant settings or pack configuration") from exc


def _validate_structure(bindings: list[TenantBinding], credentials: list[CredentialSpec]) -> None:
    for name in ("tenant_id", "binding_id", "database_resource"):
        values = [getattr(b, name) for b in bindings]
        if len(set(values)) != len(values):
            raise DeploymentError("Duplicate tenant, binding or database mapping")
    ids = [c.credential_id for c in credentials]
    envs = [c.token_env for c in credentials]
    if len(set(ids)) != len(ids) or len(set(envs)) != len(envs):
        raise DeploymentError("Ambiguous credential references")
    tenants = {b.tenant_id for b in bindings}
    if tenants != {c.tenant_id for c in credentials}:
        raise DeploymentError(
            "Every credential must map to a tenant; every tenant needs credentials"
        )
    for credential in credentials:
        credential.principal()
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", credential.token_env):
            raise DeploymentError("Invalid credential environment-variable name")
    from context_graph.worker.__main__ import CONSUMER_SUBSCRIPTIONS

    for binding in bindings:
        consumer = binding.settings().consumer
        groups = [getattr(consumer, field) for field, _ in CONSUMER_SUBSCRIPTIONS.values()]
        if any(not group.strip() for group in groups) or len(set(groups)) != 5:
            raise DeploymentError("Five distinct nonempty consumer groups required")
    namespaces = [b.archive_namespace for b in bindings if b.archive_namespace is not None]
    for i, first in enumerate(namespaces):
        for second in namespaces[i + 1 :]:
            if first[: len(second)] == second or second[: len(first)] == first:
                raise DeploymentError("Overlapping archive namespaces")


def _require_explicit(spec: TenantSpec) -> None:
    required = {
        "spanner": ("project", "instance", "database"),
        "storage": PORTS,
        "ontology": ("packs", "builtin_packs"),
        "llm": ("model_id",),
        "embedding": ("model_name", "dimensions"),
    }
    if any(
        not isinstance(spec.settings.get(section), dict)
        or any(key not in spec.settings[section] for key in keys)
        for section, keys in required.items()
    ):
        raise DeploymentError(
            "Explicit Spanner, backend, pack, model and embedding selections required"
        )


def write_private_json(path: Path, payload: dict[str, Any]) -> None:
    """Atomically publish a 0600 operator artifact without overwriting any file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix="." + path.name + ".", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(payload, stream, indent=2, sort_keys=True)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        try:
            os.link(temporary, path)
        except FileExistsError as exc:
            raise DeploymentError("Output exists; choose a new output path") from exc
        directory = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    finally:
        os.unlink(temporary)


def _require_real_endpoint() -> None:
    if os.environ.get("SPANNER_EMULATOR_HOST"):
        raise DeploymentError("Customer tenant deployment cannot use SPANNER_EMULATOR_HOST")


def _prompt_snapshot(binding: TenantBinding) -> dict[str, Any]:
    """Allowlist only reproducibility inputs. Never archive the settings object."""
    settings = binding.settings()
    revision = binding.prompt_revision
    return {
        "version": 1,
        "tenant": binding.tenant_id,
        "binding": binding.binding_id,
        "database": binding.database_resource,
        "engine": binding.engine_revision,
        "bundle_digest": binding.bundle_digest,
        "manifest_digest": binding.prompt_manifest_digest,
        "revision": revision.model_dump(mode="json") if revision else None,
        "packs": [p.canonical_json() for p in binding.bundle.registry.packs],
        "model": settings.llm.model_dump(
            include={"model_id", "temperature", "max_tokens", "timeout_seconds", "max_retries"}
        ),
        "intent": settings.intent.model_dump(
            include={"use_llm", "fallback_on_error", "timeout_seconds"}
        ),
        "hyde": settings.hyde.model_dump(
            include={"enabled", "temperature", "max_tokens", "hot_path_timeout_seconds"}
        ),
        "extraction": {
            k: v
            for k, v in settings.ontology.model_dump(mode="json").items()
            if k.startswith("extraction_")
        },
    }


def _snapshot_digest(snapshot: dict[str, Any]) -> str:
    return "sha256:" + hashlib.sha256(rfc8785.dumps(snapshot)).hexdigest()


def _history_path(config: Path, key: str) -> Path:
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", key):
        raise DeploymentError("Invalid prompt archive identifier")
    return config.parent / ".engram-prompts" / (key[7:] + ".json")


def _read_snapshot(config: Path, key: str) -> dict[str, Any]:
    path = _history_path(config, key)
    try:
        if path.parent.is_symlink() or path.parent.stat().st_mode & 0o077:
            raise DeploymentError("Unsafe prompt history directory")
        with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as stream:
            mode = os.fstat(stream.fileno()).st_mode
            if not stat.S_ISREG(mode) or mode & 0o077:
                raise DeploymentError("Unsafe prompt archive")
            data = json.load(stream)
        if isinstance(data, dict) and _snapshot_digest(data) == key:
            return data
    except (OSError, ValueError, TypeError):
        pass
    raise DeploymentError("Prompt archive unavailable or changed")


def _retain_prompt(config: Path, binding: TenantBinding) -> None:
    snapshot = _prompt_snapshot(binding)
    key = _snapshot_digest(snapshot)
    path = _history_path(config, key)
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    if path.parent.is_symlink() or path.parent.stat().st_mode & 0o077:
        raise DeploymentError("Unsafe prompt history directory")
    try:
        write_private_json(path, snapshot)
    except DeploymentError:
        # Concurrent preparation may have published the same content first.
        _read_snapshot(config, key)


def prepare(manifest: Path, output: Path) -> None:
    _require_real_endpoint()
    definition = _read(manifest, Manifest)
    digest, package_version = runtime_identity()
    bindings = []
    tenants = []
    for spec in definition.tenants:
        _require_explicit(spec)
        binding = _binding(spec, digest)
        bindings.append(binding)
        # This private operator artifact contains the exact frozen settings,
        # including legacy settings secrets. Never print or commit its contents.
        tenants.append(
            ResolvedTenant(
                tenant_id=spec.tenant_id,
                binding_id=spec.binding_id,
                epoch=spec.epoch,
                settings=json.loads(binding._settings_json),
                prompt_revision=binding.prompt_revision,
                bundle_digest=binding.bundle_digest,
            )
        )
    _validate_structure(bindings, definition.credentials)
    for binding in bindings:
        if binding.settings().llm.prompt_manifest_digest is not None:
            _retain_prompt(output, binding)
    write_private_json(
        output,
        Resolved(
            version=1,
            runtime_sha256=digest,
            package_version=package_version,
            tenants=tenants,
            credentials=definition.credentials,
        ).model_dump(),
    )


class Deployment:
    def __init__(self, path: Path):
        _require_real_endpoint()
        mode = path.stat().st_mode
        if not stat.S_ISREG(mode) or stat.S_IMODE(mode) & 0o077:
            raise DeploymentError("Resolved configuration must be a private 0400/0600 regular file")
        self._path = path.absolute()
        self.resolved: Resolved = _read(path, Resolved)
        digest, _ = runtime_identity()
        if self.resolved.runtime_sha256 != digest:
            raise DeploymentError("Installed runtime differs from the prepared source fingerprint")
        self.bindings = [_binding(t, digest) for t in self.resolved.tenants]
        _validate_structure(self.bindings, self.resolved.credentials)
        if any(
            b.bundle_digest != t.bundle_digest
            for b, t in zip(self.bindings, self.resolved.tenants, strict=True)
        ):
            raise DeploymentError("Resolved settings or pack contents changed")

        self._configured = {b.tenant_id: b for b in self.bindings}
        self._unavailable: set[str] = set()
        self._archive_keys: dict[str, str] = {}
        for binding in self.bindings:
            if binding.settings().llm.prompt_manifest_digest is not None:
                key = _snapshot_digest(_prompt_snapshot(binding))
                self._archive_keys[binding.tenant_id] = key
                try:
                    _read_snapshot(self._path, key)
                except DeploymentError:
                    self._unavailable.add(binding.tenant_id)
        self.bindings = [b for b in self.bindings if b.tenant_id not in self._unavailable]

    def _review_binding(self, tenant: str) -> TenantBinding:
        if tenant not in self._configured:
            raise DeploymentError("Unknown selected tenant")
        return self._configured[tenant]

    def restore_candidate(self, tenant: str, key: str) -> TenantBinding:
        """Reconstruct for review only. No authority to activate, replay or write."""
        current = self._review_binding(tenant)
        snapshot = _read_snapshot(self._path, key)
        if (
            snapshot.get("tenant") != current.tenant_id
            or snapshot.get("database") != current.database_resource
            or snapshot.get("binding") != current.binding_id
        ):
            raise DeploymentError("Incompatible prompt archive")
        try:
            raw = snapshot["revision"]
            revision = PromptRevision.model_validate(raw) if raw is not None else None
            candidate = current.with_prompt_revision(revision)
            if _snapshot_digest(_prompt_snapshot(candidate)) == key:
                return candidate
        except (ValueError, KeyError, TypeError):
            pass
        raise DeploymentError("Prompt archive requires revalidation")

    def binding(self, tenant: str) -> TenantBinding:
        if tenant in self._unavailable:
            raise DeploymentError("Selected tenant prompt archive unavailable")
        return self._review_binding(tenant)

    def catalog(self) -> TenantCatalog:
        grants = []
        for spec in self.resolved.credentials:
            token = os.environ.get(spec.token_env)
            if token is None:
                raise DeploymentError("Missing credential environment variable: " + spec.token_env)
            grants.append(CredentialGrant.from_token(spec.principal(), token))
        # Check credential collisions across the entire configuration before
        # filtering. A denied token must never authenticate as a healthy tenant.
        catalog = TenantCatalog(tuple(self._configured.values()), tuple(grants))
        if not self._unavailable:
            return catalog
        healthy = tuple(g for g in grants if g.principal.tenant_id not in self._unavailable)
        return TenantCatalog(tuple(self.bindings), healthy)

    def inspect(self) -> dict[str, Any]:
        return {
            "runtime_sha256": self.resolved.runtime_sha256,
            "package_version": self.resolved.package_version,
            "tenants": [
                dict(
                    tenant_id=b.tenant_id,
                    database=b.database_resource,
                    binding_id=b.binding_id,
                    epoch=b.epoch,
                    bundle_digest=b.bundle_digest,
                    packs=[p.name for p in b.bundle.registry.packs],
                    prompt_manifest_digest=b.prompt_manifest_digest,
                    archive_unavailable=b.tenant_id in self._unavailable,
                    prompt_archive_digest=self._archive_keys.get(b.tenant_id),
                    model=b.settings().llm.model_id,
                    unevaluated_override=b.settings().ontology.serve_unevaluated,
                )
                for b in self._configured.values()
            ],
            "credential_env": [s.token_env for s in self.resolved.credentials],
        }


def check_binding(binding: TenantBinding, *, initialize: bool = False) -> dict[str, Any]:
    """Read schema/ownership/delivery state; initialization only bootstraps exact ownership."""
    from context_graph.adapters.spanner.lifecycle import close_database
    from context_graph.adapters.spanner.schema import open_database
    from context_graph.adapters.spanner.tenant_control import TenantFence, verify_control_schema

    database = open_database(binding.settings().spanner)
    try:
        fence = TenantFence.from_binding(binding)
        fence.check_database(database)
        verify_control_schema(database)
        if initialize:
            fence.bootstrap(
                database
            )  # no adoption, epoch transition, schema installation or repair
        with database.snapshot(multi_use=True) as snapshot:
            fence.check(snapshot, operation="read")
            pending = next(iter(snapshot.execute_sql("SELECT COUNT(*) FROM ConsumerDeliveries")))[0]
            dead = next(iter(snapshot.execute_sql("SELECT COUNT(*) FROM ConsumerDeadLetters")))[0]
            groups = [r[0] for r in snapshot.execute_sql("SELECT group_name FROM ConsumerGroups")]
        return dict(
            tenant_id=binding.tenant_id,
            database=binding.database_resource,
            ownership="active-and-matching",
            pending=pending,
            dead_letters=dead,
            registered_groups=sorted(groups),
            scope="schema/ownership/delivery snapshot, not proof that workers are running",
        )
    finally:
        close_database(database)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    prep = commands.add_parser("prepare", help="Freeze private settings once; no cloud calls")
    prep.add_argument("--manifest", required=True, type=Path)
    prep.add_argument("--output", required=True, type=Path)
    restore = commands.add_parser(
        "check-prompt-restore", help="Validate a retained prompt without activation"
    )
    restore.add_argument("--config", required=True, type=Path)
    restore.add_argument("--tenant", required=True)
    restore.add_argument("--archive-digest", required=True)
    for command in ("inspect", "schema", "initialize", "check", "serve", "worker"):
        sub = commands.add_parser(command)
        sub.add_argument("--config", required=True, type=Path)
        if command in {"schema", "initialize", "worker"}:
            sub.add_argument("--tenant", required=True)
        if command == "initialize":
            sub.add_argument("--confirm-database", required=True)
        if command == "serve":
            sub.add_argument("--host", default="127.0.0.1")
            sub.add_argument("--port", type=int, default=8000)
        if command == "worker":
            from context_graph.worker.__main__ import VALID_CONSUMERS

            sub.add_argument("--consumer", choices=VALID_CONSUMERS, required=True)
    args = parser.parse_args()
    try:
        if args.command == "prepare":
            prepare(args.manifest, args.output)
            print("Private resolved configuration created; use it for every process")
            return
        # Pack loading can emit warnings via structlog. Reserve stdout for CLI data.
        with redirect_stdout(sys.stderr):
            deployment = Deployment(args.config)
        if args.command == "inspect":
            print(json.dumps(deployment.inspect(), indent=2))
        elif args.command == "check-prompt-restore":
            current = deployment._review_binding(args.tenant)
            candidate = deployment.restore_candidate(args.tenant, args.archive_digest)

            def extraction(binding: TenantBinding) -> dict[str | None, str]:
                revision = binding.prompt_revision
                return (
                    {
                        step.pack: step.render("")
                        for step in revision.steps
                        if step.step == "extraction"
                    }
                    if revision
                    else {}
                )

            print(
                json.dumps(
                    {
                        "tenant": current.tenant_id,
                        "current_digest": current.prompt_manifest_digest,
                        "candidate_digest": candidate.prompt_manifest_digest,
                        "activated": False,
                        "extraction_changed": extraction(current) != extraction(candidate),
                        "graph_effect": "Graph unchanged. Review replay if extraction changed.",
                    },
                    indent=2,
                )
            )
        elif args.command == "schema":
            from context_graph.adapters.spanner.schema import schema_statements
            from context_graph.adapters.spanner.tenant_control import TENANT_CONTROL_DDL

            binding = deployment.binding(args.tenant)
            print(
                ";\n\n".join(
                    [
                        *schema_statements(binding.settings().spanner.embedding_dimensions),
                        TENANT_CONTROL_DDL,
                    ]
                )
                + ";"
            )
        elif args.command == "initialize":
            binding = deployment.binding(args.tenant)
            if args.confirm_database != binding.database_resource:
                raise DeploymentError("Confirmation does not match the selected database resource")
            print(json.dumps(check_binding(binding, initialize=True)))
        elif args.command == "check":
            if deployment._unavailable:
                raise DeploymentError("Unavailable prompt archives. Inspect tenant status.")
            print(json.dumps([check_binding(b) for b in deployment.bindings], indent=2))
        elif args.command == "serve":
            import uvicorn

            from context_graph.api.tenants import create_tenant_app

            uvicorn.run(create_tenant_app(deployment.catalog()), host=args.host, port=args.port)
        else:
            from context_graph.worker.__main__ import run_worker

            binding = deployment.binding(args.tenant)
            asyncio.run(run_worker(args.consumer, tenant_binding=binding))
    except (DeploymentError, TenantConfigurationError) as exc:
        parser.exit(1, str(exc) + "\n")
    except Exception as exc:
        # SDK/provider errors can contain request data. Return a failure without
        # dumping the private settings or credentials; inspection names the target.
        parser.exit(
            1,
            f"{type(exc).__name__}: deployment operation failed; check credentials, "
            "schema and ownership on the inspected target\n",
        )


if __name__ == "__main__":
    main()
