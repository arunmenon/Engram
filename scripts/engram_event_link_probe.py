"""Measure event graph reads at a widely referenced entity (#257).

Loads entities that many events reference into one explicitly named, dedicated
Spanner database, then times the retrieval reads that follow those links and
records how many rows reached the adapter and how many Spanner examined. Run
before and after a change to compare. Credentials come from the local gcloud
login and are never printed or written.

    PYTHONPATH=src:scripts python scripts/engram_event_link_probe.py \
        --database projects/P/instances/I/databases/D --confirm-database <same> load
    ... measure --label baseline --output results.json
    ... cleanup
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import itertools
import json
import math
import statistics
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from engram_neighbor_read_probe import _open, _store
from engram_node_lookup_probe import _profiled_run

PREFIX = "link-probe"
# Events in other sessions that reference each entity
REFERENCE_COUNTS = (100, 1000, 10000)
HOME_EVENTS = 5
OTHER_SESSIONS = 20
CROSS_SESSION_LIMIT, NEIGHBOR_LIMIT, SEED_LIMIT, REPEATS = 10, 50, 10, 15
FIRST_MOMENT = datetime(2026, 1, 1, tzinfo=UTC)
WRITE_BATCH = 500
ENTITY_DETAIL = "entity detail with its events"


def _entity(reference_count: int) -> str:
    return f"{PREFIX}-entity-{reference_count:05d}"


def _home_session(reference_count: int) -> str:
    return f"{PREFIX}-home-{reference_count:05d}"


def _other_session(reference_count: int, index: int) -> str:
    return f"{PREFIX}-other-{reference_count:05d}-{index % OTHER_SESSIONS:02d}"


def _home_events(reference_count: int) -> list[str]:
    return [f"{PREFIX}-{reference_count:05d}-home-{index}" for index in range(HOME_EVENTS)]


def _other_events(reference_count: int) -> list[tuple[str, str, str]]:
    """(event id, session id, occurred_at); ids are hashes, so key order is not time order."""
    events = []
    for index in range(reference_count):
        digest = hashlib.sha256(f"{reference_count}|{index}".encode()).hexdigest()[:20]
        moment = FIRST_MOMENT + timedelta(minutes=index)
        events.append(
            (
                f"{PREFIX}-{reference_count:05d}-{digest}",
                _other_session(reference_count, index),
                moment.isoformat(),
            )
        )
    return events


def _event_props(event_id: str, session_id: str, occurred_at: str) -> dict[str, Any]:
    return {
        "event_id": event_id,
        "event_type": "tool.execute",
        "occurred_at": occurred_at,
        "session_id": session_id,
        "agent_id": PREFIX,
        "trace_id": PREFIX,
        "global_position": "0-0",
    }


def _fixture(reference_count: int) -> tuple[list[Any], list[Any]]:
    entity = ("Entity", _entity(reference_count))
    home_moment = (FIRST_MOMENT - timedelta(days=1)).isoformat()
    events = [
        (event_id, _home_session(reference_count), home_moment)
        for event_id in _home_events(reference_count)
    ] + _other_events(reference_count)
    nodes: list[Any] = [
        (
            entity,
            {
                "entity_id": entity[1],
                "name": f"Link probe entity {reference_count}",
                "entity_type": "concept",
            },
        )
    ]
    nodes += [
        (("Event", event_id), _event_props(event_id, session_id, occurred_at))
        for event_id, session_id, occurred_at in events
    ]
    edges = [((("Event", event_id), "REFERENCES", entity), {}) for event_id, _s, _m in events]
    return nodes, edges


async def load(database: Any) -> None:
    store = _store(database)
    for reference_count in REFERENCE_COUNTS:
        nodes, edges = _fixture(reference_count)
        for start in range(0, len(nodes), WRITE_BATCH):
            await store._upsert_nodes(nodes[start : start + WRITE_BATCH])
        written = 0
        for start in range(0, len(edges), WRITE_BATCH):
            written += await store._upsert_edges(edges[start : start + WRITE_BATCH])
        print(
            json.dumps(
                {"entity": _entity(reference_count), "nodes": len(nodes), "edges_written": written}
            ),
            flush=True,
        )


def _expected_cross_session(reference_count: int) -> list[str]:
    """Newest events of other sessions, computed from the generated input alone."""
    newest = sorted(_other_events(reference_count), key=lambda event: event[2], reverse=True)
    return [event_id for event_id, _session, _moment in newest[:CROSS_SESSION_LIMIT]]


def _selection_reads(store: Any) -> Any:
    """The reads retrieval uses: the built-in packs' selection view over the store."""
    from context_graph.adapters.composed_reads import (
        ComposedGraphReads,
        ComposedReadView,
        ReadScope,
    )
    from context_graph.domain.pack_bundle import resolve_bundle
    from context_graph.ontology.loader import load_registry

    scope = ReadScope.from_bundle(resolve_bundle(load_registry([])))
    return ComposedGraphReads(ComposedReadView(store, scope))


