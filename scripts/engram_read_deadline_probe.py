"""Check on hosted Spanner that a read budget ends the query in Spanner (#32). Read-only.

Runs one deliberately slow query twice against a named database:
  control: the caller stops waiting after the budget, the client gets no deadline
  budget:  the same budget is passed to the client through read_budget
After each, it asks Spanner at several points after the deadline whether the query
is still active. A case counts only when the caller saw the expected error.

Limits: one artificial workload (a JSON comparison across a cross join). It shows the
client deadline ends that query; it does not measure backend work after cancellation,
and it does not exercise keyed reads, graph traversal, the tenant check or concurrency.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import subprocess
import time
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from context_graph.adapters.spanner.graph import SpannerGraphStore
from context_graph.ports.deadlines import read_budget

BUDGET_SECONDS = 1.0
# Seconds after the deadline at which Spanner is asked whether the query is still active.
SAMPLE_OFFSETS = (0.5, 1.0, 2.0, 3.0)
ACTIVE = "SELECT COUNT(*) FROM spanner_sys.oldest_active_queries WHERE STRPOS(text, @marker) > 0"
EXPECTED_OUTCOME = {"control": "TimeoutError", "budget": "StorageTimeoutError"}


def open_database(resource: str, gcloud: str) -> Any:
    from google.cloud import spanner
    from google.cloud.spanner_v1.pool import BurstyPool
    from google.oauth2.credentials import Credentials

    def refresh(_request: Any, _scopes: Any) -> tuple[str, datetime]:
        done = subprocess.run(
            [gcloud, "auth", "print-access-token"], check=True, capture_output=True, text=True
        )
        return done.stdout.strip(), datetime.now(UTC).replace(tzinfo=None) + timedelta(minutes=45)

    _, project, _, instance, _, database = resource.split("/")
    token, expiry = refresh(None, None)
    client = spanner.Client(
        project=project, credentials=Credentials(token, expiry=expiry, refresh_handler=refresh)
    )
    return client.instance(instance).database(database, pool=BurstyPool())


def slow_query(marker: str, rows: int) -> str:
    return (
        f"SELECT COUNT(*) /* {marker} */ FROM GraphNodes a "
        f"CROSS JOIN (SELECT props FROM GraphNodes LIMIT {rows}) b "
        "WHERE TO_JSON_STRING(a.props) > TO_JSON_STRING(b.props)"
    )


async def active_count(store: SpannerGraphStore, marker: str) -> int:
    from google.cloud.spanner_v1 import param_types

    rows = await store._query(ACTIVE, {"marker": marker}, {"marker": param_types.STRING})
    return int(rows[0][0])


async def run_case(store: SpannerGraphStore, name: str, rows: int) -> dict[str, Any]:
    marker = f"deadline-probe-{name}-{uuid.uuid4().hex[:8]}"
    started = time.perf_counter()
    deadline = started + BUDGET_SECONDS
    outcome = "finished"
    finished_at: list[float] = []
    task: asyncio.Task[Any] | None = None
    try:
        if name == "control":
            task = asyncio.ensure_future(store._query(slow_query(marker, rows)))
            task.add_done_callback(lambda _done: finished_at.append(time.perf_counter()))
            await asyncio.wait_for(asyncio.shield(task), BUDGET_SECONDS)
        else:
            with read_budget(BUDGET_SECONDS):
                await store._query(slow_query(marker, rows))
    except Exception as error:
        outcome = type(error).__name__
    caller_seconds = round(time.perf_counter() - started, 2)
    # Each sample records when it was really taken. If the call returned late, the
    # samples are late too, and the output shows it instead of claiming the planned offset.
    samples: list[dict[str, float | int]] = []
    for offset in SAMPLE_OFFSETS:
        await asyncio.sleep(max(deadline + offset - time.perf_counter(), 0))
        taken_at = round(time.perf_counter() - deadline, 2)
        samples.append(
            {
                "planned_s_after_deadline": offset,
                "taken_s_after_deadline": taken_at,
                "active": await active_count(store, marker),
            }
        )
    if task is not None:
        await task
    return {
        "case": name,
        "caller_outcome": outcome,
        "outcome_as_expected": outcome == EXPECTED_OUTCOME[name],
        "caller_waited_s": caller_seconds,
        "active_in_spanner_after_deadline": samples,
        "uncancelled_query_ran_for_s": round(finished_at[0] - started, 2) if finished_at else None,
    }


async def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", required=True)
    parser.add_argument("--gcloud", default="gcloud")
    parser.add_argument("--rows", type=int, default=1000)
    parser.add_argument("--repeats", type=int, default=3)
    args = parser.parse_args()
    store = SpannerGraphStore(open_database(args.database, args.gcloud))
    unexpected = 0
    for _ in range(args.repeats):
        for name in ("control", "budget"):
            result = await run_case(store, name, args.rows)
            unexpected += not result["outcome_as_expected"]
            print(json.dumps(result), flush=True)
    if unexpected:
        raise SystemExit(f"{unexpected} case(s) did not end with the expected error")


if __name__ == "__main__":
    asyncio.run(main())
