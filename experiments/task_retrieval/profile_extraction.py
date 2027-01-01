"""Count the storage reads the pack extraction worker makes per event (#196).

Runs the worker's own steps for a sample of events against a database that
``ingest.py`` already filled, with the model answers from the cache. Read-only:
every write is refused at the database handle, and the graph writes the worker
would make are counted, not executed. Write time is therefore not measured.

Run: ``python experiments/task_retrieval/profile_extraction.py [sample size]``
"""

from __future__ import annotations

import asyncio
import json
import math
import sys
import time
from collections import defaultdict
from contextlib import contextmanager
from statistics import median
from types import SimpleNamespace
from typing import Any

from pipeline import (
    HERE,
    ExtractionCache,
    configure_environment,
    load_events,
    prompt_key,
    session_pack_selector,
)

SAMPLE = int(sys.argv[1]) if len(sys.argv) > 1 else 200
WRITE_METHODS = ("run_in_transaction", "batch", "execute_partitioned_dml", "update_ddl", "create")
GRAPH_WRITES = ("upsert_nodes", "upsert_edges", "change_states")


class WriteRefusedError(RuntimeError):
    pass


class Tally:
    """Storage calls, rows and milliseconds, by the step that made them."""

    def __init__(self) -> None:
        self.step = "other"
        self.calls: dict[str, int] = defaultdict(int)
        self.rows: dict[str, int] = defaultdict(int)
        self.milliseconds: dict[str, float] = defaultdict(float)

    def add(self, rows: int, milliseconds: float) -> None:
        self.calls[self.step] += 1
        self.rows[self.step] += rows
        self.milliseconds[self.step] += milliseconds


class _CountedSnapshot:
    def __init__(self, snapshot: Any, tally: Tally) -> None:
        self._snapshot, self._tally = snapshot, tally

    def _counted(self, call: Any, *arguments: Any, **keywords: Any) -> list[Any]:
        started = time.perf_counter()
        rows = list(call(*arguments, **keywords))
        self._tally.add(len(rows), (time.perf_counter() - started) * 1000)
        return rows

    def execute_sql(self, *arguments: Any, **keywords: Any) -> list[Any]:
        return self._counted(self._snapshot.execute_sql, *arguments, **keywords)

    def read(self, *arguments: Any, **keywords: Any) -> list[Any]:
        return self._counted(self._snapshot.read, *arguments, **keywords)

    def __getattr__(self, name: str) -> Any:
        return getattr(self._snapshot, name)


class ReadOnlyDatabase:
    """The database handle with reads counted and every write refused."""

    def __init__(self, database: Any, tally: Tally) -> None:
        self._database, self._tally = database, tally

    @contextmanager
    def snapshot(self, *arguments: Any, **keywords: Any) -> Any:
        with self._database.snapshot(*arguments, **keywords) as snapshot:
            yield _CountedSnapshot(snapshot, self._tally)

    def __getattr__(self, name: str) -> Any:
        if name in WRITE_METHODS:
            raise WriteRefusedError(f"read-only profile: {name} refused")
        return getattr(self._database, name)


class RecordingGraph:
    """The graph with reads passed through and pack writes counted, not executed."""

    def __init__(self, graph: Any, tally: Tally) -> None:
        self._graph, self._tally = graph, tally
        self.planned = {"upsert_nodes": 0, "upsert_edges": 0, "change_states": 0}
        self.write_calls = 0

    async def upsert_nodes(self, writes: list[Any]) -> None:
        self.planned["upsert_nodes"] += len(writes)
        self.write_calls += bool(writes)

    async def upsert_edges(self, writes: list[Any]) -> int:
        self.planned["upsert_edges"] += len(writes)
        self.write_calls += bool(writes)
        return len(writes)

    async def change_states(self, changes: list[Any]) -> int:
        self.planned["change_states"] += len(changes)
        self.write_calls += bool(changes)
        return len(changes)

    def __getattr__(self, name: str) -> Any:
        return getattr(self._graph, name)


class SavedAnswers:
    """Cached model answers; a prompt that is not cached gets no proposals."""

    def __init__(self, tally: Tally) -> None:
        self._answers = ExtractionCache().answers
        self._tally = tally
        self.hits = self.misses = 0

    async def generate_text(self, prompt: str) -> str:
        self._tally.step = "apply: reads before writing"
        answer = self._answers.get(prompt_key(prompt))
        if answer is None:
            self.misses += 1
            return "not cached"  # not a valid answer: the worker records it and writes nothing
        self.hits += 1
        return answer


def _percentile(sorted_values: list[float], fraction: float) -> float:
    return sorted_values[max(0, math.ceil(len(sorted_values) * fraction) - 1)]


