"""Authoring metadata for one pack. Ownership is separate from runtime identity."""

from __future__ import annotations

from typing import Any


def group_review(record: dict[str, Any]) -> dict[str, Any]:
    proposal = record.get("proposal") or {}
    groups = proposal.get("groups", [])
    sources = {s["id"] for s in record["content"]["sources"]}
    info = describe(groups, proposal.get("pack") or {}, sources)
    info.update(summary(record, groups, info["links"]))
    changes = info["changes"]
    info["requires_confirmation"] = bool(
        len(groups) > 1 or info["warnings"] or changes["removed"] or changes["removed_links"]
    )
    return info


def describe(
    groups: list[dict[str, Any]], pack: dict[str, Any], sources: set[str]
) -> dict[str, Any]:
    problems: list[str] = []
    links: list[dict[str, str]] = []
    result = {"groups": groups, "problems": problems, "links": links}
    if not groups:
        return result
    types = pack.get("types")
    if not isinstance(types, dict) or not isinstance(types.get("nodes"), dict):
        problems.append("Build the entity definitions before confirming the groups.")
        return result
    owners: dict[str, str] = {}
    assigned: set[str] = set()
    for key in ("id", "name"):
        names = {g[key].strip().casefold() for g in groups}
        if "" in names or len(names) != len(groups):
            problems.append("Give each ontology a distinct name and identifier.")
    for group in groups:
        for entity in group["entities"]:
            if entity in owners:
                problems.append(
                    f"Choose one definition for {entity}. Reference it from other groups."
                )
            if entity not in types["nodes"]:
                problems.append(f"{entity} is no longer defined in this pack.")
            owners[entity] = group["id"]
        assigned.update(group["source_ids"])
    for name in sorted(types["nodes"].keys() - owners.keys()):
        problems.append(f"Assign {name} to an ontology.")
    if assigned != sources:
        problems.append("Check the source assignments. Every current source needs a group.")
    edges = types.get("edges")
    for name, edge in edges.items() if isinstance(edges, dict) else []:
        if not isinstance(edge, dict):
            continue
        starts, ends = edge.get("from"), edge.get("to")
        if not isinstance(starts, list) or not isinstance(ends, list):
            continue
        for left in starts:
            for right in ends:
                if not isinstance(left, str) or not isinstance(right, str):
                    continue
                if left in owners and right in owners and owners[left] != owners[right]:
                    links.append(
                        dict(
                            edge=name,
                            source=owners[left],
                            target=owners[right],
                            start=left,
                            end=right,
                        )
                    )
    links.sort(key=lambda link: (link["edge"], link["start"], link["end"]))
    return result


def summary(
    record: dict[str, Any], groups: list[dict[str, Any]], links: list[dict[str, str]]
) -> dict[str, Any]:
    previous = {g["id"]: g for g in record.get("accepted_groups", [])}
    current = {g["id"]: g for g in groups}
    same = previous.keys() & current.keys()

    def signature(group: dict[str, Any], pack: dict[str, Any]) -> tuple[Any, ...]:
        nodes = pack.get("types", {}).get("nodes", {})
        return (
            group["name"],
            sorted(group["source_ids"]),
            {n: nodes.get(n) for n in group["entities"]},
        )

    changed = {
        k
        for k in same
        if signature(previous[k], record.get("accepted_pack") or {})
        != signature(current[k], (record.get("proposal") or {}).get("pack") or {})
    }
    old = record.get("accepted_pack") or {}
    new = (record.get("proposal") or {}).get("pack") or {}
    if old and any(old.get(k) != new.get(k) for k in ("events", "projection", "retrieval")):
        changed.update(same)
    for key in same:

        def relevant_edges(pack: dict[str, Any], names: list[str]) -> dict[str, Any]:
            return {
                n: e
                for n, e in pack.get("types", {}).get("edges", {}).items()
                if set(names).intersection(e.get("from", []) + e.get("to", []))
            }

        if relevant_edges(old, previous[key]["entities"]) != relevant_edges(
            new, current[key]["entities"]
        ):
            changed.add(key)
    coverage = []
    results = ((record.get("sandbox") or {}).get("evaluation") or {}).get("questions", [])
    for g in groups:
        questions = []
        for q in record["content"]["questions"]:
            kinds = {n.partition(":")[0] for n in q["seed_node_ids"] + q["expected"]}
            if kinds.intersection(g["entities"]) or q.get("node_type") in g["entities"]:
                questions.append(q["id"])
        coverage.append(
            dict(
                id=g["id"],
                questions=questions,
                results=[r for r in results if r.get("id") in questions],
            )
        )
    prior = record.get("accepted_links", [])
    return dict(
        coverage=coverage,
        prior_names={k: g["name"] for k, g in previous.items()},
        affected_questions=sorted(
            {
                q
                for row in coverage
                if row["id"] in changed or row["id"] not in previous or links != prior
                for q in row["questions"]
            }
        ),
        warnings=record.get("group_warnings", []),
        changes=dict(
            added=sorted(current.keys() - previous.keys()),
            removed=sorted(previous.keys() - current.keys()),
            changed=sorted(changed),
            unchanged=sorted(same - changed),
            new_links=[link for link in links if link not in prior],
            removed_links=[link for link in prior if link not in links],
        ),
    )


