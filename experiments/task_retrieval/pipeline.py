"""Build the experiment graph and expose Engram's API over it.

``experiment()`` does what a deployment does, with the product's own code paths:

1. the events of ``inputs/events.jsonl`` go through ``POST /v1/events/batch``;
2. the projection worker projects them;
3. the pack extraction worker reads each event with the extraction model and
   writes the records and links the experiment packs allow.

Model answers are kept in ``cache/extraction-responses.jsonl`` by prompt hash.
With the cache present no model call is made, so the graph is rebuilt the same
way every time and without credentials. Prompts do not depend on what was
ingested earlier (checked at start), which is what makes the cache complete.

Storage is chosen by ``EXPERIMENT_BACKEND``:

- ``spanner`` (the default, and the backend every reported number comes from):
  set ``CG_SPANNER_PROJECT``, ``CG_SPANNER_INSTANCE`` and ``CG_SPANNER_DATABASE``.
  A missing database is created with the record search index. Ingestion needs an
  empty database; the later stages open the ingested one. Credentials are the
  application default ones, or the local gcloud login when
  ``EXPERIMENT_GCLOUD_BIN`` names the gcloud binary.
- ``memory``: the in-process reference backend, rebuilt on every run. A quick
  check of the scaffold; it says nothing about storage behaviour.
"""

from __future__ import annotations

import asyncio
import contextlib
import hashlib
import json
import os
import subprocess
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import TYPE_CHECKING, Any

import httpx

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

ROOT = Path(__file__).resolve().parent
# A dataset is a directory with its own inputs/, cache/ and out/. The default is
# the agent-trace dataset beside the scripts; EXPERIMENT_DATASET=scenario selects
# the generated company dataset. Packs and the taxonomy are shared.
HERE = ROOT / os.environ["EXPERIMENT_DATASET"] if os.environ.get("EXPERIMENT_DATASET") else ROOT
# Decision models whose routing is compared; a run names the ones it has answers for
PROVIDERS = tuple(os.environ.get("EXPERIMENT_PROVIDERS", "jev,openai").split(","))
EVENTS = HERE / "inputs" / "events.jsonl"
PACKS = ROOT / "packs"
CACHE = HERE / "cache" / "extraction-responses.jsonl"
TRUSTED_SOURCE = "synthetic-agent"
INGEST_BATCH = 200
# The extraction worker handles one event at a time; a large dataset needs more hours
EXTRACTION_HOURS = float(os.environ.get("EXPERIMENT_EXTRACTION_HOURS", "4"))
# Event embeddings: off (none are written), type (the engine's default text: event
# type and tool name), content (the event's payload text), seeds (content, and
# retrieval also seeds from the events nearest the question)
EMBEDDINGS = os.environ.get("EXPERIMENT_EMBEDDINGS", "off")
EMBEDDING_MODES = {
    "off": {},
    "type": {},
    "content": {"CG_EMBEDDING_EVENT_CONTENT": "true"},
    "seeds": {"CG_EMBEDDING_EVENT_CONTENT": "true", "CG_EMBEDDING_EVENT_VECTOR_SEEDS": "true"},
}
ENRICHMENT_WORKERS = int(os.environ.get("EXPERIMENT_ENRICHMENT_WORKERS", "8"))
ENRICHMENT_HOURS = float(os.environ.get("EXPERIMENT_ENRICHMENT_HOURS", "8"))

MODEL_CONFIG = {
    "endpoint": "https://api.openai.com/v1/responses",
    "model": "gpt-6-luna",
    "reasoning": {"effort": "none"},
    "store": False,
    "text": {"format": {"type": "json_object"}},
    "max_output_tokens": 1000,
}
MODEL_DIGEST = hashlib.sha256(json.dumps(MODEL_CONFIG, sort_keys=True).encode()).hexdigest()
EMPTY_ANSWER = '{"nodes":[],"links":[]}'

BACKEND = os.environ.get("EXPERIMENT_BACKEND", "spanner")
STORAGE_PORTS = ("EVENT_LOG", "SUBSCRIPTION", "GRAPH", "KEYWORD_INDEX", "VECTOR_INDEX")
SPANNER_SETTINGS = ("CG_SPANNER_PROJECT", "CG_SPANNER_INSTANCE", "CG_SPANNER_DATABASE")

