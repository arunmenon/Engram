"""Trace and time free-text artifact discovery as unrelated records grow (#168).

Loads a fixed set of matching Procurement suppliers and a growing number of unrelated
ones into one explicitly named, dedicated Spanner database, then asks free-text
questions through the artifact retriever over the pack selection view. Every Spanner
read is recorded with the record types it covered and the discovery stage that issued
it. Run at each size, before and after a change. Credentials come from the local
gcloud login and are never printed or written.

    PYTHONPATH=src:scripts python scripts/engram_text_search_probe.py \
        --database projects/P/instances/I/databases/D --confirm-database <same> \
        load --unrelated 5000
    ... measure --label baseline --output results.json
    ... profile --output server-profile.json
    ... cleanup --unrelated 20000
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
from typing import Any

from engram_neighbor_read_probe import _open

PACK_DIRECTORY = Path(__file__).resolve().parents[1] / "docs/examples/procurement"
COMPANY = "textprobe"
MATCHING = 8
REPEATS = 20
WORDS = ("amber", "birch", "cobalt", "delta", "ember", "fjord", "garnet", "harbor", "indigo")
# (name, question, ids expected back)
QUESTIONS = (
    ("words only", "kestrel fasteners", "matching"),
    ("one identifier", "KES-004", "one"),
    ("unknown identifier, then words", "ZZX-777777777 kestrel fasteners", "matching"),
    ("nothing matches", "ZZX-777777777 quasar", "none"),
)


def _store(database: Any, node_search_index: bool = False) -> Any:
    from context_graph.adapters.spanner.graph import SpannerGraphStore

    if node_search_index:
        return SpannerGraphStore(database, node_search_index=True)
    return SpannerGraphStore(database)


def _supplier(code: str, name: str) -> tuple[tuple[str, str], dict[str, Any]]:
    node_id = f"Supplier:{COMPANY}|{code}"
    return ("Supplier", node_id), {
        "node_id": node_id,
        "company_id": COMPANY,
        "supplier_id": code,
        "name": name,
    }


def _matching() -> list[tuple[tuple[str, str], dict[str, Any]]]:
    return [_supplier(f"KES-{n:03d}", f"Kestrel Fasteners {n:02d}") for n in range(MATCHING)]


def _unrelated(count: int) -> list[tuple[tuple[str, str], dict[str, Any]]]:
    rows = []
    for n in range(count):
        digest = hashlib.sha256(f"unrelated|{n}".encode()).digest()
        name = f"Vendor {WORDS[digest[0] % len(WORDS)]} {WORDS[digest[1] % len(WORDS)]} {n}"
        rows.append(_supplier(f"UNR-{n:06d}", name))
    return rows


def _expected(kind: str) -> list[str]:
    matching = sorted(key[1] for key, _props in _matching())
    return {"matching": matching, "one": [f"Supplier:{COMPANY}|KES-004"], "none": []}[kind]


async def load(database: Any, unrelated: int) -> None:
    store = _store(database)
    nodes = [*_matching(), *_unrelated(unrelated)]
    for start in range(0, len(nodes), 500):
        await store._upsert_nodes(nodes[start : start + 500])
    print(json.dumps({"loaded": len(nodes), **_population(database)}))


def _population(database: Any) -> dict[str, Any]:
    """How many rows each searched record type holds, and how many are this probe's."""
    from google.cloud.spanner_v1 import param_types

    with database.snapshot(multi_use=True) as snapshot:
        by_label = {
            label: count
            for label, count in snapshot.execute_sql(
                "SELECT label, COUNT(*) FROM GraphNodes WHERE label IN UNNEST(@labels) "
                "GROUP BY label",
                params={"labels": _seed_types()},
                param_types={"labels": param_types.Array(param_types.STRING)},
            )
        }
        probe = list(
            snapshot.execute_sql(
                "SELECT COUNT(*) FROM GraphNodes WHERE label = 'Supplier' AND node_id LIKE @mine",
                params={"mine": f"Supplier:{COMPANY}|%"},
                param_types={"mine": param_types.STRING},
            )
        )[0][0]
    return {"rows_by_searched_type": by_label, "probe_rows": probe}


def _bundle() -> Any:
    from context_graph.domain.pack_bundle import resolve_bundle
    from context_graph.ontology.loader import load_registry

    return resolve_bundle(load_registry(["procurement_ops"], [PACK_DIRECTORY], builtin_packs=[]))


def _seed_types() -> list[str]:
    return [
        name
        for pack in _bundle().registry.packs
        if pack.name == "procurement_ops"
        for name in pack.retrieval.seed_types
    ]


