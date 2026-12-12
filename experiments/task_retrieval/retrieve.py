"""Ask Engram every question under every arm and keep the raw answers: ``out/retrieval.json``.

Two searches exist in Engram and each arm sets their inputs differently:

- the event search (``POST /v1/query/subgraph``), scoped to the question's
  session, takes an optional shared intent;
- the record search (``POST /v1/query/artifacts``) takes optional selected
  ontologies and an optional curated task.

Arms:

- ``baseline``: both searches with the question only;
- ``<provider>:ontology``: record search limited to the ontologies the model chose;
- ``<provider>:task``: record search with the model's top task (and its ontologies);
- ``<provider>:intent``: event search with the model's shared intent;
- ``label:task``: record search with the task the answer key names, which
  separates what retrieval can do from what the models choose;
- ``fixed:<intent>``: event search with one intent for every question.

A record is turned into evidence through the source event its provenance
names. Every call's latency and status is kept.
``score.py`` assembles ranked evidence from these answers.

Run: ``python experiments/task_retrieval/retrieve.py`` (after ingest.py and route.py)
"""

from __future__ import annotations

import argparse
import asyncio
import json
import time
from pathlib import Path
from typing import Any

from pipeline import HERE, ROOT, experiment, load_events

EVENT_DEPTH = 20
FIXED_INTENTS = ("why", "when", "what", "related", "general", "who_is", "how_does")
SELECT = 0.70
PROVIDERS = ("jev", "openai")