ENVIRONMENT = {
    "CG_ONTOLOGY_PACK_DIRS": str(PACKS),
    "CG_ONTOLOGY_TRUSTED_SOURCES": TRUSTED_SOURCE,
    # The experiment packs have no recorded evaluation; serve them anyway
    "CG_ONTOLOGY_SERVE_UNEVALUATED": "true",
    "CG_ONTOLOGY_EXTRACTION_MAX_NODES": "10",
    "CG_ONTOLOGY_EXTRACTION_MAX_LINKS": "10",
    "CG_ONTOLOGY_EXTRACTION_MAX_TEXT_CHARS": "4000",
    "CG_ONTOLOGY_EXTRACTION_CONTEXT_EVENTS": "24",
    # Keep a record only when its key is written in the text, and a link only
    # when the event itself names both ends (EXPERIMENT_REQUIRE_STATED=false
    # gives the graph of the earlier runs)
    "CG_ONTOLOGY_EXTRACTION_REQUIRE_STATED": os.environ.get("EXPERIMENT_REQUIRE_STATED", "true"),
    "CG_CONSUMER_BLOCK_TIMEOUT_MS": "20",
    # The stages send every request from one client in a burst
    "CG_RATELIMIT_ENABLED": "false",
}


def configure_environment() -> None:
    if BACKEND not in {"spanner", "memory"}:
        raise RuntimeError("EXPERIMENT_BACKEND is spanner or memory")
    if EMBEDDINGS not in EMBEDDING_MODES:
        raise RuntimeError(f"EXPERIMENT_EMBEDDINGS is one of {sorted(EMBEDDING_MODES)}")
    os.environ.update(ENVIRONMENT)
    os.environ.update(EMBEDDING_MODES[EMBEDDINGS])
    if EMBEDDINGS != "off":
        # Type and content embeddings are separate passes over the same events
        os.environ["CG_CONSUMER_GROUP_ENRICHMENT"] = (
            f"enrichment-{EMBEDDINGS.replace('seeds', 'content')}"
        )
    os.environ.update({f"CG_STORAGE_{port}": BACKEND for port in STORAGE_PORTS})
    os.environ["CG_ONTOLOGY_PACKS"] = ",".join(pack_names())
    os.environ.pop("CG_AUTH_API_KEY", None)
    if BACKEND != "spanner":
        return
    missing = [name for name in SPANNER_SETTINGS if not os.environ.get(name)]
    if missing:
        raise RuntimeError(f"set {', '.join(missing)} (or EXPERIMENT_BACKEND=memory)")
    os.environ.update(
        {
            "CG_SPANNER_CREATE_IF_MISSING": "true",
            "CG_SPANNER_ALLOW_CREATE_ON_INSTANCE": "true",
            "CG_SPANNER_NODE_SEARCH_INDEX": "true",
            "SPANNER_DISABLE_BUILTIN_METRICS": "true",
        }
    )
    gcloud = os.environ.get("EXPERIMENT_GCLOUD_BIN")
    if gcloud:
        _use_gcloud_login(gcloud)


def _use_gcloud_login(binary: str) -> None:
    """Spanner clients authenticate with the local gcloud login (never printed or stored)."""
    from google.cloud import spanner
    from google.oauth2.credentials import Credentials

    if getattr(spanner.Client, "_experiment_login", False):
        return

    def refresh(request: object, scopes: object) -> tuple[str, datetime]:  # noqa: ARG001
        result = subprocess.run(  # noqa: S603 - the operator names the binary
            [binary, "auth", "print-access-token"], check=True, capture_output=True, text=True
        )
        return result.stdout.strip(), datetime.now(UTC).replace(tzinfo=None) + timedelta(minutes=5)

    original = spanner.Client

    def client(*args: Any, **kwargs: Any) -> Any:
        token, expiry = refresh(None, None)
        kwargs["credentials"] = Credentials(token, expiry=expiry, refresh_handler=refresh)
        return original(*args, **kwargs)

    client._experiment_login = True  # type: ignore[attr-defined]
    spanner.Client = client  # type: ignore[misc,assignment]


def pack_names() -> list[str]:
    return sorted(path.name.split(".")[0] for path in PACKS.glob("*.pack.yaml"))


def _sorted_keys(value: Any) -> Any:
    if isinstance(value, dict):
        return {key: _sorted_keys(value[key]) for key in sorted(value)}
    if isinstance(value, list):
        return [_sorted_keys(item) for item in value]
    return value


def load_events() -> list[dict[str, Any]]:
    """The events, each payload with its fields in sorted order.

    Spanner returns a stored JSON object with its fields sorted, and the
    extraction prompt lists payload fields in stored order. Submitting sorted
    payloads gives every backend the same prompt, so one cache serves all.
    """
    events = [json.loads(line) for line in EVENTS.read_text().splitlines() if line.strip()]
    for event in events:
        event["payload"] = _sorted_keys(event.get("payload"))
    return events


