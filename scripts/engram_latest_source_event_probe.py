"""Check which source event an artifact answer cites as a record's events grow (#170).

Loads Procurement suppliers with a known number of source events into one explicitly
named, dedicated Spanner database, asks the artifact retriever for each through the
pack selection view, and compares the cited event with an oracle computed from the
generated input alone. Run before and after a change to compare. Credentials come
from the local gcloud login and are never printed or written.

    PYTHONPATH=src:scripts python scripts/engram_latest_source_event_probe.py \
        --database projects/P/instances/I/databases/D --confirm-database <same> load
    ... measure --label baseline --output results.json
    ... cleanup
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import math
import statistics
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from engram_neighbor_read_probe import _open, _store

PACK_DIRECTORY = Path(__file__).resolve().parents[1] / "docs/examples/procurement"
PREFIX = "latest-probe"
RECORD_LABEL = "Supplier"
# Production defaults: retrieval_neighbor_limit and the retriever's scan limit
NEIGHBOR_LIMIT, SCAN_LIMIT, REPEATS = 200, 5000, 30
SMALL_NEIGHBOR_LIMIT = 3
# Source events per record: around both neighbour limits, well above, and above the scan limit
DEGREES = (2, 3, 4, 8, 199, 200, 201, 1000, 6000)
FIRST_MOMENT = datetime(2026, 1, 1, tzinfo=UTC)


def _record(company: str, degree: int) -> str:
    return f"{RECORD_LABEL}:{PREFIX}-{company}|D{degree:05d}"


def _events(company: str, degree: int, shape: str) -> list[tuple[str, str]]:
    """(event id, occurred_at) for one record; the event id says nothing about time.

    ``scattered``: ids are hashes, so the newest falls anywhere in key order.
    ``last``: the newest event has the greatest id of the record.
    ``tied``: the two newest events share one timestamp and have the two greatest ids.
    """
    events = []
    for index in range(degree):
        digest = hashlib.sha256(f"{company}|{degree}|{index}".encode()).hexdigest()[:20]
        moment = FIRST_MOMENT + timedelta(minutes=index)
        events.append((f"{PREFIX}-{company}-{degree:05d}-{digest}", moment.isoformat()))
    if shape == "last":
        newest_moment = events[-1][1]
        events[-1] = (f"{PREFIX}-{company}-{degree:05d}-zzzz-newest", newest_moment)
    if shape == "tied" and degree >= 2:
        # Both tied events sort after every other event of the record
        newest_moment = events[-1][1]
        events[-2] = (f"{PREFIX}-{company}-{degree:05d}-zzzz-tie-a", newest_moment)
        events[-1] = (f"{PREFIX}-{company}-{degree:05d}-zzzz-tie-b", newest_moment)
    return events


def _cases() -> list[tuple[str, str, int, str]]:
    """(company, record id, degree, shape). Two companies share every supplier name."""
    cases = []
    for degree in DEGREES:
        cases.append(("us", _record("us", degree), degree, "scattered"))
        cases.append(("eu", _record("eu", degree), degree, "last"))
    cases += [("tie", _record("tie", degree), degree, "tied") for degree in (4, 8, 201)]
    return cases


def _expected(events: list[tuple[str, str]]) -> str:
    """Oracle: the greatest timestamp; among equals, the smallest event id."""
    latest = max(moment for _event_id, moment in events)
    return min(event_id for event_id, moment in events if moment == latest)


async def load(database: Any) -> None:
    store = _store(database)
    for company, record, degree, shape in _cases():
        events = _events(company, degree, shape)
        nodes: list[tuple[tuple[str, str], dict[str, Any]]] = [
            ((RECORD_LABEL, record), {"node_id": record, "name": "Acme Industrial"})
        ]
        nodes += [
            (
                ("Event", event_id),
                {
                    "event_id": event_id,
                    "occurred_at": moment,
                    "session_id": f"{PREFIX}-{company}",
                    "agent_id": PREFIX,
                    "trace_id": PREFIX,
                    "global_position": f"{index}-0",
                },
            )
            for index, (event_id, moment) in enumerate(events)
        ]
        edges = [
            (((RECORD_LABEL, record), "DERIVED_FROM", ("Event", event_id)), {})
            for event_id, _moment in events
        ]
        for start in range(0, len(nodes), 500):
            await store._upsert_nodes(nodes[start : start + 500])
        written = 0
        for start in range(0, len(edges), 500):
            written += await store._upsert_edges(edges[start : start + 500])
        print(json.dumps({"record": record, "events": degree, "edges_written": written}))


def _retriever(store: Any, neighbor_limit: int) -> Any:
    """The artifact retriever over the pack selection view, as the API builds it."""
    from context_graph.adapters.composed_reads import ComposedReadView, ReadScope
    from context_graph.domain.pack_bundle import resolve_bundle
    from context_graph.ontology.loader import load_registry
    from context_graph.retrieval.artifacts import ArtifactRetriever

    bundle = resolve_bundle(load_registry(["procurement_ops"], [PACK_DIRECTORY], builtin_packs=[]))
    return ArtifactRetriever(
        ComposedReadView(store, ReadScope.from_bundle(bundle)),
        bundle.registry,
        default_max_depth=1,
        seed_limit=10,
        neighbor_limit=neighbor_limit,
        provenance_source="spanner",
        scan_limit=SCAN_LIMIT,
    )


def _percentile(sorted_values: list[float], fraction: float) -> float:
    return round(sorted_values[math.ceil(len(sorted_values) * fraction) - 1], 1)


async def measure(database: Any, label: str) -> dict[str, Any]:
    from context_graph.retrieval.artifacts import ArtifactQuery

    store = _store(database)
    counts = {"calls": 0, "rows": 0, "bytes": 0}
    original_read, original_query = store._read, store._query

    def counted(original: Any) -> Any:
        async def call(*args: Any, **kwargs: Any) -> list[list[Any]]:
            rows = await original(*args, **kwargs)
            counts["calls"] += 1
            counts["rows"] += len(rows)
            # Size of the rows as text: an approximation of what crossed the wire
            counts["bytes"] += sum(len(str(cell)) for row in rows for cell in row)
            return rows

        return call

    # Every Spanner read the adapter makes goes through one of these two methods.
    store._read, store._query = counted(original_read), counted(original_query)  # type: ignore[method-assign]
    results = []
    for neighbor_limit in (SMALL_NEIGHBOR_LIMIT, NEIGHBOR_LIMIT):
        retriever = _retriever(store, neighbor_limit)
        for company, record, degree, shape in _cases():
            if neighbor_limit == SMALL_NEIGHBOR_LIMIT and degree > 8:
                continue
            twin = _record("eu" if company == "us" else "us", degree)
            expected = _expected(_events(company, degree, shape))
            query = ArtifactQuery("", seed_node_ids=(record,))
            timings: list[float] = []
            failures: list[str] = []
            answers: set[str] = set()
            response = None
            reads = {"calls": 0, "rows": 0, "bytes": 0}
            for attempt in range(REPEATS + 1):  # the first run warms the session
                counts.update(calls=0, rows=0, bytes=0)
                started = time.perf_counter()
                try:
                    answer = await retriever.retrieve(query)
                except Exception as error:  # recorded, not hidden: a failed sample is a result
                    failures.append(type(error).__name__)
                    continue
                elapsed = (time.perf_counter() - started) * 1000
                response, reads = answer, dict(counts)
                answers.add(
                    hashlib.sha256(
                        json.dumps(
                            answer.model_dump(mode="json", exclude={"meta"}), sort_keys=True
                        ).encode()
                    ).hexdigest()
                )
                if attempt:
                    timings.append(elapsed)
            timings.sort()
            node = response.nodes.get(record) if response else None
            cited = node.provenance.event_id if node and node.provenance else None
            results.append(
                {
                    "neighbor_limit": neighbor_limit,
                    "scan_limit": SCAN_LIMIT,
                    "record": record,
                    "source_events": degree,
                    "shape": shape,
                    "expected_event": expected,
                    "cited_event": cited,
                    "cites_newest": cited == expected,
                    "reported_truncated": response.meta.truncated if response else None,
                    # Wrong and unflagged is the failure #170 describes
                    "silently_wrong": cited != expected
                    and not (response and response.meta.truncated),
                    # Same supplier names under another company, in the same database.
                    # Requests name a record id, so this checks record identity only.
                    "other_company_record_returned": bool(response and twin in response.nodes),
                    "cited_event_belongs_to_record": bool(
                        cited and cited.startswith(f"{PREFIX}-{company}-{degree:05d}-")
                    ),
                    # One value when every repeat gave the same answer
                    "answer_sha256": sorted(answers),
                    "same_answer_every_repeat": len(answers) == 1,
                    "sdk_calls": reads["calls"],
                    "rows_to_adapter": reads["rows"],
                    "approx_bytes_to_adapter": reads["bytes"],
                    "samples": len(timings),
                    "failed_samples": failures,
                    "p50_ms": round(statistics.median(timings), 1) if timings else None,
                    "p95_ms": _percentile(timings, 0.95) if timings else None,
                    "p99_ms": _percentile(timings, 0.99) if timings else None,
                }
            )
            print(json.dumps(results[-1]), flush=True)
    return {"label": label, "measured_at": datetime.now(UTC).isoformat(), "cases": results}


async def profile(database: Any) -> dict[str, Any]:
    """Server statistics for the newest-neighbour query itself, per record size.

    Captures the statement the adapter sends, then runs it once more in
    Spanner's PROFILE mode, which returns what the server did.
    """
    from google.cloud.spanner_v1 import ExecuteSqlRequest

    from context_graph.ports.pack_graph import NodeRef

    store = _store(database)
    sent: list[tuple[Any, ...]] = []
    original_query = store._query

    async def capture(*args: Any, **kwargs: Any) -> list[list[Any]]:
        sent.append(args)
        return await original_query(*args, **kwargs)

    store._query = capture  # type: ignore[method-assign]
    profiles = []
    for degree in DEGREES:
        record = _record("us", degree)
        sent.clear()
        await store.newest_neighbors(
            [NodeRef(RECORD_LABEL, record)],
            "DERIVED_FROM",
            "out",
            "Event",
            "occurred_at",
            SCAN_LIMIT,
        )
        if not sent:
            profiles.append({"source_events": degree, "server_statistics": "not available"})
            continue
        sql, params, types = sent[0][:3]
        with database.snapshot() as snapshot:
            result = snapshot.execute_sql(
                sql,
                params=params,
                param_types=types,
                query_mode=ExecuteSqlRequest.QueryMode.PROFILE,
            )
            returned = len(list(result))
            statistics_map = dict(result.stats.query_stats)
        profiles.append(
            {
                "source_events": degree,
                "scan_limit": SCAN_LIMIT,
                "rows_returned": returned,
                "server_statistics": {key: str(value) for key, value in statistics_map.items()},
            }
        )
        print(json.dumps(profiles[-1]), flush=True)
    return {"measured_at": datetime.now(UTC).isoformat(), "profiles": profiles}


def _remaining(database: Any) -> dict[str, int]:
    from google.cloud.spanner_v1 import param_types

    params, types = (
        {"prefix": f"{PREFIX}-%", "records": f"%:{PREFIX}-%"},
        {
            "prefix": param_types.STRING,
            "records": param_types.STRING,
        },
    )
    with database.snapshot(multi_use=True) as snapshot:
        nodes = list(
            snapshot.execute_sql(
                "SELECT COUNT(*) FROM GraphNodes WHERE (label = 'Event' AND node_id LIKE @prefix) "
                "OR (label = 'Supplier' AND node_id LIKE @records)",
                params=params,
                param_types=types,
            )
        )[0][0]
        edges = list(
            snapshot.execute_sql(
                "SELECT COUNT(*) FROM GraphEdges WHERE src_label = 'Supplier' "
                "AND src_id LIKE @records",
                params=params,
                param_types=types,
            )
        )[0][0]
    return {"probe_nodes": nodes, "probe_edges": edges}


async def cleanup(database: Any) -> None:
    store = _store(database)
    print(json.dumps({"before": _remaining(database)}))
    for company, record, degree, shape in _cases():
        events = _events(company, degree, shape)
        edges = [
            ((RECORD_LABEL, record), "DERIVED_FROM", ("Event", event_id)) for event_id, _ in events
        ]
        for start in range(0, len(edges), 500):
            await store._delete_edges(edges[start : start + 500])
        nodes = [(RECORD_LABEL, record), *[("Event", event_id) for event_id, _ in events]]
        for start in range(0, len(nodes), 500):
            await store._delete_nodes(nodes[start : start + 500])
    print(json.dumps({"after": _remaining(database)}))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", required=True)
    parser.add_argument("--confirm-database", required=True)
    parser.add_argument("--gcloud", default="gcloud")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("load")
    commands.add_parser("cleanup")
    commands.add_parser("profile").add_argument("--output", type=Path, required=True)
    run = commands.add_parser("measure")
    run.add_argument("--label", required=True)
    run.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.database != args.confirm_database:
        parser.exit(1, "Confirmation does not match the database resource\n")
    database = _open(args.database, args.gcloud)
    if args.command == "load":
        asyncio.run(load(database))
    elif args.command == "cleanup":
        asyncio.run(cleanup(database))
    elif args.command == "profile":
        args.output.write_text(json.dumps(asyncio.run(profile(database)), indent=2) + "\n")
    else:
        result = asyncio.run(measure(database, args.label))
        args.output.write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
