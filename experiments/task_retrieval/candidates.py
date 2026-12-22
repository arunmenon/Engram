"""Fetch the unrouted record search's full answer for every question: ``out/candidates.json``.

Every way of using a routing decision after retrieval (re-ordering, keeping a
path, asking a model to grade records) is compared on this one candidate set.

Run: ``python experiments/task_retrieval/candidates.py``
"""

from __future__ import annotations

import asyncio
import json
import time

from pipeline import HERE, experiment, load_events

DROP = {"node_id", "node_type", "ontology_version", "updated_at", "access_count"}


async def main() -> None:
    questions = json.loads((HERE / "inputs" / "questions.json").read_text())
    source_of = {e["event_id"]: e["payload"].get("source_event_id") for e in load_events()}
    out = {}
    async with experiment() as (client, _stores, registry, report):
        pack_of = {name: node.pack for name, node in registry.node_types.items()}
        for question in questions:
            started = time.monotonic()
            response = await client.post("/v1/query/artifacts", json={"query": question["question"]})
            elapsed = round((time.monotonic() - started) * 1000, 1)
            payload = response.json()
            nodes = payload.get("nodes", {}) if response.status_code == 200 else {}
            records = [
                {
                    "id": node_id,
                    "type": node["node_type"],
                    "pack": pack_of.get(node["node_type"]),
                    "reason": node.get("retrieval_reason"),
                    "attributes": {k: v for k, v in node["attributes"].items() if k not in DROP and v is not None},
                    "source_event": source_of.get((node.get("provenance") or {}).get("event_id")),
                }
                for node_id, node in nodes.items()
                if node["node_type"] != "Event"
            ]
            out[question["id"]] = {
                "status": response.status_code,
                "elapsed_ms": elapsed,
                "seeds": (payload.get("meta") or {}).get("seed_nodes") or [],
                "records": records,
                "edges": [
                    [edge["source"], edge["edge_type"], edge["target"]]
                    for edge in payload.get("edges", [])
                    if edge["edge_type"] != "DERIVED_FROM"
                ]
                if response.status_code == 200
                else [],
            }
        (HERE / "out" / "candidates.json").write_text(
            json.dumps({"run": report, "questions": out}, indent=1, ensure_ascii=False) + "\n"
        )
    sizes = sorted(len(entry["records"]) for entry in out.values())
    print(json.dumps({"questions": len(out), "records_median": sizes[len(sizes) // 2], "records_max": sizes[-1],
                      "failed": sum(entry["status"] != 200 for entry in out.values())}))  # fmt: skip


if __name__ == "__main__":
    asyncio.run(main())
