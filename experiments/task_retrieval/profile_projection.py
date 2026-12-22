"""Time the storage calls one projection flush makes, for 1 event and for 20.

Read-only apart from rewriting event nodes and edges that already exist
(the writes are idempotent). Run after ``ingest.py`` on the same database:
``python experiments/task_retrieval/profile_projection.py``
"""

from __future__ import annotations

import asyncio
import json
import time
from statistics import median
from typing import Any

from pipeline import experiment, load_events

from context_graph.domain.models import Event
from context_graph.domain.projection import project_event

REPEATS = 5
BATCH = 20


async def timed(call: Any) -> float:
    started = time.monotonic()
    await call()
    return (time.monotonic() - started) * 1000


async def main() -> None:
    async with experiment() as (_client, stores, _registry, _report):
        log, graph = stores.event_log, stores.graph
        events = load_events()
        session = events[0]["session_id"]
        ids = [e["event_id"] for e in events if e["session_id"] == session][:BATCH]
        read = log.get_documents
        fetched = await read(ids)
        documents = [getattr(record, "document", record) for record in fetched]
        parsed = [Event.model_validate(document, strict=False) for document in documents]
        projected = [
            project_event(event, previous)
            for previous, event in zip([None, *parsed], parsed, strict=False)
        ]
        nodes = [result.node for result in projected]
        edges = [edge for result in projected for edge in result.edges]
        steps = {
            "read 1 event": lambda: read(ids[:1]),
            f"read {BATCH} events": lambda: read(ids),
            "previous event in session": lambda: log.previous_in_session(session, ids[-1]),
            "write 1 event node": lambda: graph.merge_event_nodes_batch(nodes[:1]),
            f"write {BATCH} event nodes": lambda: graph.merge_event_nodes_batch(nodes),
            "write 1 edge": lambda: graph.create_edges_batch(edges[:1]),
            f"write {len(edges)} edges": lambda: graph.create_edges_batch(edges),
            "pending relationship scan": lambda: graph.relationship_intents(None, 50),
        }
        report = {}
        for name, call in steps.items():
            samples = [await timed(call) for _ in range(REPEATS)]
            report[name] = {"median_ms": round(median(samples)), "max_ms": round(max(samples))}
        print(json.dumps(report, indent=1))


if __name__ == "__main__":
    asyncio.run(main())
