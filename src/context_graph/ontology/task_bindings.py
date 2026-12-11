"""Curated task bindings -> a pack's ``retrieval.tasks`` section.

A bindings document lists curated business tasks per ontology. Each task
has a ``verification`` (``supported``, ``partial`` or ``unavailable``) and
``lookups``: a start type, optionally one edge to follow, and the question
the lookup answers (``answerable``). ``tasks_for_pack`` turns the tasks of
one pack into the mapping a pack file carries under ``retrieval.tasks``:

- a task with an answerable lookup, not marked ``unavailable``, is
  ``active``: its start types and links are those of its answerable lookups;
- every other task is ``deferred``: kept with the pack as a known gap and
  left out of the retrieval catalogue.

``python -m context_graph.ontology.task_bindings --bindings FILE --pack NAME``
prints the section as YAML, to paste into (or compare with) the pack file.
The registry validates it when the pack loads.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

import orjson
import yaml

DIRECTIONS = {"outgoing": "outbound", "incoming": "inbound"}


class BindingsError(ValueError):
    """The bindings document does not have the expected shape."""


def _qualified(pack: str, owner: str | None, type_name: str) -> str:
    return type_name if not owner or owner == pack else f"{owner}:{type_name}"


def _task(pack: str, entry: dict[str, Any]) -> dict[str, Any]:
    lookups = [lookup for lookup in entry.get("lookups") or [] if lookup.get("answerable")]
    tree = entry.get("tree") or []
    gap = str(entry.get("remaining_condition") or "").strip()
    if entry.get("verification") == "unavailable" or not lookups:
        deferred: dict[str, Any] = {
            "question": str(tree[-1]) if tree else "",
            "status": "deferred",
        }
        if gap:
            deferred["gap"] = gap
        return deferred
    start_types: list[str] = []
    links: list[str] = []
    directions: set[str] = set()
    for lookup in lookups:
        start_type = lookup.get("start_type")
        if not start_type:
            raise BindingsError(f"task {entry.get('task')}: an answerable lookup has no start_type")
        reference = _qualified(pack, lookup.get("ontology"), str(start_type))
        if reference not in start_types:
            start_types.append(reference)
        edge = lookup.get("edge")
        if edge:
            direction = DIRECTIONS.get(str(edge.get("direction")))
            if direction is None or not edge.get("name"):
                raise BindingsError(
                    f"task {entry.get('task')}: edge needs a name and a direction of "
                    f"{' or '.join(DIRECTIONS)}"
                )
            directions.add(direction)
            if edge["name"] not in links:
                links.append(str(edge["name"]))
    active: dict[str, Any] = {
        "question": str(lookups[0]["answerable"]),
        "start_types": start_types,
    }
    if links:
        active["links"] = links
        active["direction"] = directions.pop() if len(directions) == 1 else "both"
    if gap and entry.get("verification") != "supported":
        active["gap"] = gap
    return active


def tasks_for_pack(document: dict[str, Any], pack: str) -> dict[str, dict[str, Any]]:
    """The ``retrieval.tasks`` mapping of one pack, by task id."""
    entries = document.get("tasks")
    if not isinstance(entries, list):
        raise BindingsError("the bindings document has no 'tasks' list")
    tasks: dict[str, dict[str, Any]] = {}
    for entry in entries:
        if entry.get("ontology") != pack:
            continue
        task_id = entry.get("task")
        if not task_id:
            raise BindingsError(f"a task of {pack} has no id")
        if task_id in tasks:
            raise BindingsError(f"task {task_id} appears twice")
        tasks[str(task_id)] = _task(pack, entry)
    return tasks


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Curated task bindings -> retrieval.tasks")
    parser.add_argument("--bindings", required=True, help="bindings document (JSON)")
    parser.add_argument("--pack", required=True, help="pack name")
    args = parser.parse_args(argv)
    try:
        tasks = tasks_for_pack(orjson.loads(Path(args.bindings).read_bytes()), args.pack)
    except BindingsError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    sys.stdout.write(yaml.safe_dump({"tasks": tasks}, sort_keys=False, allow_unicode=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
