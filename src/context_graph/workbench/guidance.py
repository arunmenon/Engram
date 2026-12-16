"""Local evaluation drafts derived from input records, never retrieved or planned values."""

from __future__ import annotations

import json
import re
from typing import Any

from pydantic import Field

from context_graph.domain.pack_projection import make_node_id
from context_graph.workbench.authoring import samples
from context_graph.workbench.engine import composed, digest
from context_graph.workbench.models import Content, Question, Revision


class Confirmation(Revision):
    exclude_ids: list[str] = Field(default_factory=list, max_length=100)
    case_ids: list[str] = Field(min_length=1, max_length=50)


def _key(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", text.lower())


def _node(
    name: str, definition: dict[str, Any], payload: dict[str, Any], primary: bool
) -> str | None:
    values = []
    for field in definition.get("key", []):
        kind = definition.get("properties", {}).get(field)
        raw = field if primary else name + "Id"
        if not primary and (len(definition["key"]) != 1 or _key(field) not in {"id", _key(raw)}):
            return None
        matches = [v for k, v in payload.items() if _key(k) == _key(raw)]
        if (
            len(matches) != 1
            or not (
                (kind == "string" and isinstance(matches[0], str) and matches[0].strip())
                or (kind == "int" and type(matches[0]) is int)
            )
            or len(str(matches[0])) > 120
        ):
            return None
        values.append(matches[0])
    return make_node_id(name, values) if values else None


def _preview(content: Content) -> dict[str, Any]:
    """Illustrations stay outside the source list and cannot satisfy readiness."""
    preview: dict[str, Any] = {"verified": False}
    written = [s.text for s in content.sources if s.kind == "specification"]
    schemas = [s for s in content.sources if s.kind == "schema"]
    records = samples(content)
    if written:
        preview["description"] = "Track the process described by the operator. " + written[0][:600]
    if records and not schemas:
        observed: dict[str, dict[str, list[str]]] = {}
        for event in records:
            fields = observed.setdefault(event["event_type"], {})
            for key, value in event["payload"].items():
                label = {
                    str: "string",
                    int: "integer",
                    float: "number",
                    bool: "boolean",
                    dict: "object",
                    list: "array",
                }.get(type(value), "null")
                values = fields.setdefault(key, [])
                if label not in values:
                    values.append(label)
        preview["schema"] = observed
    if schemas and not records:
        value = json.loads(schemas[0].text)
        schema_fields = value.get("properties") if isinstance(value, dict) else None
        if isinstance(schema_fields, dict):
            example: dict[str, Any] = {}
            for key, spec in schema_fields.items():
                kind = spec.get("type") if isinstance(spec, dict) else None
                if isinstance(kind, str):
                    example[key] = {
                        "integer": 1,
                        "number": 1.0,
                        "boolean": True,
                        "array": [],
                        "object": {},
                        "string": "example-" + key,
                    }.get(kind)
            if example:
                preview["synthetic"] = example
    return preview


def guidance(record: dict[str, Any]) -> dict[str, Any]:
    content = Content.model_validate(record["content"])
    pack = (record.get("proposal") or {}).get("pack") or {}
    result: dict[str, Any] = {
        "revision": record["revision"],
        "cases": [],
        "issues": [],
        "exclusions": [],
        "preview": _preview(content),
    }
    if (
        not pack
        or record.get("proposal_stale")
        or not (record.get("validation") or {}).get("passed")
    ):
        return result
    # Read declared identifiers from the reviewed composition. Projection paths,
    # planned writes and retrieved values never contribute expected identifiers.
    try:
        with composed(content, pack) as (authored, bundle, _):
            pack = authored.model_dump(by_alias=True, exclude_none=True)
            types = dict(pack["types"]["nodes"])
            for edge in pack["types"]["edges"].values():
                for direction in ("from", "to"):
                    edge[direction] = [ref.rpartition(":")[2] for ref in edge[direction]]
            for selected in bundle.registry.packs:
                if selected.name in content.existing_packs:
                    types.update({k: v.model_dump() for k, v in selected.types.nodes.items()})
    except ValueError:
        result["issues"].append("Review the selected packs before generating tests.")
        return result
    intents = pack.get("retrieval", {}).get("intents", {})
    groups: dict[str, list[dict[str, Any]]] = {}
    accepted = set()
    exclusions = {}
    for event in samples(content):
        event_name = event["event_type"]
        if event_name not in pack.get("events", {}):
            continue
        labels = {_key(t) for t in event_name.split(".")}
        primary = [t for t in types if _key(t) in labels]
        if len(primary) != 1:
            continue
        name = primary[0]
        payload = event["payload"]
        seed = _node(name, types[name], payload, True)
        if not seed:
            continue
        if event.get("expect_admitted") is False:
            exclusions[seed] = dict(
                node=seed, source_id=event["_source_id"], record=event["_index"] + 1
            )
            continue
        accepted.add(seed)
        for target, definition in types.items():
            if name == target:
                continue
            expected = _node(target, definition, payload, False)
            if not expected:
                continue
            edges = [
                e
                for e, d in pack["types"].get("edges", {}).items()
                if name in d["from"]
                and target in d["to"]
                or target in d["from"]
                and name in d["to"]
            ]
            if len(edges) != 1:
                if not edges:
                    result["issues"].append(
                        f"{seed} mentions {target}, but the pack describes no link."
                        " Check the relationship before testing."
                    )
                if len(edges) > 1:
                    result["issues"].append(f"Which relationship connects {seed} to {target}?")
                continue
            choices = [i for i, d in intents.items() if edges[0] in d.get("weights", {})]
            if len(choices) > 1:
                result["issues"].append(f"Which lookup should connect {name} to {target}?")
                continue
            value = seed.partition(":")[2]
            # A reference establishes a link, never the role of either party.
            # Use active wording only for an explicit statement of that role.
            role = f"the {target.lower()} made the {name.lower()}"
            statements = [
                *content.decisions.values(),
                *(s.text for s in content.sources if s.kind == "specification"),
            ]
            relation = (
                "made"
                if any(text.lower().strip().rstrip(".") == role for text in statements)
                else "is linked to"
            )
            question = Question(
                id="evidence-" + digest([seed, target])[:20],
                query=f"Which {target.lower()} {relation} {name.lower()} {value}?",
                expected=[expected],
                node_type=target,
                seed_mode="explicit",
                seed_node_ids=[seed],
                intent=choices[0] if choices else None,
                expectation_statement=f"{seed} refers to {expected} in {event_name}.",
            )
            groups.setdefault(question.id, []).append(
                dict(
                    question=question.model_dump(),
                    source_id=event["_source_id"],
                    record=event["_index"] + 1,
                    nodes=[seed, expected],
                )
            )
    result["exclusions"] = [item for key, item in exclusions.items() if key not in accepted]
    for group in groups.values():
        if len({item["nodes"][1] for item in group}) > 1:
            key = group[0]["question"]["id"]
            if not any(q.id == key and q.reviewed for q in content.questions):
                alternatives = ", ".join(sorted({item["nodes"][1] for item in group}))
                result["issues"].append(
                    f"Which record should be linked to {group[0]['nodes'][0]}?"
                    f" The samples disagree ({alternatives}). Review the sources or"
                    " enter the correct answer below."
                )
        else:
            result["cases"].append(group[0])
    return result


def confirm(record: dict[str, Any], selection: Confirmation) -> Content:
    suggested = guidance(record)
    options = {c["question"]["id"]: c for c in suggested["cases"]}
    if not set(selection.exclude_ids) <= {e["node"] for e in suggested["exclusions"]}:
        raise ValueError("Review the excluded records.")
    content = Content.model_validate(record["content"])
    ids = set(selection.case_ids)
    if (
        len(ids) != len(selection.case_ids)
        or not ids <= options.keys()
        or ids.intersection(q.id for q in content.questions)
    ):
        raise ValueError("Select current examples without replacing a saved answer.")
    nodes = list(content.expected_nodes)
    if (nodes or content.forbidden_nodes) and not content.graph_reviewed:
        raise ValueError("Review your existing graph choices before adding examples.")
    questions = [q.model_dump() for q in content.questions]
    for key in selection.case_ids:
        candidate = options[key]
        questions.append({**candidate["question"], "reviewed": True})
        nodes.extend(n for n in candidate["nodes"] if n not in nodes)
    forbidden = list(dict.fromkeys([*content.forbidden_nodes, *selection.exclude_ids]))
    if set(nodes).intersection(forbidden):
        raise ValueError("A required record conflicts with your excluded records.")
    return Content.model_validate(
        {
            **content.model_dump(),
            "questions": questions,
            "expected_nodes": nodes,
            "forbidden_nodes": forbidden,
            "graph_reviewed": True,
        }
    )


def review_changes(record: dict[str, Any], incoming: dict[str, Any]) -> None:
    """Revisit affected generated cases without rewriting the operator's oracle."""
    questions = incoming["questions"]
    affected = set(record.get("affected_questions", []))
    if incoming["sources"] != record["content"]["sources"] and any(
        q["id"].startswith("evidence-") for q in questions
    ):

        def by_id(content: dict[str, Any]) -> dict[str, Any]:
            cases = guidance(
                {
                    **record,
                    "proposal_stale": False,
                    "content": content,
                    "validation": {"passed": True},
                }
            )["cases"]
            return {c["question"]["id"]: c for c in cases}

        try:
            before, after = by_id(record["content"]), by_id(incoming)
        except ValueError:
            # New input has already passed intake validation. A legacy draft can
            # still contain malformed sources. Allow repair, never reuse its review.
            before = {q["id"]: {} for q in questions if q["id"].startswith("evidence-")}
            after = {}
        if incoming["forbidden_nodes"]:
            incoming["graph_reviewed"] = False
        for q in questions:
            key = q["id"]
            if before.get(key) != after.get(key):
                q["reviewed"] = False
                incoming["graph_reviewed"] = False
                affected.add(key)
    record["affected_questions"] = [
        q["id"] for q in questions if q["id"] in affected and not q["reviewed"]
    ]