def baseline(record: dict[str, Any]) -> list[dict[str, Any]]:
    ids = {s["id"] for s in record["content"]["sources"]}
    return [
        dict(id=g["id"], name=g["name"], entities=g["entities"], source_ids=kept)
        for g in record.get("manual_groups") or record.get("accepted_groups", [])
        if (kept := [s for s in g["source_ids"] if s in ids])
    ]


def retain_choices(record: dict[str, Any], candidate: dict[str, Any]) -> list[str]:
    """Keep corrections, allow additions, and surface conflicting suggestions."""
    manual = record.get("manual_groups") or record.get("accepted_groups")
    if not candidate.get("pack") or not (manual or candidate["groups"]):
        return []
    groups = candidate["groups"]
    nodes = candidate["pack"].get("types", {}).get("nodes", {})
    sources = {s["id"] for s in record["content"]["sources"]}
    warnings = []
    for g in groups:
        for key, valid in (("entities", nodes), ("source_ids", sources)):
            filtered = list(dict.fromkeys(x for x in g[key] if x in valid))
            if filtered != g[key]:
                warnings.append(f"Check {g['name']}. Removed unknown or duplicate {key}.")
                g[key] = filtered
    groups = candidate["groups"] = [g for g in groups if g["source_ids"] and g["entities"]]
    if not groups and not manual and nodes and sources:
        candidate["groups"] = [
            dict(
                id="review",
                name="Review assignments",
                entities=list(nodes),
                source_ids=sorted(sources),
                reason="No valid group was supplied. Review all assignments.",
            )
        ]
    if not manual:
        return warnings
    if (
        not record.get("manual_groups")
        and len(groups) > len(manual)
        and {g["id"] for g in manual}.issubset({g["id"] for g in groups})
    ):
        warnings.append("Review the proposed split against your existing assignments.")
        return warnings
    old_nodes = {n for g in manual for n in g["entities"]}
    old_sources = {s for g in manual for s in g["source_ids"]}
    by_id = {g["id"]: g for g in groups}
    kept = []
    for g in manual:
        suggestion = by_id.get(g["id"], {})
        entities = [n for n in g["entities"] if n in nodes]
        assigned = [s for s in g["source_ids"] if s in sources]
        if (
            suggestion.get("name") != g["name"]
            or set(entities) != set(suggestion.get("entities", [])) & old_nodes
            or set(assigned) != set(suggestion.get("source_ids", [])) & old_sources
            or assigned != g["source_ids"]
            or entities != g["entities"]
        ):
            warnings.append(
                f"Review {g['name']}. New evidence or suggestions differ from your choices."
            )
        entities.extend(n for n in suggestion.get("entities", []) if n not in old_nodes)
        assigned.extend(s for s in suggestion.get("source_ids", []) if s not in old_sources)
        if entities and assigned:
            kept.append(dict(g, entities=entities, source_ids=assigned))
        else:
            warnings.append(f"{g['name']} lost its evidence or definitions. Reassign or restore.")
    for g in groups:
        if g["id"] not in {x["id"] for x in manual}:
            new = [n for n in g["entities"] if n not in old_nodes]
            if new:
                kept.append(dict(g, entities=new))
    if len(kept) < len(manual) and groups:
        warnings.append("The previous grouping no longer fits. Review replacement assignments.")
        return warnings
    if not kept:
        if not nodes or not sources:
            raise ValueError("Propose groups with evidence from the new sources.")
        kept = [
            dict(
                id="review",
                name="Review assignments",
                entities=list(nodes),
                source_ids=sorted(sources),
                reason="Previous sources were replaced. Review the new grouping.",
            )
        ]
    candidate["groups"] = kept
    return warnings
