"""Ingest the events, extract records and links, and write the graph to ``out/``.

Writes ``out/graph.json`` (every node and edge) and ``out/ingest-report.json``
(counts by type, the pack versions and the graph digest). Needs no credentials
once ``cache/extraction-responses.jsonl`` is filled.

Run: ``python experiments/task_retrieval/ingest.py``
"""

from __future__ import annotations

import asyncio
import json
import os
from collections import Counter

from pipeline import HERE, ExtractionCache, experiment, graph_snapshot, snapshot_digest

OUT = HERE / "out"


async def main() -> None:
    async with experiment(ingest=True) as (_client, stores, registry, report):
        snapshot = await graph_snapshot(stores)
    event_nodes = sum(node[0] == "Event" for node in snapshot["nodes"])
    expected_answers = len(ExtractionCache().answers)
    if (
        event_nodes != report["events_accepted"]
        # A resumed run applies only the answers the earlier run had not reached
        # ... and a run that selects packs per session asks fewer questions
        or (
            not report["resumed"]
            and not os.environ.get("EXPERIMENT_PACK_SELECTION")
            and report["extraction_answers_used"] != expected_answers
        )
    ):
        raise SystemExit(
            f"incomplete ingest: {event_nodes} of {report['events_accepted']} events projected, "
            f"{report['extraction_answers_used']} of {expected_answers} extraction answers applied"
        )
    pack_of = {name: node.pack for name, node in registry.node_types.items()}
    records = [node for node in snapshot["nodes"] if node[0] != "Event"]
    report.update(
        {
            "graph_sha256": snapshot_digest(snapshot),
            "nodes": len(snapshot["nodes"]),
            "edges": len(snapshot["edges"]),
            "nodes_by_type": dict(sorted(Counter(node[0] for node in snapshot["nodes"]).items())),
            "records_by_pack": dict(
                sorted(Counter(pack_of.get(node[0], "?") for node in records).items())
            ),
            "edges_by_type": dict(
                sorted(Counter(f"{e[0]} -{e[2]}-> {e[3]}" for e in snapshot["edges"]).items())
            ),
        }
    )
    OUT.mkdir(exist_ok=True)
    (OUT / "graph.json").write_text(
        json.dumps(snapshot, ensure_ascii=False, indent=0, default=str) + "\n"
    )
    (OUT / "ingest-report.json").write_text(json.dumps(report, indent=1) + "\n")
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    asyncio.run(main())