def _retriever(store: Any) -> Any:
    """The artifact retriever over the pack selection view, as the API builds it."""
    from context_graph.adapters.composed_reads import ComposedReadView, ReadScope
    from context_graph.retrieval.artifacts import ArtifactRetriever

    bundle = _bundle()
    return ArtifactRetriever(
        ComposedReadView(store, ReadScope.from_bundle(bundle)),
        bundle.registry,
        default_max_depth=1,
        seed_limit=10,
        neighbor_limit=200,
        provenance_source="spanner",
    )


def _labels_read(args: tuple[Any, ...]) -> list[str]:
    """Record types one adapter read covers, from its key set or its parameters."""
    if args and args[0] == "GraphNodes" and len(args) > 2:
        keyset = args[2]
        labels = {
            key_range.start_closed[0]
            for key_range in getattr(keyset, "ranges", [])
            if key_range.start_closed
        }
        labels |= {key[0] for key in getattr(keyset, "keys", [])}
        return sorted(labels)
    params = args[1] if len(args) > 1 and isinstance(args[1], dict) else {}
    labels = set(params.get("labels") or params.get("node_labels") or [])
    if "label" in params:
        labels.add(params["label"])
    return sorted(labels)


def _percentile(sorted_values: list[float], fraction: float) -> float:
    return round(sorted_values[math.ceil(len(sorted_values) * fraction) - 1], 1)


async def measure(database: Any, label: str, node_search_index: bool) -> dict[str, Any]:
    from context_graph.retrieval.artifacts import ArtifactQuery

    store = _store(database, node_search_index)
    retriever = _retriever(store)
    trace: list[dict[str, Any]] = []
    stage = {"name": "other"}

    def traced(kind: str, original: Any) -> Any:
        async def call(*args: Any, **kwargs: Any) -> list[list[Any]]:
            rows = await original(*args, **kwargs)
            trace.append(
                {
                    "stage": stage["name"],
                    "read": "key or range read" if kind == "read" else "statement",
                    "types": _labels_read(args),
                    "rows": len(rows),
                    # Size of the rows as text: an approximation of what crossed the wire
                    "approx_bytes": sum(len(str(cell)) for row in rows for cell in row),
                }
            )
            return rows

        return call

    def staged(name: str, original: Any) -> Any:
        async def call(*args: Any, **kwargs: Any) -> Any:
            previous, stage["name"] = stage["name"], name
            try:
                return await original(*args, **kwargs)
            finally:
                stage["name"] = previous

        return call

    # Every Spanner read the adapter makes goes through one of these two methods.
    store._read = traced("read", store._read)  # type: ignore[method-assign]
    store._query = traced("query", store._query)  # type: ignore[method-assign]
    retriever._key_seeds = staged("key-like words", retriever._key_seeds)
    retriever._word_seeds = staged("ordinary words", retriever._word_seeds)
    retriever._attach_provenance = staged("provenance", retriever._attach_provenance)

    population = _population(database)
    cases = []
    for name, question, kind in QUESTIONS:
        expected = _expected(kind)
        timings: list[float] = []
        failures: list[str] = []
        answers: set[str] = set()
        returned: list[str] = []
        reads: list[dict[str, Any]] = []
        truncated = None
        for attempt in range(REPEATS + 1):  # the first run warms the session
            trace.clear()
            started = time.perf_counter()
            try:
                response = await retriever.retrieve(ArtifactQuery(question))
            except Exception as error:  # recorded, not hidden: a failed sample is a result
                failures.append(type(error).__name__)
                continue
            elapsed = (time.perf_counter() - started) * 1000
            returned, reads, truncated = (
                sorted(response.nodes),
                list(trace),
                response.meta.truncated,
            )
            answers.add(
                hashlib.sha256(
                    json.dumps(
                        response.model_dump(mode="json", exclude={"meta"}), sort_keys=True
                    ).encode()
                ).hexdigest()
            )
            if attempt:
                timings.append(elapsed)
        timings.sort()
        by_stage: dict[str, dict[str, int]] = {}
        by_type: dict[str, dict[str, int]] = {}
        for read in reads:
            for group, key in ((by_stage, read["stage"]), *((by_type, t) for t in read["types"])):
                totals = group.setdefault(key, {"reads": 0, "rows": 0, "approx_bytes": 0})
                totals["reads"] += 1
                # A read covering several types is counted under each of them
                totals["rows"] += read["rows"]
                totals["approx_bytes"] += read["approx_bytes"]
        cases.append(
            {
                "question": name,
                "text": question,
                "expected_ids": expected,
                "returned_ids": returned,
                # False when no request succeeded, whatever was expected
                "returns_exactly_expected": bool(answers) and returned == expected,
                "unrelated_ids_returned": [i for i in returned if "|UNR-" in i],
                "reported_truncated": truncated,
                "answer_sha256": sorted(answers),
                "same_answer_every_repeat": len(answers) == 1,
                "sdk_calls": len(reads),
                "rows_to_adapter": sum(read["rows"] for read in reads),
                "approx_bytes_to_adapter": sum(read["approx_bytes"] for read in reads),
                "by_stage": by_stage,
                "by_type": by_type,
                "reads": reads,
                "samples": len(timings),
                "failed_samples": failures,
                "p50_ms": round(statistics.median(timings), 1) if timings else None,
                "p95_ms": _percentile(timings, 0.95) if timings else None,
                "p99_ms": _percentile(timings, 0.99) if timings else None,
            }
        )
        print(json.dumps({k: v for k, v in cases[-1].items() if k != "reads"}), flush=True)
    return {
        "label": label,
        "node_search_index": node_search_index,
        "measured_at": datetime.now(UTC).isoformat(),
        **population,
        "cases": cases,
    }


