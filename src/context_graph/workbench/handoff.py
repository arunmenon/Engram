"""Approved pack handoff, distinct from the draft preview export.

The preview export returns whatever pack a draft holds. A handoff package exists
only for a currently approved draft and names the approval, the evaluation inputs
and the engine build it was approved on.

Two checks are available to whoever receives a package:

* ``check_package`` (also ``python -m context_graph.workbench.handoff verify FILE``)
  recomputes the digests inside the file and compares the engine build. It needs no
  access to the workbench. The digests are unkeyed, so this detects edits and
  truncation, not a deliberately forged file.
* ``POST /admin/tenants/{draft_id}/handoff/verify`` asks the workbench that holds
  the draft whether the package equals what it would issue now. That is the
  authoritative answer to "is this still the approved pack".

Neither check activates or deploys anything.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

import yaml
from pydantic import ValidationError

from context_graph.workbench.engine import digest, engine_revision
from context_graph.workbench.groups import describe, group_review
from context_graph.workbench.models import Content, OntologyGroup
from context_graph.workbench.sandbox import evaluation_artifact

KIND = "engram.approved-pack-handoff"
# Version 2 added the composition (roots, existing packs), trusted producers, validated
# bundle digest, approved input digest and sandbox backend to the sealed body.
VERSION = 2

_TEXT_FIELDS = (
    "kind",
    "draft_id",
    "approved_by",
    "approval_digest",
    "engine_revision",
    "pack_name",
    "pack_sha256",
    "eval_sha256",
    "pack_yaml",
    "eval_yaml",
    "bundle_digest",
    "input_digest",
    "sandbox_backend",
    "activation",
    "handoff_digest",
)
_LIST_FIELDS = ("roots", "existing_packs", "trusted_ids")
_PACKAGE_FIELDS = frozenset(
    {*_TEXT_FIELDS, *_LIST_FIELDS, "version", "approved_revision", "pack_version"}
)


class HandoffError(ValueError):
    """The draft cannot be handed off as approved; the message says why."""


def approval_digest(record: dict[str, Any]) -> str:
    """Digest of everything an approval covers. Computed at approval and again here."""
    return digest({key: record[key] for key in ("content", "proposal", "validation", "sandbox")})


def check_package(package: Any, engine: str | None = None) -> list[str]:
    """Version four wraps a sealed pack with frozen, reproducible dependencies."""
    from context_graph.workbench.inheritance import rebuild, verify_snapshot

    if not isinstance(package, dict) or package.get("version") != 4:
        return _check_base(package, engine)
    if type(package["version"]) is not int or not verify_snapshot(package):
        return ["Invalid inherited pack metadata"]
    body = dict(package)
    if body.pop("handoff_digest", None) != _seal(body):
        return ["The package was changed after it was issued"]
    try:
        rebuild(package)
    except (KeyError, AttributeError, TypeError, ValueError, RecursionError, yaml.YAMLError):
        return ["Cannot rebuild the approved bundle from the inherited definitions"]
    del body["dependency_snapshots"]
    body["version"] = body.pop("base_handoff_version", None)
    del body["inherited"]
    return _check_base({**body, "handoff_digest": _seal(body)}, engine)


def _sha256(text: str) -> str:
    return "sha256:" + hashlib.sha256(text.encode()).hexdigest()


def _seal(body: dict[str, Any]) -> str:
    return "sha256:" + digest(body)


def build(record: dict[str, Any], engine: str) -> dict[str, Any]:
    from context_graph.workbench.inheritance import rebuild, verify_snapshot

    package = _base_package(record, engine)
    pins = record["content"].get("pack_pins")
    if not pins:
        return package
    items = record["validation"].get("inherited")
    package.update(
        base_handoff_version=package["version"],
        version=4,
        inherited=items,
        dependency_snapshots=record["validation"].get("dependency_snapshots"),
    )
    if not verify_snapshot(package) or {k: v["pin"] for k, v in items.items()} != pins:
        raise HandoffError("Revalidate inherited definitions before handoff")
    try:
        rebuild(package)
    except (
        KeyError,
        AttributeError,
        TypeError,
        ValueError,
        RecursionError,
        yaml.YAMLError,
    ) as error:
        raise HandoffError("Check the inherited bundle before handoff") from error
    package.pop("handoff_digest")
    return {**package, "handoff_digest": _seal(package)}


def _base_package(record: dict[str, Any], engine: str) -> dict[str, Any]:
    """Return the handoff package, or refuse if the approval is absent or not current."""
    approval = record.get("approval")
    pack = (record.get("proposal") or {}).get("pack")
    if not approval:
        raise HandoffError("This draft is not approved")
    if not isinstance(record.get("content"), dict):
        raise HandoffError("The approved draft has no inputs")
    if not pack or not record.get("validation") or not record.get("sandbox"):
        raise HandoffError("The approved draft has no validated, tested pack")
    if approval.get("digest") != approval_digest(record):
        raise HandoffError("The draft changed after it was approved")
    if not record["validation"].get("passed"):
        raise HandoffError("The approved draft did not pass validation")
    if not record["sandbox"].get("passed"):
        raise HandoffError("The approved draft's examples did not pass")
    input_digest = digest(record["content"])
    for stage in ("validation", "sandbox"):
        if record[stage].get("engine_revision") != engine:
            raise HandoffError(f"The {stage} result was produced by a different engine build")
        if record[stage].get("input_digest") != input_digest:
            raise HandoffError(f"The {stage} result was produced for different inputs")
    bundle_digest = record["validation"].get("bundle_digest")
    sandbox_backend = record["sandbox"].get("backend")
    if not isinstance(bundle_digest, str) or not isinstance(sandbox_backend, str):
        raise HandoffError("The approved draft's results do not name the tested bundle")
    try:
        content = Content.model_validate(record["content"])
    except ValidationError as exc:
        raise HandoffError("The approved draft's inputs are not valid") from exc
    name = pack["pack"]["name"]
    pack_yaml = yaml.safe_dump(pack, sort_keys=False)
    eval_yaml = yaml.safe_dump(evaluation_artifact(content, name), sort_keys=False)
    body: dict[str, Any] = {
        "kind": KIND,
        "version": VERSION,
        "draft_id": record["id"],
        "approved_revision": approval["revision"],
        "approved_by": approval["operator"],
        "approval_digest": approval["digest"],
        "engine_revision": engine,
        "pack_name": name,
        "pack_version": pack["pack"].get("version"),
        "pack_sha256": _sha256(pack_yaml),
        "eval_sha256": _sha256(eval_yaml),
        "pack_yaml": pack_yaml,
        "eval_yaml": eval_yaml,
        "roots": list(content.roots),
        "existing_packs": list(content.existing_packs),
        "trusted_ids": list(content.trusted_ids),
        "bundle_digest": bundle_digest,
        "input_digest": input_digest,
        "sandbox_backend": sandbox_backend,
        "activation": "not_requested",
    }
    if record["proposal"].get("groups"):
        info = group_review(record)
        if info["problems"]:
            raise HandoffError("Resolve the group assignments first")
        body["version"] = 3
        body["ontology_groups"] = {
            "groups": info["groups"],
            "links": info["links"],
            "sources": {s.id: s.name for s in content.sources},
        }
    return {**body, "handoff_digest": _seal(body)}


def _check_base(package: Any, engine: str | None = None) -> list[str]:
    """Problems found in the file itself. An empty list means it is internally consistent."""
    if not isinstance(package, dict) or package.get("kind") != KIND:
        return ["Not an approved pack handoff (a draft preview export is not one)"]
    version = package.get("version")
    if type(version) is not int or version not in (VERSION, 3):
        return ["Unsupported handoff version"]
    shape_problems = _shape_problems(package)
    if shape_problems:
        return shape_problems
    problems = []
    body = {key: value for key, value in package.items() if key != "handoff_digest"}
    if package["handoff_digest"] != _seal(body):
        problems.append("The package was changed after it was issued")
    for field, source in (("pack_sha256", "pack_yaml"), ("eval_sha256", "eval_yaml")):
        text = package.get(source)
        if not isinstance(text, str) or package.get(field) != _sha256(text):
            problems.append(f"{source} does not match its recorded digest")
    if engine is not None and package.get("engine_revision") != engine:
        problems.append("The package was approved on a different engine build")
    return problems


def _shape_problems(package: dict[str, Any]) -> list[str]:
    """Field set and types, checked before any digest so later reads cannot fail."""
    missing = sorted(_PACKAGE_FIELDS - package.keys())
    problems: list[str] = []
    extra = {"ontology_groups"} if package["version"] == 3 else set()
    unexpected = sorted(package.keys() - _PACKAGE_FIELDS - extra, key=str)
    if extra:
        metadata = package.get("ontology_groups")
        try:
            if not isinstance(metadata, dict):
                raise ValueError
            if (
                set(metadata) != {"groups", "links", "sources"}
                or not isinstance(metadata["groups"], list)
                or len(metadata["groups"]) > 40
            ):
                raise ValueError
            if not isinstance(metadata["sources"], dict) or not all(
                isinstance(n, str) and n.strip() for n in metadata["sources"].values()
            ):
                raise ValueError
            groups = [OntologyGroup.model_validate(g).model_dump() for g in metadata["groups"]]
            if not groups or not isinstance(metadata["sources"], dict):
                raise ValueError
            info = describe(groups, yaml.safe_load(package["pack_yaml"]), set(metadata["sources"]))
            if info["problems"] or info["links"] != metadata["links"]:
                raise ValueError
        except (KeyError, TypeError, ValueError, AttributeError, RecursionError, yaml.YAMLError):
            problems.append("Invalid ontology group metadata")
    if missing:
        problems.append("Missing fields: " + ", ".join(missing))
    if unexpected:
        problems.append("Unexpected fields: " + ", ".join(map(str, unexpected)))
    if problems:
        return problems
    for field in _TEXT_FIELDS:
        if not isinstance(package[field], str) or not package[field]:
            problems.append(f"{field} must be a non-empty string")
    for field in _LIST_FIELDS:
        values = package[field]
        if not isinstance(values, list) or not all(isinstance(item, str) for item in values):
            problems.append(f"{field} must be a list of strings")
    revision = package["approved_revision"]
    if isinstance(revision, bool) or not isinstance(revision, int) or revision < 1:
        problems.append("approved_revision must be a positive integer")
    if package["pack_version"] is not None and not isinstance(package["pack_version"], str):
        problems.append("pack_version must be a string or null")
    if package["activation"] != "not_requested":
        problems.append("activation must be not_requested; a handoff never activates a pack")
    return problems


def matches_current(package: Any, record: dict[str, Any], engine: str) -> list[str]:
    """Problems when comparing a package with what this workbench would issue now."""
    problems = check_package(package, engine)
    try:
        current = build(record, engine)
    except HandoffError as exc:
        return [*problems, str(exc)]
    if not problems and package != current:
        problems.append("The package does not match the currently approved draft")
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check an approved pack handoff file.")
    commands = parser.add_subparsers(dest="command", required=True)
    verify = commands.add_parser("verify", help="Recompute digests and compare the engine build")
    verify.add_argument("file", type=Path)
    args = parser.parse_args(argv)
    try:
        package = json.loads(args.file.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        print("REFUSED: the file could not be read as JSON")
        return 1
    problems = check_package(package, engine_revision())
    if problems:
        for problem in problems:
            print("REFUSED: " + problem)
        return 1
    print(
        f"Consistent: {package['pack_name']} {package['pack_version']}, approved by "
        f"{package['approved_by']} at revision {package['approved_revision']}, on this engine "
        "build. This does not confirm the approval is still current; ask the issuing workbench."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