def _calls(store: Any, reads: Any, reference_count: int) -> list[tuple[str, Any, Any]]:
    """(name, call, whether an expected answer is defined)."""
    home = _home_session(reference_count)
    home_events = _home_events(reference_count)
    entity_id = _entity(reference_count)

    async def cross_session() -> list[str]:
        rows = await reads.cross_session_entity_events(home, CROSS_SESSION_LIMIT)
        return [row["event_id"] for row in rows]

    async def entity_detail() -> list[str]:
        detail = await store.get_entity(entity_id)
        return [row["event_id"] for row in (detail or {}).get("connected_events", [])]

    async def event_neighbors() -> list[str]:
        rows = await reads.event_neighbors(home_events, NEIGHBOR_LIMIT)
        return sorted(f"{row['seed_event_id']}>{row['neighbor_entity_id']}" for row in rows)

    async def session_edges() -> list[str]:
        rows = await reads.session_edges(home, home_events)
        return sorted(f"{row['source']}>{row['target']}" for row in rows)

    async def session_seeds() -> list[str]:
        rows = await reads.seed_events("general", _other_session(reference_count, 0), SEED_LIMIT)
        return [row["event_id"] for row in rows]

    return [
        ("events of other sessions sharing an entity", cross_session, True),
        (ENTITY_DETAIL, entity_detail, False),
        ("neighbours of the home session's events", event_neighbors, False),
        ("links inside the home session", session_edges, False),
        ("newest events of one other session", session_seeds, False),
    ]


async def measure(database: Any, label: str) -> dict[str, Any]:
    store = _store(database)
    counts = {"calls": 0, "rows": 0}
    original_read, original_query = store._read, store._query

    async def read(*arguments: Any, **keywords: Any) -> list[list[Any]]:
        rows = await original_read(*arguments, **keywords)
        counts["calls"] += 1
        counts["rows"] += len(rows)
        return rows

    async def query(*arguments: Any, **keywords: Any) -> list[list[Any]]:
        rows = await original_query(*arguments, **keywords)
        counts["calls"] += 1
        counts["rows"] += len(rows)
        return rows

    store._read, store._query = read, query
    cases = []
    paths = [("store", store.reads), ("selection view", _selection_reads(store))]
    for (path, reads), reference_count in itertools.product(paths, REFERENCE_COUNTS):
        for name, call, has_oracle in _calls(store, reads, reference_count):
            if path != "store" and name == ENTITY_DETAIL:
                continue  # entity detail is served by the store; it has no view path
            await call()
            timings: list[float] = []
            answer: list[str] = []
            for _ in range(REPEATS):
                counts.update(calls=0, rows=0)
                started = time.perf_counter()
                answer = await call()
                timings.append((time.perf_counter() - started) * 1000)
            timings.sort()
            timed_counts = dict(counts)
            # One further run in PROFILE mode, kept out of the timings.
            server_stats = await _profiled_run(database, call)
            case = {
                "path": path,
                "references": reference_count,
                "case": name,
                "returned": len(answer),
                "answer_sha256": hashlib.sha256(json.dumps(answer).encode()).hexdigest(),
                "matches_expected": (
                    answer == _expected_cross_session(reference_count) if has_oracle else None
                ),
                "sdk_calls": timed_counts["calls"],
                "rows_to_adapter": timed_counts["rows"],
                "server_rows_scanned": server_stats["rows_scanned"],
                "server_rows_returned": server_stats["rows_returned"],
                "profiled_queries": server_stats["profiled_queries"],
                "reads_without_profile": server_stats["reads_without_profile"],
                "p50_ms": round(statistics.median(timings), 1),
                "p95_ms": round(timings[math.ceil(len(timings) * 0.95) - 1], 1),
                "max_ms": round(timings[-1], 1),
                "samples": REPEATS,
            }
            cases.append(case)
            print(json.dumps(case), flush=True)
    return {"label": label, "measured_at": datetime.now(UTC).isoformat(), "cases": cases}


def _remaining(database: Any) -> dict[str, int]:
    from google.cloud.spanner_v1 import param_types

    params, types = {"prefix": f"{PREFIX}-%"}, {"prefix": param_types.STRING}
    with database.snapshot(multi_use=True) as snapshot:
        nodes = list(
            snapshot.execute_sql(
                "SELECT COUNT(*) FROM GraphNodes WHERE label IN ('Event', 'Entity') "
                "AND node_id LIKE @prefix",
                params=params,
                param_types=types,
            )
        )[0][0]
        edges = list(
            snapshot.execute_sql(
                "SELECT COUNT(*) FROM GraphEdges WHERE src_label = 'Event' AND src_id LIKE @prefix",
                params=params,
                param_types=types,
            )
        )[0][0]
    return {"probe_nodes": nodes, "probe_edges": edges}


async def cleanup(database: Any) -> None:
    store = _store(database)
    print(json.dumps({"before": _remaining(database)}))
    for reference_count in REFERENCE_COUNTS:
        nodes, edges = _fixture(reference_count)
        edge_keys = [key for key, _props in edges]
        for start in range(0, len(edge_keys), WRITE_BATCH):
            await store._delete_edges(edge_keys[start : start + WRITE_BATCH])
        node_keys = [key for key, _props in nodes]
        for start in range(0, len(node_keys), WRITE_BATCH):
            await store._delete_nodes(node_keys[start : start + WRITE_BATCH])
    print(json.dumps({"after": _remaining(database)}))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", required=True)
    parser.add_argument("--confirm-database", required=True)
    parser.add_argument("--gcloud", default="gcloud")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("load")
    commands.add_parser("cleanup")
    run = commands.add_parser("measure")
    run.add_argument("--label", required=True)
    run.add_argument("--output", type=Path, required=True)
    arguments = parser.parse_args()
    if arguments.database != arguments.confirm_database:
        parser.error("--confirm-database must repeat --database exactly")
    database = _open(arguments.database, arguments.gcloud)
    if arguments.command == "load":
        asyncio.run(load(database))
    elif arguments.command == "cleanup":
        asyncio.run(cleanup(database))
    else:
        result = asyncio.run(measure(database, arguments.label))
        arguments.output.write_text(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