def prompt_key(prompt: str) -> str:
    return hashlib.sha256(prompt.encode()).hexdigest()


class ExtractionCache:
    """Model answers by prompt hash, one JSON object per line, sorted for stable diffs."""

    def __init__(self, path: Path = CACHE) -> None:
        self.path = path
        self.answers: dict[str, str] = {}
        if path.exists():
            for line in path.read_text().splitlines():
                row = json.loads(line)
                if row["model_digest"] == MODEL_DIGEST:
                    self.answers[row["prompt_sha256"]] = row["answer"]

    def save(self) -> None:
        self.path.parent.mkdir(exist_ok=True)
        rows = [
            json.dumps(
                {"model_digest": MODEL_DIGEST, "prompt_sha256": key, "answer": answer},
                ensure_ascii=False,
                sort_keys=True,
            )
            for key, answer in sorted(self.answers.items())
        ]
        self.path.write_text("\n".join(rows) + "\n")


class CachedModel:
    """Answers from the cache; a prompt that is not cached is an error."""

    def __init__(self, cache: ExtractionCache) -> None:
        self._cache = cache
        self.hits = 0

    async def generate_text(self, prompt: str) -> str | None:
        answer = self._cache.answers.get(prompt_key(prompt))
        if answer is None:
            raise RuntimeError(
                "extraction answer not cached; run fill_extraction_cache.py with OPENAI_API_KEY"
            )
        self.hits += 1
        return answer


class PromptCollector:
    """Records every prompt the worker would send and answers with nothing found."""

    def __init__(self) -> None:
        self.prompts: dict[str, str] = {}

    async def generate_text(self, prompt: str) -> str | None:
        self.prompts[prompt_key(prompt)] = prompt
        return EMPTY_ANSWER


def session_pack_selector() -> Any:
    """Which packs to extract for an event, from the session's ontology labels.

    ``EXPERIMENT_PACK_SELECTION`` is ``top<N>`` (the N highest-scored packs of
    the session) or ``min<score>`` (every pack scored at least that, e.g.
    ``min0.3``); unset means every pack. Labels are
    ``out/session-labels-jev.json`` (label_sessions.py), from the session with
    tool names hidden. A session without a label gets every pack.
    """
    rule = os.environ.get("EXPERIMENT_PACK_SELECTION")
    if not rule:
        return None
    labels = json.loads((HERE / "out" / "session-labels-jev.json").read_text())
    chosen: dict[str, frozenset[str]] = {}
    for label in labels:
        scores = label["scores"].get("tools_hidden") or {}
        if not scores:
            continue
        ranked = sorted(scores, key=lambda pack: -scores[pack])
        if rule.startswith("top"):
            chosen[label["session"]] = frozenset(ranked[: int(rule[3:])])
        elif rule.startswith("min"):
            chosen[label["session"]] = frozenset(p for p in ranked if scores[p] >= float(rule[3:]))
        else:
            raise RuntimeError("EXPERIMENT_PACK_SELECTION is top<N> or min<score>")
    return lambda event: chosen.get(event.session_id)


STABLE_POLLS = 20
POLL_SECONDS = 0.25
QUIET_SECONDS = STABLE_POLLS * POLL_SECONDS


async def _drain(consumer: Any, probe: Any, seconds: float) -> None:
    """Run a worker until its group has nothing left, steadily, for five seconds."""
    await _drain_all([consumer], probe, seconds)


async def _drain_all(consumers: list[Any], probe: Any, seconds: float) -> None:
    """Run workers of one group side by side until the group has nothing left."""
    await probe.ensure_group()
    consumer = consumers[0]
    tasks = [asyncio.create_task(each.run()) for each in consumers]
    deadline = asyncio.get_running_loop().time() + seconds
    quiet = 0
    try:
        while quiet < STABLE_POLLS:
            if asyncio.get_running_loop().time() > deadline:
                raise RuntimeError("workers did not finish in time")
            await asyncio.sleep(POLL_SECONDS)
            for task in tasks:
                if task.done():
                    task.result()
                    raise RuntimeError("worker stopped before its group was empty")
            idle = await probe.lag() == 0 and not await consumer._subscription.delivery_counts(100)
            quiet = quiet + 1 if idle else 0
    finally:
        for each in consumers:
            each.stop()
        await asyncio.wait_for(asyncio.gather(*tasks, return_exceptions=True), timeout=60)


