"""Build the experiment packs: the input packs plus extraction scope and curated tasks.

Inputs (``inputs/``): the seven domain packs, the extraction proposals and the
curated task bindings. The built-in ``pdlc`` pack is copied from the product.
Output (``packs/``): one pack file per ontology, loadable with
``CG_ONTOLOGY_PACK_DIRS``. Each carries

- ``extraction``: what the model may propose from ordinary events;
- ``retrieval.tasks``: the curated tasks of that ontology, generated from the
  bindings by ``context_graph.ontology.task_bindings``.

Run: ``python experiments/task_retrieval/build_packs.py``
"""

from __future__ import annotations

import json
from pathlib import Path

import yaml

from context_graph.ontology.loader import find_pack, load_yaml
from context_graph.ontology.task_bindings import tasks_for_pack

HERE = Path(__file__).resolve().parent
INPUTS = HERE / "inputs"
OUTPUT = HERE / "packs"
EXPERIMENT_VERSION = "2.0.0"
# pdlc proposes records only: its link proposals would search the graph for
# their ends, which would make a prompt depend on what was ingested before it.
PDLC_RECORD_PROPOSALS = ("Decision", "Constraint", "Lesson")


def capabilities_for_pack(hierarchy: dict, pack: str, tasks: dict, seed_types: set[str]) -> dict:
    """The pack's capabilities (L3) with verified graph elements, as routable entries.

    A capability starts at every node type the taxonomy binds it to and follows
    every edge it is bound to, in either direction. Its wording lists the
    records it concerns and the activities (L4) under it.
    """
    entries: dict[str, dict] = {}
    for domain in hierarchy.values():
        if domain["ontology"] != pack:
            continue
        for area, subdomain in domain["subdomains"].items():
            for capability_id, capability in subdomain["capabilities"].items():
                elements = [e.split("/") for e in capability.get("verified_graph_elements") or []]
                nodes = sorted(
                    {
                        parts[2] if parts[0] == pack else f"{parts[0]}:{parts[2]}"
                        for parts in elements
                        # A search can only start at a type some pack lists as a seed
                        if parts[1] == "node" and parts[2] in seed_types
                    }
                )
                edges = sorted({parts[2] for parts in elements if parts[1] == "edge"})
                if not nodes:
                    continue
                activities = "; ".join(lookup["activity"] for lookup in capability["lookups"])
                records = " ".join(text.strip() for text in capability["proposed_records"])
                entry = {
                    "question": f"{area}: {activities}. Records: {records}",
                    "start_types": nodes,
                }
                if edges:
                    entry["links"] = edges
                    entry["direction"] = "both"
                entries[capability_id] = entry
    clash = set(entries) & set(tasks)
    if clash:
        raise ValueError(f"capability ids clash with task ids: {sorted(clash)}")
    return entries


def build() -> dict[str, dict[str, int]]:
    proposals = yaml.safe_load((INPUTS / "extraction-proposals.yaml").read_text())
    bindings = json.loads((INPUTS / "taxonomy" / "ontology-bindings-v2.json").read_text())
    hierarchy = json.loads((INPUTS / "taxonomy" / "hierarchy.json").read_text())
    OUTPUT.mkdir(exist_ok=True)
    sources = {
        path.stem.split(".")[0]: path for path in sorted((INPUTS / "packs").glob("*.pack.yaml"))
    }
    sources["pdlc"] = find_pack("pdlc", [])
    seed_types = {
        seed
        for path in sources.values()
        for seed in (yaml.safe_load(Path(path).read_text()).get("retrieval") or {}).get(
            "seed_types", []
        )
    }
    report: dict[str, dict[str, int]] = {}
    for name, path in sorted(sources.items()):
        pack = load_yaml(path.read_text(), str(path))
        if name == "pdlc":
            extraction = pack["extraction"]
            extraction["propose"] = {
                key: value
                for key, value in extraction["propose"].items()
                if key in PDLC_RECORD_PROPOSALS
            }
            extraction.pop("derived_proposals", None)
        else:
            pack["pack"]["version"] = EXPERIMENT_VERSION
            pack_sources = list(proposals["sources"])
            if name == "procure":
                # Ordinary application notifications, declared once and shared
                pack["events"]["application.notification"] = {
                    "handling": "processed",
                    "payload_contract": {
                        "version": 1,
                        "properties": {"text": {"type": "string", "required": True}},
                        "additional_fields": "preserve",
                    },
                }
            else:
                pack_sources[-1] = "procure:application.notification"
                requires = pack["pack"].setdefault("requires", [])
                if not any(entry.startswith("procure") for entry in requires):
                    requires.append("procure>=1.0")
            pack["extraction"] = {
                "sources": pack_sources,
                "propose": {
                    key: {"description": description}
                    for key, description in proposals["packs"][name].items()
                },
            }
        tasks = tasks_for_pack(bindings, name)
        # L3: each capability the taxonomy binds to graph elements, routable like a task
        capabilities = capabilities_for_pack(hierarchy, name, tasks, seed_types)
        tasks = {**tasks, **capabilities}
        pack.setdefault("retrieval", {})["tasks"] = tasks
        (OUTPUT / f"{name}.pack.yaml").write_text(
            yaml.safe_dump(pack, sort_keys=False, allow_unicode=True, width=100)
        )
        report[name] = {
            "active_tasks": sum(task.get("status", "active") == "active" for task in tasks.values())
            - len(capabilities),
            "deferred_tasks": sum(task.get("status") == "deferred" for task in tasks.values()),
            "capabilities": len(capabilities),
            "proposals": len(pack.get("extraction", {}).get("propose", {})),
        }
    return report


if __name__ == "__main__":
    print(json.dumps(build(), indent=1))
