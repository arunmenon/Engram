"""Overlapping names and concurrent requests for three Spanner read paths (#168, #169, #170).

Reuses the data and helpers of the three single-client probes, on one explicitly
named, dedicated Spanner database:

- text discovery (#168): a second company with the same supplier codes and names,
  asked with the node search index off and on;
- newest source event (#170): two companies sharing every supplier name;
- neighbour reads (#169): the high-degree hubs.

Each path is first asked one request at a time to fix its answers, then with 1, 4
and 8 requests in flight. A concurrent answer must equal the single-request answer.
Credentials come from the local gcloud login and are never printed or written.

    PYTHONPATH=src:scripts python scripts/engram_overlap_concurrency_probe.py \
        --database projects/P/instances/I/databases/D --confirm-database <same> load
    ... measure --output results.json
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
from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any

import engram_latest_source_event_probe as latest
import engram_neighbor_read_probe as neighbor
import engram_text_search_probe as text

from context_graph.ports.pack_graph import NodeRef

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable

OTHER_COMPANY = "textprobe2"
UNRELATED = 5000
LEVELS = (1, 4, 8)
REQUESTS_PER_LEVEL = 48
# (name, question, the only ids allowed back, or None when the answer is only recorded)
TEXT_QUESTIONS: tuple[tuple[str, str, str | None], ...] = (
    ("words, no company", "kestrel fasteners", None),
    ("identifier, no company", "KES-004", None),
    ("identifier in the first company", f"{text.COMPANY} KES-004", text.COMPANY),
    ("identifier in the second company", f"{OTHER_COMPANY} KES-004", OTHER_COMPANY),
    ("nothing matches", "ZZX-777777777 quasar", None),
)


def _other_matching() -> list[tuple[tuple[str, str], dict[str, Any]]]:
    """The first company's matching suppliers again, under the second company."""
    rows = []
    for (_label, _node_id), props in text._matching():
        node_id = f"Supplier:{OTHER_COMPANY}|{props['supplier_id']}"
        rows.append(
            (("Supplier", node_id), {**props, "node_id": node_id, "company_id": OTHER_COMPANY})
        )
    return rows


