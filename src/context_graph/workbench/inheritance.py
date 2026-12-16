"""Restrict customization to explicit, validated edits of packaged templates."""

from __future__ import annotations

import copy
import hashlib
import json
from typing import Any

import yaml
from pydantic import BaseModel, ConfigDict, Field

from context_graph.domain.ontology import OntologyRegistry, Pack
from context_graph.domain.pack_bundle import ActiveBundle, resolve_bundle
from context_graph.ontology.loader import find_pack
from context_graph.workbench.catalog import CATALOG_DIR, pack_names


class Requirement(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    event: str = Field(min_length=1, max_length=200)
    field: str = Field(min_length=1, max_length=160)


class Pin(BaseModel):
    model_config = ConfigDict(extra="forbid")
    version: str = Field(min_length=1, max_length=100)
    digest: str = Field(pattern="^[a-f0-9]{64}$")
    required_fields: list[Requirement] = Field(default_factory=list, max_length=100)


def fingerprint(raw: dict[str, Any]) -> str:
    return hashlib.sha256(
        json.dumps(raw, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def template(name: str) -> dict[str, Any]:
    if name not in pack_names():
        raise ValueError("Choose a catalog pack")
    raw = yaml.safe_load(find_pack(name, [CATALOG_DIR]).read_text())
    if not isinstance(raw, dict) or raw["pack"]["name"] != name:
        raise ValueError("Invalid catalog entry")
    return raw


def fields(raw: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        dict(event=name, field=key, required=value.get("required", False), kind=value["type"])
        for name, event in raw.get("events", {}).items()
        for key, value in (event.get("payload_contract") or {}).get("properties", {}).items()
    ]


def derive(name: str, pin: Pin, base: dict[str, Any]) -> dict[str, Any]:
    if base["pack"]["name"] != name:
        raise ValueError("Mismatched base name")
    raw = copy.deepcopy(base)
    if raw["pack"]["version"] != pin.version or fingerprint(raw) != pin.digest:
        raise ValueError(
            f"{name} changed since selection. Review the new base and reapply your choices."
        )
    eligible = {
        Requirement(event=f["event"], field=f["field"]) for f in fields(raw) if not f["required"]
    }
    for rule in pin.required_fields:
        if rule not in eligible:
            raise ValueError(f"Unknown, required or duplicate field in {name}")
        eligible.remove(rule)
        raw["events"][rule.event]["payload_contract"]["properties"][rule.field]["required"] = True
    return dict(pin=pin.model_dump(), base=base, effective=raw, identity=fingerprint(raw))


def inherited(pins: dict[str, Pin]) -> dict[str, Any]:
    return {name: derive(name, pin, template(name)) for name, pin in pins.items()}


def verify_snapshot(package: dict[str, Any]) -> bool:
    try:
        items = package["inherited"]
        return (
            bool(items)
            and isinstance(items, dict)
            and set(items) <= set(package["existing_packs"])
            and all(
                derive(name, Pin.model_validate(item["pin"]), item["base"]) == item
                for name, item in items.items()
            )
        )
    except (KeyError, TypeError, ValueError, AttributeError, RecursionError):
        return False


def rebuild(package: dict[str, Any]) -> ActiveBundle:
    """Recompose from sealed pack definitions without reading today's catalog."""
    if not verify_snapshot(package):
        raise ValueError("Invalid inherited pack metadata")
    raw = package["dependency_snapshots"]
    if not isinstance(raw, list) or len(raw) > 256:
        raise ValueError("Invalid dependency snapshots")
    packs = [Pack.model_validate_json(value) for value in raw]
    packs.append(Pack.model_validate(yaml.safe_load(package["pack_yaml"])))
    registry = OntologyRegistry(packs)
    names = {p.name: p for p in packs}
    for name, item in package["inherited"].items():
        if names[name].canonical_json() != Pack.model_validate(item["effective"]).canonical_json():
            raise ValueError("Inherited changes differ from the approved dependency")
    if not (set(package["existing_packs"]) | set(package["roots"])) <= names.keys():
        raise ValueError("Missing selected pack")
    bundle = resolve_bundle(registry)
    if bundle.identity != package["bundle_digest"]:
        raise ValueError("The rebuilt bundle differs from the tested bundle")
    return bundle