class Asker:
    def __init__(self, client: Any, catalogue: dict[str, Any]) -> None:
        self._client = client
        self._seen: dict[str, dict[str, Any]] = {}
        self._source_id = {
            event["event_id"]: event["payload"]["source_event_id"]
            for event in load_events()
            if (event.get("payload") or {}).get("source_event_id")
        }
        self._pack_of_task = {
            task: ontology for ontology, tasks in catalogue["tasks"].items() for task in tasks
        }
        self._pack_of_task.update(
            {
                capability: ontology
                for ontology, entries in catalogue.get("capabilities", {}).items()
                for capability in entries
            }
        )

    async def _call(self, method: str, path: str, body: dict[str, Any] | None) -> dict[str, Any]:
        """One call per distinct request: arms whose inputs agree share the answer."""
        cache_key = json.dumps([method, path, body], sort_keys=True)
        if cache_key not in self._seen:
            started = time.monotonic()
            response = await self._client.request(method, path, json=body)
            try:
                payload = response.json()
            except ValueError:
                payload = {"detail": response.text[:300]}
            self._seen[cache_key] = {
                "status": response.status_code,
                "elapsed_ms": round(1000 * (time.monotonic() - started), 1),
                "payload": payload,
            }
        return self._seen[cache_key]

    async def events(self, question: dict[str, Any], intent: str | None) -> dict[str, Any] | None:
        session = question.get("session_id")
        if not session:
            return None  # the event search answers within a session only
        body: dict[str, Any] = {
            "query": question["question"],
            "session_id": session,
            "agent_id": "task-retrieval-experiment",
            "max_nodes": EVENT_DEPTH,
        }
        if intent:
            body["intent"] = intent
        result = await self._call("POST", "/v1/query/subgraph", body)
        nodes = result["payload"].get("nodes", {}) if result["status"] == 200 else {}
        meta = result["payload"].get("meta") or {}
        return {
            "status": result["status"],
            "elapsed_ms": result["elapsed_ms"],
            "intent_sent": intent,
            "inferred_intents": meta.get("inferred_intents"),
            "ranked": [self._source_id.get(node_id, node_id) for node_id in nodes],
            "detail": result["payload"].get("detail"),
        }

    async def records(
        self,
        question: dict[str, Any],
        *,
        selected_packs: list[str] | None = None,
        task: str | None = None,
    ) -> dict[str, Any]:
        body: dict[str, Any] = {"query": question["question"]}
        if task:
            body["task"] = task
            # A task or capability already says which links to follow. Limiting the
            # search to chosen packs as well removes records of other packs, among
            # them the record the question names (found on the scenario dataset).
            selected_packs = None
        if selected_packs:
            body["selected_packs"] = selected_packs
        result = await self._call("POST", "/v1/query/artifacts", body)
        ok = result["status"] == 200
        nodes = result["payload"].get("nodes", {}) if ok else {}
        meta = result["payload"].get("meta") or {}
        ranked = [node_id for node_id, node in nodes.items() if node.get("node_type") != "Event"]
        # A record names one source event in its provenance; that event is its evidence
        sources = {
            node_id: self._source_id.get((nodes[node_id].get("provenance") or {}).get("event_id"))
            for node_id in ranked
        }
        return {
            "status": result["status"],
            "elapsed_ms": result["elapsed_ms"],
            "task": task,
            "selected_packs": selected_packs,
            "inferred_intents": meta.get("inferred_intents"),
            "seed_nodes": meta.get("seed_nodes"),
            "ranked": ranked,
            "retrieval_reason": {n: nodes[n].get("retrieval_reason") for n in ranked},
            "edges": [
                [edge["source"], edge["edge_type"], edge["target"]]
                for edge in (result["payload"].get("edges", []) if ok else [])
                if edge["edge_type"] != "DERIVED_FROM"
            ],
            "source_events": sources,
            "detail": result["payload"].get("detail"),
        }


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--questions", type=Path, default=HERE / "inputs" / "questions.json")
    parser.add_argument("--task-labels", type=Path, default=HERE / "inputs" / "task-labels.json")
    parser.add_argument("--decisions", type=Path, default=HERE / "out" / "decisions.json")
    parser.add_argument("--catalogue", type=Path, default=HERE / "out" / "catalogue.json")
    parser.add_argument("--out", type=Path, default=HERE / "out" / "retrieval.json")
    args = parser.parse_args()
    questions = json.loads(args.questions.read_text())
    catalogue = json.loads(args.catalogue.read_text())
    decisions = {(d["id"], d["provider"]): d for d in json.loads(args.decisions.read_text())}
    labels = json.loads(args.task_labels.read_text()) if args.task_labels.exists() else {}
    known_tasks = {task for tasks in catalogue["tasks"].values() for task in tasks}
    known_capabilities = {c for entries in catalogue["capabilities"].values() for c in entries}
    bindings = json.loads((ROOT / "inputs" / "taxonomy" / "ontology-bindings-v2.json").read_text())
    capability_of = {entry["task"]: entry["tree"][2] for entry in bindings["tasks"]}
    out: dict[str, Any] = {}
    async with experiment() as (client, _stores, _registry, report):
        asker = Asker(client, catalogue)
        for question in questions:
            entry: dict[str, Any] = {
                "baseline": {
                    "events": await asker.events(question, None),
                    "records": await asker.records(question),
                },
                "fixed": {intent: await asker.events(question, intent) for intent in FIXED_INTENTS},
            }
            labelled = [t for t in labels.get(question["id"], []) if t in known_tasks]
            entry["label"] = {
                "tasks": labelled,
                "records_task": [await asker.records(question, task=task) for task in labelled[:2]],
            }
            # L3: the capabilities the labelled tasks sit under
            labelled_capabilities = list(
                dict.fromkeys(
                    capability_of.get(t, t)
                    for t in labels.get(question["id"], [])
                    if capability_of.get(t, t) in known_capabilities
                )
            )
            entry["label"]["capabilities"] = labelled_capabilities
            entry["label"]["records_capability"] = [
                await asker.records(question, task=capability)
                for capability in labelled_capabilities[:2]
            ]
            for provider in PROVIDERS:
                decision = decisions.get((question["id"], provider))
                if decision is None or decision["state"] != "scored":
                    entry[provider] = {"state": "unavailable"}
                    continue
                domains = decision["domains"]
                tasks = decision["chosen_tasks"][:2]
                intent = decision["shared_intent"]
                top_task = [task for _score, task in decision["ranked_tasks"][:1]]
                capabilities = [
                    name for score, name in decision["ranked_capabilities"] if score >= SELECT
                ][:2]
                top_capability = [name for _score, name in decision["ranked_capabilities"][:1]]
                entry[provider] = {
                    "state": "scored",
                    "domains": domains,
                    "tasks": tasks,
                    "shared_intent": intent,
                    "records_ontology": await asker.records(question, selected_packs=domains)
                    if domains
                    else None,
                    "records_task": [
                        await asker.records(question, selected_packs=domains, task=task)
                        for task in tasks
                    ],
                    "events_intent": await asker.events(question, intent) if intent else None,
                    # The best-scored task, whatever its score
                    "top_task": top_task,
                    "records_task_top": [
                        await asker.records(question, selected_packs=domains, task=task)
                        for task in top_task
                    ],
                    # L3: capabilities scored 0.70 or more, and the best-scored one
                    "capabilities": capabilities,
                    "records_capability": [
                        await asker.records(question, selected_packs=domains, task=name)
                        for name in capabilities
                    ],
                    "top_capability": top_capability,
                    "records_capability_top": [
                        await asker.records(question, selected_packs=domains, task=name)
                        for name in top_capability
                    ],
                }
            out[question["id"]] = entry
            args.out.write_text(
                json.dumps({"run": report, "questions": out}, indent=1, ensure_ascii=False)
            )
            print(question["id"], entry["baseline"]["records"]["status"], flush=True)


if __name__ == "__main__":
    asyncio.run(main())
