"""Check on hosted Spanner that a read budget ends the query in Spanner (#32). Read-only.

Runs one deliberately slow query twice against a named database:
  control: the caller stops waiting after the budget, the client gets no deadline
  budget:  the same budget is passed to the client through read_budget
After each, it asks Spanner which queries are still active.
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
SETTLE_SECONDS = 3.0
ACTIVE = "SELECT COUNT(*) FROM spanner_sys.oldest_active_queries WHERE STRPOS(text, @marker) > 0"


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
    outcome = "finished"
    task: asyncio.Task[Any] | None = None
    try:
        if name == "control":
            task = asyncio.ensure_future(store._query(slow_query(marker, rows)))
            await asyncio.wait_for(asyncio.shield(task), BUDGET_SECONDS)
        else:
            with read_budget(BUDGET_SECONDS):
                await store._query(slow_query(marker, rows))
    except Exception as error:
        outcome = type(error).__name__
    caller_seconds = round(time.perf_counter() - started, 2)
    await asyncio.sleep(SETTLE_SECONDS)
    still_active = await active_count(store, marker)
    finished_after = None
    if task is not None:
        await task
        finished_after = round(time.perf_counter() - started, 2)
    return {
        "case": name,
        "caller_outcome": outcome,
        "caller_waited_s": caller_seconds,
        f"active_in_spanner_after_{SETTLE_SECONDS:.0f}s": still_active,
        "uncancelled_query_ran_for_s": finished_after,
    }


async def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", required=True)
    parser.add_argument("--gcloud", default="gcloud")
    parser.add_argument("--rows", type=int, default=1000)
    args = parser.parse_args()
    store = SpannerGraphStore(open_database(args.database, args.gcloud))
    for name in ("control", "budget"):
        print(json.dumps(await run_case(store, name, args.rows)), flush=True)


if __name__ == "__main__":
    asyncio.run(main())
