"""Measure rows returned and latency of PackGraph equality lookups on Spanner (#167).

Uses the records loaded by the neighbour-read probe (labels Supplier, PurchaseOrder,
Audit) in one explicitly named, dedicated database. Read-only. Credentials come from
the local gcloud login and are never printed or written.

    PYTHONPATH=src python scripts/engram_node_lookup_probe.py \\
        --database projects/P/instances/I/databases/D --confirm-database <same> \\
        --label baseline --output results.json
"""

from __future__ import annotations

import argparse
import asyncio
import itertools
import json
import math
import statistics
import subprocess
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

REPEATS = 15
CASES = [
    ("one supplier by key property", "Supplier", [{"supplier_id": "dense-1000"}]),
    ("one order by business key", "PurchaseOrder", [{"order_id": "dense-10000|PO-004242"}]),
    ("one audit by business key", "Audit", [{"audit_id": "sparse-10000|AU-004242"}]),
    ("no such order", "PurchaseOrder", [{"order_id": "absent"}]),
    (
        "20 orders in one batch",
        "PurchaseOrder",
        [{"order_id": f"dense-10000|PO-{n * 400:06d}"} for n in range(20)],
    ),
]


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

    store._read, store._query = read, query  # type: ignore[method-assign]
    from context_graph.adapters.composed_reads import ComposedReadView, ReadScope

    scope = ReadScope(
        "node-lookup-probe",
        frozenset({"Supplier", "PurchaseOrder", "Audit"}),
        frozenset(),
        (("Supplier", "supplier_id"), ("PurchaseOrder", "order_id"), ("Audit", "audit_id")),
    )
    cases = []
    paths = [("store", store), ("selection view", ComposedReadView(store, scope))]
    for (path, graph), (name, node_label, conditions) in itertools.product(paths, CASES):

        async def run(
            graph: Any = graph, node_label: str = node_label, conditions: Any = conditions
        ) -> list[Any]:
            if len(conditions) == 1:
                return [await graph.find_nodes(node_label, conditions[0], 2)]
            return await graph.find_nodes_matching(node_label, conditions, 2)

        await run()
        timings: list[float] = []
        answers: list[Any] = []
        for _ in range(REPEATS):
            counts.update(calls=0, rows=0)
            started = time.perf_counter()
            answers = await run()
            timings.append((time.perf_counter() - started) * 1000)
        timings.sort()
        cases.append(
            {
                "path": path,
                "case": name,
                "label": node_label,
                "conditions": len(conditions),
                "found": [
                    sorted(str(row.get("node_id") or sorted(row.items())) for row in answer)
                    for answer in answers
                ],
                "sdk_calls": counts["calls"],
                "rows_to_adapter": counts["rows"],
                "p50_ms": round(statistics.median(timings), 1),
                "p95_ms": round(timings[math.ceil(len(timings) * 0.95) - 1], 1),
                "max_ms": round(timings[-1], 1),
                "samples": REPEATS,
            }
        )
        print(json.dumps({**cases[-1], "found": sum(map(len, cases[-1]["found"]))}), flush=True)
    return {"label": label, "measured_at": datetime.now(UTC).isoformat(), "cases": cases}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", required=True)
    parser.add_argument("--confirm-database", required=True)
    parser.add_argument("--gcloud", default="gcloud")
    parser.add_argument("--label", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.database != args.confirm_database:
        parser.exit(1, "Confirmation does not match the database resource\n")
    result = asyncio.run(measure(_open(args.database, args.gcloud), args.label))
    args.output.write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