def _digest(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def _percentile(sorted_values: list[float], fraction: float) -> float:
    return round(sorted_values[math.ceil(len(sorted_values) * fraction) - 1], 1)


async def load(database: Any) -> None:
    await text.load(database, UNRELATED)
    store = text._store(database)
    await store._upsert_nodes(_other_matching())
    print(json.dumps({"second_company_suppliers": len(_other_matching())}), flush=True)
    await latest.load(database)


async def _outcome(request: Callable[[], Awaitable[Any]]) -> tuple[Any, float]:
    """(what came back or how it failed, milliseconds)."""
    started = time.perf_counter()
    try:
        answer: Any = await request()
    except Exception as error:  # recorded, not hidden: a failure is an outcome
        answer = {"error": type(error).__name__, "message": str(error)[:200]}
    return answer, (time.perf_counter() - started) * 1000


async def _under_load(
    requests: list[Callable[[], Awaitable[Any]]], single: list[str]
) -> list[dict[str, Any]]:
    """Run the requests round-robin at each level; compare with the single answers."""
    levels = []
    for level in LEVELS:
        order = [index % len(requests) for index in range(REQUESTS_PER_LEVEL)]
        pending = iter(order)
        timings: list[float] = []
        different: list[int] = []
        failed = 0

        async def worker(
            pending: Any = pending, timings: list[float] = timings, different: list[int] = different
        ) -> int:
            failures = 0
            for index in pending:
                answer, elapsed = await _outcome(requests[index])
                timings.append(elapsed)
                failures += isinstance(answer, dict) and "error" in answer
                if _digest(answer) != single[index]:
                    different.append(index)
            return failures

        started = time.perf_counter()
        failed = sum(await asyncio.gather(*(worker() for _ in range(level))))
        wall = time.perf_counter() - started
        timings.sort()
        levels.append(
            {
                "requests_in_flight": level,
                "requests": len(timings),
                "failed_requests": failed,
                "answers_different_from_single_request": len(different),
                "requests_per_second": round(len(timings) / wall, 1),
                "p50_ms": round(statistics.median(timings), 1),
                "p95_ms": _percentile(timings, 0.95),
                "p99_ms": _percentile(timings, 0.99),
                "max_ms": round(timings[-1], 1),
            }
        )
        print(json.dumps(levels[-1]), flush=True)
    return levels


def _ask_text(retriever: Any, question: str) -> Callable[[], Awaitable[Any]]:
    from context_graph.retrieval.artifacts import ArtifactQuery

    async def request() -> Any:
        response = await retriever.retrieve(ArtifactQuery(question))
        return {
            "ids": sorted(response.nodes),
            "body": _digest(response.model_dump(mode="json", exclude={"meta"})),
        }

    return request


async def _text(database: Any) -> dict[str, Any]:
    modes: dict[str, Any] = {}
    for mode, indexed in (("whole read", False), ("search index", True)):
        retriever = text._retriever(text._store(database, indexed))

        requests = [_ask_text(retriever, question) for _name, question, _allowed in TEXT_QUESTIONS]
        questions = []
        for (name, question, allowed), request in zip(TEXT_QUESTIONS, requests, strict=True):
            await _outcome(request)  # warm the session
            answer, _elapsed = await _outcome(request)
            again, _elapsed = await _outcome(request)
            ids = answer.get("ids", [])
            questions.append(
                {
                    "question": name,
                    "text": question,
                    "answer": answer,
                    "same_answer_on_repeat": _digest(answer) == _digest(again),
                    "unrelated_ids_returned": [i for i in ids if "|UNR-" in i],
                    "only_the_named_company": None
                    if allowed is None
                    else bool(ids) and all(i.startswith(f"Supplier:{allowed}|") for i in ids),
                }
            )
            print(json.dumps({"mode": mode, **questions[-1]}), flush=True)
        single = [_digest(question["answer"]) for question in questions]
        modes[mode] = {"questions": questions, "under_load": await _under_load(requests, single)}
    whole, indexed_answers = (
        [_digest(q["answer"]) for q in modes[mode]["questions"]]
        for mode in ("whole read", "search index")
    )
    return {"same_answers_with_and_without_the_index": whole == indexed_answers, **modes}


async def _latest(database: Any) -> dict[str, Any]:
    from context_graph.retrieval.artifacts import ArtifactQuery

    retriever = latest._retriever(latest._store(database), latest.NEIGHBOR_LIMIT)

    def ask(record: str) -> Callable[[], Awaitable[Any]]:
        async def request() -> Any:
            response = await retriever.retrieve(ArtifactQuery("", seed_node_ids=(record,)))
            node = response.nodes.get(record)
            return {
                "ids": sorted(response.nodes),
                "cited": node.provenance.event_id if node and node.provenance else None,
                "truncated": response.meta.truncated,
            }

        return request

    cases = latest._cases()
    requests = [ask(record) for _company, record, _degree, _shape in cases]
    records = []
    for (company, record, degree, shape), request in zip(cases, requests, strict=True):
        await _outcome(request)  # warm the session
        answer, _elapsed = await _outcome(request)
        expected = latest._expected(latest._events(company, degree, shape))
        cited = answer.get("cited")
        twin = latest._record("eu" if company == "us" else "us", degree)
        records.append(
            {
                "record": record,
                "source_events": degree,
                "answer": answer,
                "cites_newest": cited == expected,
                "silently_wrong": cited != expected and not answer.get("truncated"),
                "same_name_record_of_other_company_returned": twin in answer.get("ids", []),
                "cited_event_belongs_to_record": bool(
                    cited and cited.startswith(f"{latest.PREFIX}-{company}-{degree:05d}-")
                ),
            }
        )
    print(json.dumps({"latest_records": len(records)}), flush=True)
    single = [_digest(record["answer"]) for record in records]
    return {"records": records, "under_load": await _under_load(requests, single)}


async def _neighbors(database: Any) -> dict[str, Any]:
    view = neighbor._view(neighbor._store(database))

    def ask(hubs: list[str], edge_types: list[str], direction: str) -> Callable[[], Awaitable[Any]]:
        async def request() -> Any:
            refs = [NodeRef("Supplier", hub, "supplier_id") for hub in hubs]
            rows = await view.neighbors(refs, edge_types, direction, neighbor.LIMIT)
            return {"returned": len(rows), "body": _digest(rows)}

        return request

    calls = neighbor._calls()
    requests = [ask(hubs, edge_types, direction) for _case, hubs, edge_types, direction in calls]
    reads = []
    for (case, _hubs, _edge_types, _direction), request in zip(calls, requests, strict=True):
        await _outcome(request)  # warm the session
        answer, _elapsed = await _outcome(request)
        reads.append({"case": case, "answer": answer})
    print(json.dumps({"neighbour_reads": len(reads)}), flush=True)
    single = [_digest(read["answer"]) for read in reads]
    return {"reads": reads, "under_load": await _under_load(requests, single)}


async def measure(database: Any) -> dict[str, Any]:
    return {
        "measured_at": datetime.now(UTC).isoformat(),
        "levels": list(LEVELS),
        "requests_per_level": REQUESTS_PER_LEVEL,
        **text._population(database),
        "text_discovery": await _text(database),
        "newest_source_event": await _latest(database),
        "neighbour_reads": await _neighbors(database),
    }


def _second_company_rows(database: Any) -> int:
    from google.cloud.spanner_v1 import param_types

    with database.snapshot() as snapshot:
        rows = list(
            snapshot.execute_sql(
                "SELECT COUNT(*) FROM GraphNodes WHERE label = 'Supplier' AND node_id LIKE @mine",
                params={"mine": f"Supplier:{OTHER_COMPANY}|%"},
                param_types={"mine": param_types.STRING},
            )
        )
    return int(rows[0][0])


async def cleanup(database: Any) -> None:
    await text.cleanup(database, UNRELATED)
    store = text._store(database)
    print(json.dumps({"second_company_before": _second_company_rows(database)}))
    await store._delete_nodes([key for key, _props in _other_matching()])
    print(json.dumps({"second_company_after": _second_company_rows(database)}))
    await latest.cleanup(database)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", required=True)
    parser.add_argument("--confirm-database", required=True)
    parser.add_argument("--gcloud", default="gcloud")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("load")
    commands.add_parser("cleanup")
    commands.add_parser("measure").add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.database != args.confirm_database:
        parser.exit(1, "Confirmation does not match the database resource\n")
    database = neighbor._open(args.database, args.gcloud)
    if args.command == "load":
        asyncio.run(load(database))
    elif args.command == "cleanup":
        asyncio.run(cleanup(database))
    else:
        args.output.write_text(json.dumps(asyncio.run(measure(database)), indent=2) + "\n")


if __name__ == "__main__":
    main()
