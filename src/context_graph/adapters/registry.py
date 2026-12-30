"""Storage backend registry (ADR-0019).

Composition roots (``api/app.py``, ``worker/__main__.py``) open stores
here and never import an adapter by name. Backends are chosen by
``StorageSettings`` (``CG_STORAGE_*``); each port maps backend names to an
opener. Unknown names fail at start-up with the supported list.

Registered backends:

- ``redis``: event log, subscriptions and keyword index (RediSearch);
- ``neo4j``: graph and vector index;
- ``memory``: every port, in process (reference backend, ADR-0019 §6),
  not durable and not shared between processes;
- ``spanner``: every port, in one Cloud Spanner database (``CG_SPANNER_*``;
  the emulator via ``CG_SPANNER_EMULATOR_HOST``); needs ``.[spanner]``;
- ``fs`` / ``gcs``: archive.

The keyword index is served by the event log backend and the vector
index by the graph backend, so each must name the same backend.

Source: ADR-0019
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Literal

import structlog

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable

    from context_graph.adapters.spanner.tenant_control import TenantFence
    from context_graph.domain.pack_bundle import ActiveBundle
    from context_graph.ports.archive import ArchiveStore
    from context_graph.ports.event_log import EventLog
    from context_graph.ports.graph_backend import GraphBackend
    from context_graph.ports.graph_reads import GraphReads
    from context_graph.ports.pack_graph import PackGraph
    from context_graph.ports.search import EventVectorIndex, KeywordIndex, VectorIndex
    from context_graph.ports.subscription import Subscription
    from context_graph.settings import Settings
    from context_graph.tenancy import TenantBinding

log = structlog.get_logger(__name__)

EVENT_LOG_BACKENDS = ("redis", "memory", "spanner")
SUBSCRIPTION_BACKENDS = ("redis", "memory", "spanner")
GRAPH_BACKENDS = ("neo4j", "memory", "spanner")
KEYWORD_INDEX_BACKENDS = ("redis", "memory", "spanner")
VECTOR_INDEX_BACKENDS = ("neo4j", "memory", "spanner")
ARCHIVE_BACKENDS = ("fs", "gcs")


class UnknownBackendError(ValueError):
    """A ``CG_STORAGE_*`` value names a backend that is not registered."""


def _require_same(port: str, backend: str, served_by: str, serving_backend: str) -> None:
    if backend != serving_backend:
        msg = (
            f"{port} backend {backend!r} (CG_STORAGE_{port.upper()}) must match the "
            f"{served_by} backend {serving_backend!r} that serves it"
        )
        raise UnknownBackendError(msg)


def _require(port: str, backend: str, supported: tuple[str, ...]) -> None:
    if backend not in supported:
        msg = (
            f"Unknown {port} backend {backend!r} (CG_STORAGE_{port.upper()}); "
            f"supported: {', '.join(supported)}"
        )
        raise UnknownBackendError(msg)


@dataclass
class Stores:
    """The opened stores, one attribute per port."""

    event_log: EventLog
    graph: GraphBackend
    graph_reads: GraphReads
    keyword_index: KeywordIndex
    vector_index: VectorIndex
    archive: ArchiveStore | None
    backends: dict[str, str]
    _subscription_opener: Callable[[str, str], Subscription]
    _closers: list[Callable[[], Awaitable[None]]] = field(default_factory=list)
    pack_reads: PackGraph | None = None
    tenant_read_check: Callable[[], Awaitable[None]] | None = None
    tenant_processing_check: Callable[[], Awaitable[None]] | None = None
    # Nearest events by embedding; None when the graph backend has no such search
    event_vector_index: EventVectorIndex | None = None

    def subscription(self, group_name: str, consumer_name: str) -> Subscription:
        """Open a subscription for one consumer of a group."""
        return self._subscription_opener(group_name, consumer_name)

    async def close(self) -> None:
        """Release every connection the stores hold, in the order opened."""
        errors: list[Exception] = []
        for closer in self._closers:
            try:
                await closer()
            except Exception as exc:
                errors.append(exc)
        if errors:
            raise ExceptionGroup("Store cleanup failed", errors)


async def open_stores(
    settings: Settings,
    *,
    prepare_ingest: bool = False,
    with_archive: bool = False,
    bundle: ActiveBundle | None = None,
    tenant_binding: TenantBinding | None = None,
    tenant_read_operation: Literal["read", "processing"] = "read",
) -> Stores:
    """Open the configured stores.

    Args:
        settings: Root settings; ``settings.storage`` selects backends.
        prepare_ingest: Load ingest scripts and search indexes on the event
            log (the API does; workers only read).
        with_archive: Open the archive store (only consolidation archives).

    Stores take only their own settings; retrieval dependencies (embedding,
    intent, LLM) belong to ``context_graph.retrieval.RetrievalEngine``.
    """
    from context_graph.ontology.runtime import configured_bundle

    if tenant_read_operation not in ("read", "processing"):
        raise ValueError("Unknown tenant read operation")
    tenant_fence = None
    if tenant_binding is not None:
        from context_graph.adapters.spanner.tenant_control import TenantFence

        settings, bundle = tenant_binding.runtime_configuration(settings, bundle)
        tenant_fence = TenantFence.from_binding(tenant_binding)
    if bundle is None:
        bundle = configured_bundle(settings.ontology)
    storage = settings.storage
    _require("event_log", storage.event_log, EVENT_LOG_BACKENDS)
    _require("subscription", storage.subscription, SUBSCRIPTION_BACKENDS)
    _require("graph", storage.graph, GRAPH_BACKENDS)
    _require("keyword_index", storage.keyword_index, KEYWORD_INDEX_BACKENDS)
    _require("vector_index", storage.vector_index, VECTOR_INDEX_BACKENDS)
    if storage.subscription != storage.event_log:
        msg = (
            f"Subscription backend {storage.subscription!r} cannot read event log "
            f"backend {storage.event_log!r}"
        )
        raise UnknownBackendError(msg)
    _require_same("keyword_index", storage.keyword_index, "event_log", storage.event_log)
    _require_same("vector_index", storage.vector_index, "graph", storage.graph)

    closers: list[Callable[[], Awaitable[None]]] = []

    spanner_database: Any = None
    if "spanner" in (storage.event_log, storage.graph):
        import asyncio

        from context_graph.adapters.spanner.lifecycle import close_database
        from context_graph.adapters.spanner.schema import open_database

        spanner_database = await asyncio.to_thread(open_database, settings.spanner)

        async def close_spanner() -> None:
            await asyncio.to_thread(close_database, spanner_database)

        closers.append(close_spanner)

    try:
        if tenant_fence is not None:
            from context_graph.adapters.spanner.tenant_control import verify_control_schema

            def verify_tenant() -> None:
                tenant_fence.check_database(spanner_database)
                verify_control_schema(spanner_database)
                with spanner_database.snapshot() as snapshot:
                    tenant_fence.check(snapshot, operation=tenant_read_operation)

            await asyncio.to_thread(verify_tenant)

        if storage.event_log == "memory":
            event_log, open_subscription = _open_memory_log(settings)
        elif storage.event_log == "spanner":
            event_log, open_subscription = _open_spanner_log(
                settings,
                spanner_database,
                tenant_fence=tenant_fence,
                tenant_read_operation=tenant_read_operation,
                tenant_engine_revision=tenant_binding.engine_revision if tenant_binding else None,
                tenant_binding=tenant_binding,
            )
        else:
            event_log, open_subscription = await _open_redis_log(settings, prepare_ingest, closers)

        if storage.graph == "spanner":
            from context_graph.adapters.spanner.graph import SpannerGraphStore

            graph: GraphBackend = SpannerGraphStore(
                spanner_database,
                embedding_dimensions=settings.spanner.embedding_dimensions,
                decay_settings=settings.decay,
                ppr_settings=settings.ppr,
                commit_budget=_spanner_budget(settings),
                tenant_fence=tenant_fence,
                tenant_read_operation=tenant_read_operation,
                node_search_index=settings.spanner.node_search_index,
                node_key_fields=_spanner_key_fields(bundle)
                if settings.spanner.node_key_index
                else None,
            )
        elif storage.graph == "memory":
            from context_graph.adapters.memory.graph import MemoryGraphStore

            graph = MemoryGraphStore(decay_settings=settings.decay, ppr_settings=settings.ppr)
        else:
            from context_graph.adapters.neo4j.store import Neo4jGraphStore

            neo4j_graph = Neo4jGraphStore(settings.neo4j, query_settings=settings.query)
            await neo4j_graph.ensure_constraints()
            closers.append(neo4j_graph.close)
            graph = neo4j_graph

        # -- Search indexes ----------------------------------------------------
        # Keyword search is served by the event log (RediSearch BM25 or the
        # memory log's term match); vector search by the graph store.
        from context_graph.adapters.search import EventStoreKeywordIndex, GraphVectorIndex

        keyword_index: KeywordIndex
        if storage.keyword_index == "spanner":
            from context_graph.adapters.spanner.log import SpannerEventLog
            from context_graph.adapters.spanner.search import SpannerKeywordIndex

            assert isinstance(event_log, SpannerEventLog)
            keyword_index = SpannerKeywordIndex(event_log)
        else:
            keyword_index = EventStoreKeywordIndex(event_log)
        vector_index = GraphVectorIndex(graph)
        event_vector_index = None
        if hasattr(graph, "search_similar_events"):
            from context_graph.adapters.search import GraphEventVectorIndex

            event_vector_index = GraphEventVectorIndex(graph)

        from context_graph.adapters.composed_reads import (
            ComposedGraphReads,
            ComposedReadView,
            ReadScope,
        )
        from context_graph.adapters.graph_ops import GraphOperations

        # These primitives return complete matching rows: scope them before
        # shared algorithms rank or limit. Neo4j needs its own query predicates.
        read_view = (
            ComposedReadView(graph, ReadScope.from_bundle(bundle))
            if isinstance(graph, GraphOperations)
            else None
        )

        # -- Archive -----------------------------------------------------------
        archive = _open_archive(settings, closers) if with_archive else None

        tenant_processing_check = None
        tenant_read_check = None
        if tenant_fence is not None:

            async def check_authority(operation: Literal["read", "processing"]) -> None:
                def check_active() -> None:
                    tenant_fence.check_database(spanner_database)
                    with spanner_database.snapshot() as snapshot:
                        tenant_fence.check(snapshot, operation=operation)

                await asyncio.to_thread(check_active)

            async def tenant_read_check() -> None:
                await check_authority("read")

            async def tenant_processing_check() -> None:
                await check_authority("processing")

        return Stores(
            event_log=event_log,
            graph=graph,
            graph_reads=ComposedGraphReads(read_view) if read_view is not None else graph.reads,
            pack_reads=read_view,
            keyword_index=keyword_index,
            vector_index=vector_index,
            archive=archive,
            backends={
                "event_log": storage.event_log,
                "subscription": storage.subscription,
                "graph": storage.graph,
                "keyword_index": storage.keyword_index,
                "vector_index": storage.vector_index,
                "archive": storage.archive,
            },
            _subscription_opener=open_subscription,
            _closers=closers,
            tenant_read_check=tenant_read_check,
            tenant_processing_check=tenant_processing_check
            if tenant_read_operation == "processing"
            else None,
            event_vector_index=event_vector_index,
        )
    except BaseException:
        for closer in closers:
            try:
                await closer()
            except Exception:
                log.exception("store_cleanup_after_startup_failure")
        raise


async def _open_redis_log(
    settings: Settings,
    prepare_ingest: bool,
    closers: list[Callable[[], Awaitable[None]]],
) -> tuple[EventLog, Callable[[str, str], Subscription]]:
    """Redis event log plus subscriptions sharing its connection."""
    from redis.asyncio import Redis

    from context_graph.adapters.redis.store import RedisEventStore
    from context_graph.adapters.redis.subscription import RedisStreamSubscription

    redis_settings = settings.redis
    if prepare_ingest:
        redis_event_log = await RedisEventStore.create(redis_settings, keyword=settings.keyword)
        await redis_event_log.ensure_indexes()
        closers.append(redis_event_log.close)
        redis_client = redis_event_log.client
    else:
        redis_client = Redis(
            host=redis_settings.host,
            port=redis_settings.port,
            db=redis_settings.db,
            password=(
                redis_settings.password.get_secret_value() if redis_settings.password else None
            ),
            decode_responses=False,
        )
        redis_event_log = RedisEventStore(
            client=redis_client, settings=redis_settings, keyword=settings.keyword
        )
        closers.append(redis_client.aclose)

    consumer_settings = settings.consumer

    def open_subscription(group_name: str, consumer_name: str) -> Subscription:
        return RedisStreamSubscription(
            redis_client,
            group_name,
            consumer_name,
            consumer_settings.source,
            claim_idle_ms=consumer_settings.claim_idle_ms,
            claim_batch_size=consumer_settings.claim_batch_size,
            dlq_stream_suffix=consumer_settings.dlq_stream_suffix,
        )

    return redis_event_log, open_subscription


def _open_memory_log(
    settings: Settings,
) -> tuple[EventLog, Callable[[str, str], Subscription]]:
    """In-memory event log plus subscriptions over its stream."""
    from context_graph.adapters.memory.log import MemoryEventLog
    from context_graph.adapters.memory.stream import MemoryStream
    from context_graph.adapters.memory.subscription import MemorySubscription

    consumer_settings = settings.consumer
    memory_log = MemoryEventLog(MemoryStream(consumer_settings.source), keyword=settings.keyword)

    def open_subscription(group_name: str, consumer_name: str) -> Subscription:
        return MemorySubscription(
            memory_log.stream,
            group_name,
            consumer_name,
            claim_idle_ms=consumer_settings.claim_idle_ms,
        )

    return memory_log, open_subscription


def _spanner_key_fields(bundle: ActiveBundle) -> dict[str, str]:
    """Record type -> last key field, where the id's last part is that field's text.

    Left out: types whose id is one property as given (``id_property``), and
    keys that are not strings, whose id text may differ from the stored value.
    """
    return {
        name: node_type.key[-1]
        for name, node_type in bundle.registry.node_types.items()
        if node_type.key
        and not node_type.definition.id_property
        and node_type.properties.get(node_type.key[-1]) == "string"
    }


def _spanner_budget(settings: Settings) -> Any:
    """The Spanner commit budget from ``CG_SPANNER_COMMIT_MAX_*``."""
    from context_graph.adapters.spanner.commits import CommitBudget

    return CommitBudget(
        max_mutations=settings.spanner.commit_max_mutations,
        max_bytes=settings.spanner.commit_max_bytes,
    )


def _open_spanner_log(
    settings: Settings,
    database: Any,
    *,
    tenant_fence: TenantFence | None = None,
    tenant_read_operation: Literal["read", "processing"] = "read",
    tenant_engine_revision: str | None = None,
    tenant_binding: TenantBinding | None = None,
) -> tuple[EventLog, Callable[[str, str], Subscription]]:
    """Spanner event log plus subscriptions over the same database."""
    from context_graph.adapters.spanner.log import SpannerEventLog
    from context_graph.adapters.spanner.subscription import SpannerSubscription

    spanner_settings = settings.spanner
    consumer_settings = settings.consumer
    spanner_log = SpannerEventLog(
        database,
        shards=spanner_settings.shards,
        keyword=settings.keyword,
        commit_budget=_spanner_budget(settings),
        retention_batch_rows=spanner_settings.retention_batch_rows,
        tenant_fence=tenant_fence,
        tenant_read_operation=tenant_read_operation,
        tenant_engine_revision=tenant_engine_revision,
        tenant_binding=tenant_binding,
    )

    def open_subscription(group_name: str, consumer_name: str) -> Subscription:
        return SpannerSubscription(
            database,
            group_name,
            consumer_name,
            shards=spanner_settings.shards,
            claim_idle_ms=consumer_settings.claim_idle_ms,
            poll_interval_ms=spanner_settings.poll_interval_ms,
            tenant_fence=tenant_fence,
            tenant_read_operation=tenant_read_operation,
            tenant_engine_revision=tenant_engine_revision,
        )

    return spanner_log, open_subscription


def _open_archive(
    settings: Settings,
    closers: list[Callable[[], Awaitable[None]]],
) -> ArchiveStore | None:
    """Open the archive store (ADR-0014), or None when disabled or unavailable."""
    archive_settings = settings.archive
    if not archive_settings.enabled:
        return None

    backend = settings.storage.archive or archive_settings.backend
    _require("archive", backend, ARCHIVE_BACKENDS)

    if backend == "gcs" and archive_settings.gcs_bucket:
        try:
            from context_graph.adapters.gcs.archive import GCSArchiveStore

            gcs_store = GCSArchiveStore(
                bucket_name=archive_settings.gcs_bucket,
                prefix=archive_settings.gcs_prefix,
                endpoint=archive_settings.gcs_endpoint,
            )
        except ImportError:
            log.warning(
                "gcs_archive_unavailable",
                hint="Install google-cloud-storage: pip install context-graph[gcs]",
            )
            return None
        closers.append(gcs_store.close)
        log.info(
            "archive_store_initialized",
            backend="gcs",
            bucket=archive_settings.gcs_bucket,
            endpoint=archive_settings.gcs_endpoint or "production",
        )
        return gcs_store

    from pathlib import Path

    from context_graph.adapters.fs.archive import FilesystemArchiveStore

    fs_store = FilesystemArchiveStore(base_path=Path(archive_settings.fs_base_path))
    log.info("archive_store_initialized", backend="fs", path=archive_settings.fs_base_path)
    return fs_store