@contextlib.asynccontextmanager
async def experiment(model: Any | None = None, *, ingest: bool | None = None) -> AsyncIterator[Any]:
    """Engram's API over the experiment graph: yields ``(client, stores, registry, report)``.

    ``ingest`` submits the events and runs the workers first. It defaults to
    true on the memory backend (which starts empty every time) and false on
    Spanner, where ``ingest.py`` fills the database once.
    """
    configure_environment()
    if ingest is None:
        ingest = BACKEND == "memory"

    import context_graph.api.app as api_app
    from context_graph.adapters.registry import open_stores
    from context_graph.domain.pack_extraction import extraction_profiles
    from context_graph.ontology.runtime import configured_projector
    from context_graph.ontology.versioning import reconcile
    from context_graph.settings import Settings
    from context_graph.worker.pack_extraction import PackExtractionConsumer
    from context_graph.worker.projection import ProjectionConsumer

    settings = Settings()
    ontology = settings.ontology
    stores = await open_stores(settings, prepare_ingest=True)
    close_stores = stores.close

    async def shared_stores(*_args: object, **_kwargs: object) -> Any:
        return stores

    async def keep_open() -> None:
        """The API's shutdown must not close the stores the workers use."""

    original_open = api_app.open_stores
    api_app.open_stores = shared_stores  # type: ignore[assignment]
    stores.close = keep_open  # type: ignore[method-assign]
    model = model or CachedModel(ExtractionCache())
    try:
        projector = configured_projector(ontology)
        registry = projector.registry
        profiles = extraction_profiles(
            registry,
            max_nodes=ontology.extraction_max_nodes,
            max_links=ontology.extraction_max_links,
            max_text_chars=ontology.extraction_max_text_chars,
            max_value_chars=ontology.extraction_max_value_chars,
        )
        for profile in profiles:
            searched = {
                target
                for targets in profile.link_targets().values()
                for target in targets
                if target not in profile.nodes
                and registry.node_types[target].key_property == "node_id"
            }
            if searched:
                raise RuntimeError(
                    f"{profile.pack_name}: link ends {sorted(searched)} are looked up in the "
                    "graph, so prompts would depend on ingestion order"
                )
        events = load_events()
        app = api_app.create_app()
        async with api_app.lifespan(app):
            transport = httpx.ASGITransport(app=app)
            async with httpx.AsyncClient(transport=transport, base_url="http://engram") as client:
                report: dict[str, Any] = {
                    "backend": BACKEND,
                    "packs": [[pack.name, pack.version] for pack in registry.packs],
                    "ontology_version": registry.version,
                    "extraction_profiles": {
                        profile.pack_name: sorted([*profile.nodes, *profile.edges])
                        for profile in profiles
                    },
                    "model_digest": MODEL_DIGEST,
                }
                if not ingest:
                    yield client, stores, registry, report
                    return
                held = await asyncio.to_thread(_ledger_rows, stores) if BACKEND == "spanner" else 0
                if held not in (0, len(events)):
                    raise RuntimeError(
                        f"the database holds {held} events, not this experiment's {len(events)}; "
                        "ingest into a new CG_SPANNER_DATABASE"
                    )
                # A database that already holds the events resumes with the workers
                accepted = held
                started = time.monotonic()
                for start in range(0, 0 if held else len(events), INGEST_BATCH):
                    response = await client.post(
                        "/v1/events/batch", json={"events": events[start : start + INGEST_BATCH]}
                    )
                    response.raise_for_status()
                    body = response.json()
                    if body.get("rejected"):
                        raise RuntimeError(f"events rejected: {json.dumps(body)[:600]}")
                    accepted += body["accepted"]
                submitted = time.monotonic()
                await reconcile(
                    stores.graph,
                    stores.event_log,
                    projector,
                    allow_breaking=False,
                    batch_size=100,
                    lookup_limit=ontology.lookup_limit,
                )
                consumer = settings.consumer
                projection = ProjectionConsumer(
                    subscription=stores.subscription(consumer.group_projection, "projection-1"),
                    event_log=stores.event_log,
                    graph_store=stores.graph,
                    settings=settings,
                    pack_projector=projector,
                    pack_lookup_limit=ontology.lookup_limit,
                )
                await _drain(
                    projection, stores.subscription(consumer.group_projection, "probe"), 3600
                )
                projected = time.monotonic()
                extraction = PackExtractionConsumer(
                    subscription=stores.subscription(consumer.group_pack_extraction, "extract-1"),
                    event_log=stores.event_log,
                    graph=stores.graph,
                    profiles=profiles,
                    projector=projector,
                    model=model,
                    settings=settings,
                    pack_selector=session_pack_selector(),
                )
                await _drain(
                    extraction,
                    stores.subscription(consumer.group_pack_extraction, "probe"),
                    EXTRACTION_HOURS * 3600,
                )
                extracted = time.monotonic()
                if EMBEDDINGS != "off":
                    from context_graph.adapters.embedding.service import (
                        SentenceTransformerEmbedder,
                    )
                    from context_graph.worker.enrichment import EnrichmentConsumer

                    embedder = SentenceTransformerEmbedder(
                        settings.embedding.model_name, settings.embedding.device
                    )
                    await _drain_all(
                        [
                            EnrichmentConsumer(
                                subscription=stores.subscription(
                                    consumer.group_enrichment, f"enrich-{number}"
                                ),
                                event_log=stores.event_log,
                                graph_store=stores.graph,
                                settings=settings,
                                embedding_service=embedder,
                            )
                            for number in range(ENRICHMENT_WORKERS)
                        ],
                        stores.subscription(consumer.group_enrichment, "probe"),
                        ENRICHMENT_HOURS * 3600,
                    )
                    embedded = await _events_embedded(stores)
                    if embedded != len(events):
                        raise RuntimeError(f"{embedded} of {len(events)} events have an embedding")
                    report["embeddings"] = {
                        "mode": EMBEDDINGS,
                        "model": settings.embedding.model_name,
                        "events_embedded": embedded,
                        "seconds": round(time.monotonic() - extracted - QUIET_SECONDS, 1),
                    }
                report.update(
                    {
                        "events_accepted": accepted,
                        "extraction_answers_used": getattr(model, "hits", None),
                        # Worker times leave out the quiet period that confirms the end
                        "seconds": {
                            "submit_events": round(submitted - started, 1),
                            "projection": round(projected - submitted - QUIET_SECONDS, 1),
                            "extraction": round(extracted - projected - QUIET_SECONDS, 1),
                        },
                        "resumed": bool(held),
                    }
                )
                yield client, stores, registry, report
    finally:
        api_app.open_stores = original_open
        await close_stores()


