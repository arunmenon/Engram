"""Measure rows read and latency of PackGraph.neighbors at high-degree records (#169).

Loads synthetic hubs into one explicitly named, dedicated Spanner database and times
the adapter's neighbour read. Run before and after a change to compare. Credentials
come from the local gcloud login and are never printed or written.

    PYTHONPATH=src python scripts/engram_neighbor_read_probe.py \
        --database projects/P/instances/I/databases/D --confirm-database <same> load
    ... measure --label baseline --output results.json
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import math
import statistics
import subprocess
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from context_graph.ports.pack_graph import NodeRef

DEGREES = (100, 1000, 10000)
WANTED, OTHER, LIMIT, REPEATS = "ORDERED_FROM", "AUDITED_BY", 50, 15
WANTED_SPARSE = 10


def _open(resource: str, gcloud: str) -> Any:
    from google.cloud import spanner
    from google.cloud.spanner_v1.pool import BurstyPool
    from google.oauth2.credentials import Credentials

    def refresh(_request: Any, _scopes: Any) -> tuple[str, datetime]:
        done = subprocess.run(
            [gcloud, "auth", "print-access-token"], check=True, capture_output=True, text=True
        )
        # gcloud access tokens last an hour; refreshing mid-call stalled a long load.
        expiry = datetime.now(UTC).replace(tzinfo=None) + timedelta(minutes=45)
        return done.stdout.strip(), expiry

    _, project, _, instance, _, database = resource.split("/")
    token, expiry = refresh(None, None)
    client = spanner.Client(
        project=project, credentials=Credentials(token, expiry=expiry, refresh_handler=refresh)
    )
    return client.instance(instance).database(database, pool=BurstyPool())


def _store(database: Any) -> Any:
    from context_graph.adapters.spanner.graph import SpannerGraphStore

    return SpannerGraphStore(database)


def _hubs() -> list[tuple[str, int, int]]:
    """(hub id, wanted edges, unrelated edges)."""
    sparse = [(f"sparse-{n}", WANTED_SPARSE, n - WANTED_SPARSE) for n in DEGREES]
    dense = [(f"dense-{n}", n, 0) for n in DEGREES]
    return sparse + dense


async def load(database: Any, only: str | None = None) -> None:
    from context_graph.adapters.spanner.schema import schema_statements

    with database.snapshot() as snapshot:
        tables = [
            row[0]
            for row in snapshot.execute_sql(
                "SELECT table_name FROM information_schema.tables WHERE table_schema = ''"
            )
        ]
    if "GraphEdges" not in tables:
        database.update_ddl(schema_statements(384)).result(600)
    store = _store(database)
    for hub, wanted, other in _hubs():
        if only is not None and hub != only:
            continue
        hub_key = ("Supplier", hub)
        nodes = [(hub_key, {"supplier_id": hub})]
        edges = []
        for index in range(wanted):
            key = ("PurchaseOrder", f"{hub}|PO-{index:06d}")
            nodes.append((key, {"order_id": key[1]}))
            edges.append(((key, WANTED, hub_key), {}))
        for index in range(other):
            key = ("Audit", f"{hub}|AU-{index:06d}")
            nodes.append((key, {"audit_id": key[1]}))
            edges.append(((key, OTHER, hub_key), {}))
        for start in range(0, len(nodes), 500):
            await store._upsert_nodes(nodes[start : start + 500])
        written = 0
        for start in range(0, len(edges), 500):
            written += await store._upsert_edges(edges[start : start + 500])
        print(json.dumps({"hub": hub, "nodes": len(nodes), "edges_written": written}), flush=True)


def _view(store: Any) -> Any:
    """The read path retrieval uses: the store behind a pack selection."""
    from context_graph.adapters.composed_reads import ComposedReadView, ReadScope

    scope = ReadScope(
        "neighbor-read-probe",
        frozenset({"Supplier", "PurchaseOrder", "Audit"}),
        frozenset({("PurchaseOrder", WANTED, "Supplier"), ("Audit", OTHER, "Supplier")}),
        (("Supplier", "supplier_id"), ("PurchaseOrder", "order_id"), ("Audit", "audit_id")),
    )
    return ComposedReadView(store, scope)


def _calls() -> list[tuple[str, list[str], list[str], str]]:
    """(case, hubs, edge types, direction)."""
    single = [(hub, [hub], [WANTED], "in") for hub, _wanted, _other in _hubs()]
    every = [hub for hub, _wanted, _other in _hubs()]
    return [*single, ("all six hubs, both types, both directions", every, [WANTED, OTHER], "both")]


async def measure(database: Any, label: str) -> dict[str, Any]:
    store = _store(database)
    counts = {"calls": 0, "rows": 0}
    original_read, original_query = store._read, store._query

    async def read(*args: Any, **kwargs: Any) -> list[list[Any]]:
        rows = await original_read(*args, **kwargs)
        counts["calls"] += 1
        counts["rows"] += len(rows)
        return rows

    async def query(*args: Any, **kwargs: Any) -> list[list[Any]]:
        rows = await original_query(*args, **kwargs)
        counts["calls"] += 1
        counts["rows"] += len(rows)
        return rows

    # Every Spanner read the adapter makes goes through one of these two methods.
    store._read, store._query = read, query  # type: ignore[method-assign]
    cases = []
    for path, graph in (("store", store), ("selection view", _view(store))):
        for case, hubs, edge_types, direction in _calls():
            refs = [NodeRef("Supplier", hub, "supplier_id") for hub in hubs]
            await graph.neighbors(refs, edge_types, direction, LIMIT)  # warm the session
            timings: list[float] = []
            rows: list[dict[str, Any]] = []
            for _ in range(REPEATS):
                counts.update(calls=0, rows=0)
                started = time.perf_counter()
                rows = await graph.neighbors(refs, edge_types, direction, LIMIT)
                timings.append((time.perf_counter() - started) * 1000)
            timings.sort()
            answer = [[r["edge_type"], r["source_key"], r["target_key"]] for r in rows]
            cases.append(
                {
                    "path": path,
                    "case": case,
                    "limit": LIMIT,
                    "returned": len(rows),
                    "only_requested_types": all(r["edge_type"] in edge_types for r in rows),
                    "answer_sha256": hashlib.sha256(json.dumps(answer).encode()).hexdigest(),
                    "sdk_calls": counts["calls"],
                    "rows_to_adapter": counts["rows"],
                    "p50_ms": round(statistics.median(timings), 1),
                    "p95_ms": round(timings[math.ceil(len(timings) * 0.95) - 1], 1),
                    "max_ms": round(timings[-1], 1),
                    "samples": REPEATS,
                }
            )
            print(json.dumps(cases[-1]), flush=True)
    return {"label": label, "measured_at": datetime.now(UTC).isoformat(), "cases": cases}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", required=True)
    parser.add_argument("--confirm-database", required=True)
    parser.add_argument("--gcloud", default="gcloud")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("load").add_argument("--hub")
    run = commands.add_parser("measure")
    run.add_argument("--label", required=True)
    run.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.database != args.confirm_database:
        parser.exit(1, "Confirmation does not match the database resource\n")
    database = _open(args.database, args.gcloud)
    if args.command == "load":
        asyncio.run(load(database, args.hub))
    else:
        result = asyncio.run(measure(database, args.label))
        args.output.write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