async def main() -> None:
    configure_environment()
    from context_graph.adapters.registry import open_stores
    from context_graph.domain.models import Event
    from context_graph.domain.pack_extraction import extraction_profiles
    from context_graph.ontology.runtime import configured_projector
    from context_graph.settings import Settings
    from context_graph.worker.pack_extraction import PackExtractionConsumer

    settings = Settings()
    ontology = settings.ontology
    stores = await open_stores(settings)
    tally = Tally()
    guarded = ReadOnlyDatabase(stores.graph._database, tally)
    stores.graph._database = guarded
    stores.event_log._database = guarded
    projector = configured_projector(ontology)
    profiles = extraction_profiles(
        projector.registry,
        max_nodes=ontology.extraction_max_nodes,
        max_links=ontology.extraction_max_links,
        max_text_chars=ontology.extraction_max_text_chars,
        max_value_chars=ontology.extraction_max_value_chars,
    )
    graph = RecordingGraph(stores.graph, tally)
    model = SavedAnswers(tally)
    selector = session_pack_selector()
    worker = PackExtractionConsumer(
        # Never read from: the profile calls the worker's steps itself.
        subscription=SimpleNamespace(  # type: ignore[arg-type]
            group_name="extraction-profile", consumer_name="profile", source_name="events"
        ),
        event_log=stores.event_log,
        graph=graph,  # type: ignore[arg-type]
        profiles=profiles,
        projector=projector,
        model=model,
        settings=settings,
        pack_selector=selector,
    )
    events = load_events()
    stride = max(1, len(events) // SAMPLE)
    sample = events[::stride][:SAMPLE]
    per_event: list[dict[str, Any]] = []
    try:
        for submitted in sample:
            event_id = submitted["event_id"]
            before = (dict(tally.calls), dict(tally.rows), dict(tally.milliseconds))
            planned_before, asked_before = dict(graph.planned), model.hits + model.misses
            started = time.perf_counter()
            tally.step = "read the event"
            (document,) = await stores.event_log.get_documents([event_id])
            if document is None:
                raise RuntimeError(f"event {event_id} is not in this database")
            event = Event.model_validate(document, strict=False)
            handling = [profile for profile in profiles if profile.handles(event.event_type)]
            selected = selector(event) if selector is not None else None
            applicable = [
                profile for profile in handling if selected is None or profile.pack_name in selected
            ]
            tally.step = "read earlier events of the exchange"
            context = await worker._exchange_context(event) if applicable else ""
            tally.step = "read the answered event"
            answered = await worker._answered_text(event) if applicable else ""
            for profile in applicable:
                tally.step = "look up known records"
                await worker._extract(profile, event, document, None, context, answered)
            elapsed = (time.perf_counter() - started) * 1000
            planned = {name: graph.planned[name] - planned_before[name] for name in graph.planned}
            per_event.append(
                {
                    "packs_asked": model.hits + model.misses - asked_before,
                    "storage_calls": sum(tally.calls.values()) - sum(before[0].values()),
                    "rows": sum(tally.rows.values()) - sum(before[1].values()),
                    "storage_ms": sum(tally.milliseconds.values()) - sum(before[2].values()),
                    "elapsed_ms": elapsed,
                    "planned_writes": sum(planned.values()),
                }
            )
    finally:
        await stores.close()

    def summary(rows: list[dict[str, Any]]) -> dict[str, Any]:
        if not rows:
            return {"events": 0}
        elapsed = sorted(row["elapsed_ms"] for row in rows)
        return {
            "events": len(rows),
            "packs_asked_per_event": round(sum(r["packs_asked"] for r in rows) / len(rows), 2),
            "storage_calls_per_event": round(sum(r["storage_calls"] for r in rows) / len(rows), 2),
            "rows_per_event": round(sum(r["rows"] for r in rows) / len(rows), 1),
            "storage_ms_per_event": round(sum(r["storage_ms"] for r in rows) / len(rows), 1),
            "elapsed_ms_p50": round(median(elapsed), 1),
            "elapsed_ms_p95": round(_percentile(elapsed, 0.95), 1),
            "planned_writes_per_event": round(
                sum(r["planned_writes"] for r in rows) / len(rows), 2
            ),
        }

    report = {
        "dataset": HERE.name,
        "database": settings.spanner.database,
        "events_in_dataset": len(events),
        "sample": len(sample),
        "packs_with_extraction": len(profiles),
        "pack_selection": bool(selector),
        "model_answers": {"cached": model.hits, "not_cached": model.misses},
        "writes": "counted, not executed",
        "planned_writes_total": graph.planned,
        "all_events": summary(per_event),
        "events_with_no_planned_write": summary([r for r in per_event if not r["planned_writes"]]),
        "events_with_a_planned_write": summary([r for r in per_event if r["planned_writes"]]),
        "by_step": {
            step: {
                "storage_calls_per_event": round(tally.calls[step] / len(sample), 2),
                "rows_per_event": round(tally.rows[step] / len(sample), 1),
                "storage_ms_per_event": round(tally.milliseconds[step] / len(sample), 1),
            }
            for step in sorted(tally.calls)
        },
    }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