VOLATILE = {"global_position", "updated_at", "created_at", "projected_at", "recorded_at"}


async def _events_embedded(stores: Any) -> int:
    """How many Event records carry an embedding."""
    if BACKEND == "spanner":

        def count() -> int:
            with stores.graph._database.snapshot() as snapshot:
                sql = (
                    "SELECT COUNT(*) FROM GraphNodes "
                    "WHERE label = 'Event' AND embedding IS NOT NULL"
                )
                return int(next(iter(snapshot.execute_sql(sql)))[0])

        return await asyncio.to_thread(count)
    return sum(1 for props in await stores.graph._find_nodes("Event") if props.get("embedding"))


def _ledger_rows(stores: Any) -> int:
    with stores.event_log.database.snapshot() as snapshot:
        return int(next(iter(snapshot.execute_sql("SELECT COUNT(*) FROM Events")))[0])


def _spanner_rows(stores: Any) -> tuple[list[Any], list[Any]]:
    with stores.event_log.database.snapshot(multi_use=True) as snapshot:
        nodes = [
            (row[0], row[1], json.loads(row[2]) if isinstance(row[2], str) else dict(row[2]))
            for row in snapshot.execute_sql(
                "SELECT label, node_id, TO_JSON_STRING(props) FROM GraphNodes"
            )
        ]
        edges = [
            list(row)
            for row in snapshot.execute_sql(
                "SELECT src_label, src_id, edge_type, dst_label, dst_id FROM GraphEdges"
            )
        ]
    return nodes, edges


def _plain(value: Any) -> Any:
    """A stored value without Spanner's float cell encoding ({"$float": "0.75"})."""
    if isinstance(value, dict):
        if set(value) == {"$float"}:
            return float(value["$float"])
        return {key: _plain(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_plain(item) for item in value]
    return value


async def graph_snapshot(stores: Any) -> dict[str, Any]:
    """Every node and edge of the graph, without run-time positions, sorted."""
    if BACKEND == "spanner":
        rows, edges = await asyncio.to_thread(_spanner_rows, stores)
    else:
        rows = [(key[0], key[1], props) for key, props in stores.graph.nodes.items()]
        edges = [[k[0][0], k[0][1], k[1], k[2][0], k[2][1]] for k in stores.graph.edges]
    nodes = [
        [label, node_id, {k: _plain(v) for k, v in sorted(props.items()) if k not in VOLATILE}]
        for label, node_id, props in rows
    ]
    return {"nodes": sorted(nodes, key=lambda n: n[:2]), "edges": sorted(edges)}


def snapshot_digest(snapshot: dict[str, Any]) -> str:
    return hashlib.sha256(
        json.dumps(snapshot, sort_keys=True, ensure_ascii=False, default=str).encode()
    ).hexdigest()
