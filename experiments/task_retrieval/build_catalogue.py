"""Build the question catalogue the decision models score: ``out/catalogue.json``.

Step one (one request per question): which ontologies the question is about,
whether it needs clarification, and which shared intent it carries. The ontology,
clarification and pack-intent questions are those of the earlier routing
evaluation (``inputs/full-profile-catalogue.json``); four shared intents are
added with the wording of Engram's core pack.

Step two (one request per selected ontology): which of that ontology's active
curated tasks the question asks for. The tasks are read from the built packs, so
the models choose among exactly what retrieval can be given.

Run: ``python experiments/task_retrieval/build_catalogue.py`` (after build_packs.py)
"""

from __future__ import annotations

import hashlib
import json

import yaml
from pipeline import HERE, PACKS

ADDED_SHARED_INTENTS = {  # descriptions from the core pack
    "when": "Order and timing of events",
    "what": "What something is or what happened",
    "related": "Similar or associated events",
    "how_does": "How a process or workflow runs",
}
SHARED_INTENTS = ["why", "who_is", *ADDED_SHARED_INTENTS]
ASK = "Does the user request the following task? "
ASK_CAPABILITY = "Does answering this request need the following business capability? "


def build() -> dict:
    earlier = json.loads((HERE / "inputs" / "full-profile-catalogue.json").read_text())
    bindings = json.loads((HERE / "inputs" / "taxonomy" / "ontology-bindings-v2.json").read_text())
    activity = {entry["task"]: entry["tree"] for entry in bindings["tasks"]}
    flat = dict(earlier["questions"])
    for name, description in ADDED_SHARED_INTENTS.items():
        flat["intent_" + name] = ASK + description
    tasks: dict[str, dict[str, dict]] = {}
    capabilities: dict[str, dict[str, dict]] = {}
    for path in sorted(PACKS.glob("*.pack.yaml")):
        pack = yaml.safe_load(path.read_text())
        ontology = pack["pack"]["name"]
        for task_id, task in (pack.get("retrieval", {}).get("tasks") or {}).items():
            if task.get("status", "active") != "active":
                continue
            if task_id not in activity:  # an L3 capability, not an L4 task
                capabilities.setdefault(ontology, {})[task_id] = {
                    "start_types": task.get("start_types", []),
                    "links": task.get("links", []),
                    "question": f"{ASK_CAPABILITY}{task['question']}",
                }
                continue
            _title, area, capability, name = activity[task_id]
            tasks.setdefault(ontology, {})[task_id] = {
                "area": area,
                "capability": capability,
                "activity": name,
                "lookup": task["question"],
                "start_types": task.get("start_types", []),
                "links": task.get("links", []),
                "question": f"{ASK}{name}. It is answered by this lookup: {task['question']}",
            }
    return {
        "shared_intents": SHARED_INTENTS,
        "pack_intents": sorted(set(earlier["intents"]) - set(SHARED_INTENTS)),
        "flat_questions": flat,
        "tasks": tasks,
        "capabilities": capabilities,
    }


if __name__ == "__main__":
    catalogue = build()
    encoded = json.dumps(catalogue, sort_keys=True, ensure_ascii=False, indent=1)
    (HERE / "out").mkdir(exist_ok=True)
    (HERE / "out" / "catalogue.json").write_text(encoded + "\n")
    print(
        json.dumps(
            {
                "flat_questions": len(catalogue["flat_questions"]),
                "capabilities_by_ontology": {
                    name: len(entries) for name, entries in catalogue["capabilities"].items()
                },
                "tasks_by_ontology": {
                    name: len(entries) for name, entries in catalogue["tasks"].items()
                },
                "sha256": hashlib.sha256(encoded.encode()).hexdigest(),
            }
        )
    )