async def profile(database: Any) -> dict[str, Any]:
    """Server statistics for each indexed text-search statement of one question.

    Captures the statements the adapter sends for the two-stage question, then runs
    each once more in Spanner's PROFILE mode, which returns what the server did.
    """
    from google.cloud.spanner_v1 import ExecuteSqlRequest

    from context_graph.retrieval.artifacts import ArtifactQuery

    store = _store(database, node_search_index=True)
    sent: list[tuple[Any, ...]] = []
    original_query = store._query

    async def capture(*args: Any, **kwargs: Any) -> list[list[Any]]:
        sent.append(args)
        return await original_query(*args, **kwargs)

    store._query = capture  # type: ignore[method-assign]
    await _retriever(store).retrieve(ArtifactQuery(QUESTIONS[2][1]))
    profiles = []
    for sql, params, types in (args[:3] for args in sent if "SEARCH_SUBSTRING" in args[0]):
        with database.snapshot() as snapshot:
            result = snapshot.execute_sql(
                sql,
                params=params,
                param_types=types,
                query_mode=ExecuteSqlRequest.QueryMode.PROFILE,
            )
            returned = len(list(result))
            server = {key: str(value) for key, value in dict(result.stats.query_stats).items()}
        server.pop("query_text", None)
        profiles.append(
            {
                "types": params["labels"],
                "terms": [value for name, value in sorted(params.items()) if name != "labels"],
                "rows_returned": returned,
                "server_statistics": server,
            }
        )
        print(json.dumps(profiles[-1]), flush=True)
    return {
        "measured_at": datetime.now(UTC).isoformat(),
        "question": QUESTIONS[2][1],
        **_population(database),
        "statements": profiles or "none sent: the adapter read the types whole",
    }


async def cleanup(database: Any, unrelated: int) -> None:
    store = _store(database)
    print(json.dumps({"before": _population(database)["probe_rows"]}))
    keys = [key for key, _props in [*_matching(), *_unrelated(unrelated)]]
    for start in range(0, len(keys), 500):
        await store._delete_nodes(keys[start : start + 500])
    print(json.dumps({"after": _population(database)["probe_rows"]}))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", required=True)
    parser.add_argument("--confirm-database", required=True)
    parser.add_argument("--gcloud", default="gcloud")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("load").add_argument("--unrelated", type=int, required=True)
    commands.add_parser("cleanup").add_argument("--unrelated", type=int, required=True)
    commands.add_parser("profile").add_argument("--output", type=Path, required=True)
    run = commands.add_parser("measure")
    run.add_argument("--label", required=True)
    run.add_argument("--output", type=Path, required=True)
    run.add_argument(
        "--node-search-index",
        action="store_true",
        help="read through the node search index (the database must have it)",
    )
    args = parser.parse_args()
    if args.database != args.confirm_database:
        parser.exit(1, "Confirmation does not match the database resource\n")
    database = _open(args.database, args.gcloud)
    if args.command == "load":
        asyncio.run(load(database, args.unrelated))
    elif args.command == "cleanup":
        asyncio.run(cleanup(database, args.unrelated))
    elif args.command == "profile":
        args.output.write_text(json.dumps(asyncio.run(profile(database)), indent=2) + "\n")
    else:
        result = asyncio.run(measure(database, args.label, args.node_search_index))
        args.output.write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
