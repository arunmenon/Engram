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

from context_graph.workbench.engine import digest, engine_revision
from context_graph.workbench.models import Content
from context_graph.workbench.sandbox import evaluation_artifact

KIND = "engram.approved-pack-handoff"
VERSION = 1


class HandoffError(ValueError):
    """The draft cannot be handed off as approved; the message says why."""


def approval_digest(record: dict[str, Any]) -> str:
    """Digest of everything an approval covers. Computed at approval and again here."""
    return digest({key: record[key] for key in ("content", "proposal", "validation", "sandbox")})


def _sha256(text: str) -> str:
    return "sha256:" + hashlib.sha256(text.encode()).hexdigest()


def _seal(body: dict[str, Any]) -> str:
    return "sha256:" + digest(body)


def build(record: dict[str, Any], engine: str) -> dict[str, Any]:
    """Return the handoff package, or refuse if the approval is absent or not current."""
    approval = record.get("approval")
    pack = (record.get("proposal") or {}).get("pack")
    if not approval:
        raise HandoffError("This draft is not approved")
    if not pack or not record.get("validation") or not record.get("sandbox"):
        raise HandoffError("The approved draft has no validated, tested pack")
    if approval.get("digest") != approval_digest(record):
        raise HandoffError("The draft changed after it was approved")
    if not record["sandbox"].get("passed"):
        raise HandoffError("The approved draft's examples did not pass")
    for stage in ("validation", "sandbox"):
        if record[stage].get("engine_revision") != engine:
            raise HandoffError(f"The {stage} result was produced by a different engine build")
    content = Content.model_validate(record["content"])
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
        "activation": "not_requested",
    }
    return {**body, "handoff_digest": _seal(body)}


def check_package(package: Any, engine: str | None = None) -> list[str]:
    """Problems found in the file itself. An empty list means it is internally consistent."""
    if not isinstance(package, dict) or package.get("kind") != KIND:
        return ["Not an approved pack handoff (a draft preview export is not one)"]
    if package.get("version") != VERSION:
        return ["Unsupported handoff version"]
    problems = []
    body = {key: value for key, value in package.items() if key != "handoff_digest"}
    if package.get("handoff_digest") != _seal(body):
        problems.append("The package was changed after it was issued")
    for field, source in (("pack_sha256", "pack_yaml"), ("eval_sha256", "eval_yaml")):
        text = package.get(source)
        if not isinstance(text, str) or package.get(field) != _sha256(text):
            problems.append(f"{source} does not match its recorded digest")
    if engine is not None and package.get("engine_revision") != engine:
        problems.append("The package was approved on a different engine build")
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
        package = json.loads(args.file.read_text())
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
