"""Spanner graph backend (ADR-0019 step 4, design brief D4).

The projection lives in schemaless ``GraphNodes`` / ``GraphEdges`` tables
(JSON properties, dynamic labels) with a ``CREATE PROPERTY GRAPH`` over
them, so a new ontology pack needs no DDL. Every ``GraphBackend`` method
comes from ``adapters.graph_ops.GraphOperations``; this module supplies
its storage primitives as key-range reads, index reads and mutations, and
two native fast paths:

- entity similarity uses the cosine vector index
  (``APPROX_COSINE_DISTANCE``), scored ``1 - distance / 2`` = Neo4j's
  ``(1 + cosine) / 2``;
- lineage uses a Spanner Graph GQL ``TRAIL`` quantified path, the
  equivalent of Neo4j's ``-[:CAUSED_BY*1..10]->`` with edge uniqueness.

Writes that read-modify-write (MERGE then SET) run in read-write
transactions sized by a ``CommitBudget`` (``adapters.spanner.commits``):
a primitive call's items are grouped by key, the groups are packed into
commit-sized runs, and a run whose rows turn out larger than estimated
(existing properties are only known inside the transaction) is split in
two and retried. One key's items always share a transaction.

Source: ADR-0009, ADR-0018, ADR-0019, spanner-design-brief.md D4/G8/G9/G10
"""

from __future__ import annotations

import asyncio
import re
from contextlib import contextmanager
from dataclasses import asdict
from typing import TYPE_CHECKING, Any, Literal

import structlog

from context_graph.adapters.errors import translate_errors
from context_graph.adapters.graph_ops import (
    LINEAGE_MAX_HOPS,
    EdgeKey,
    EdgeRow,
    GraphChange,
    GraphOperationReads,
    GraphOperations,
    NeighborRange,
    NewestNeighbor,
    NodeKey,
    ReferenceRow,
    apply_set,
    far_end,
    key_property,
    score_node_matches,
    state_change_applies,
)
from context_graph.adapters.spanner.commits import (
    EDGE_DELETE_MUTATIONS,
    NODE_DELETE_MUTATIONS,
    CommitBudget,
    CommitTooLarge,
    edge_row_cost,
    group_by_key,
    node_row_cost,
)
from context_graph.adapters.spanner.entity_index import ENTITY_VECTOR_INDEX
from context_graph.adapters.spanner.errors import translate_spanner_error
from context_graph.adapters.spanner.log import json_param, json_value
from context_graph.adapters.spanner.schema import NODE_KEY_COLUMN, NODE_KEY_INDEX
from context_graph.adapters.spanner.tenant_control import tenant_snapshot
from context_graph.domain.pack_projection import node_id_segment
from context_graph.domain.relationship_recovery import (
    existing_relationship_patch,
    merge_relationship_intent,
)
from context_graph.ports.deadlines import bounded_by_timeout_s, remaining_read_seconds
from context_graph.ports.errors import RuntimeFencedError, StorageTimeoutError
from context_graph.ports.relationship_recovery import RECOVERY_LABEL

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator, Mapping

    from context_graph.adapters.spanner.tenant_control import TenantFence
    from context_graph.ports.pack_graph import EdgeWrite, NodeWrite, StateChange
    from context_graph.settings import DecaySettings, PPRSettings

log = structlog.get_logger(__name__)

NODE_COLUMNS = ["label", "node_id", "props", "embedding"]
EDGE_COLUMNS = ["src_label", "src_id", "edge_type", "dst_label", "dst_id", "props"]

# Read counts saved per transaction, far below the commit limits
ACCESS_EVENTS_PER_COMMIT = 500
ADD_EVENT_READS = """
UPDATE GraphNodes
SET props = JSON_SET(
    props,
    '$.access_count',
    IFNULL(SAFE_CAST(JSON_VALUE(props, '$.access_count') AS INT64), 0) + (
        SELECT read_count FROM UNNEST(@reads) AS read_count WITH OFFSET AS read_at
        JOIN UNNEST(@ids) AS read_id WITH OFFSET AS id_at ON read_at = id_at
        WHERE read_id = node_id
    ),
    '$.last_accessed_at', @accessed_at
)
WHERE label = 'Event' AND node_id IN UNNEST(@ids)
""".strip()

# Nodes per newest-neighbour statement: each may read ``scan_limit`` links on the server
NEWEST_NEIGHBOR_BATCH = 50

# Text search through the node search index: at most this many terms per statement,
# and this many characters across them; larger searches read the labels whole.
# Spanner refuses a search that expands to more than 1,000 index lookups, about one
# per character: on hosted Spanner 1,000 characters in 40 terms ran and 1,280 in 64
# were refused. Half of that is kept as headroom.
SEARCH_TERMS_LIMIT = 64
SEARCH_TERMS_CHARACTERS_LIMIT = 500
# Record types the index leaves out (schema.NODE_SEARCH_STATEMENTS)
SEARCH_UNINDEXED_LABELS = frozenset({"Event"})

# Equality pushed into SQL: plain property names only (the name is written into
# the JSON path), and a bounded number of values per property.
PUSHED_PROPERTY_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
PUSHED_VALUES_LIMIT = 500
PUSHED_SEPARATOR = "\x1f"


def _json_scalar_text(value: Any) -> str | None:
    """The text to compare with JSON_VALUE, or None when the value is not pushed down.

    Only text is pushed. Numbers and true/false stay with the exact filter,
    which treats 1, 1.0 and True as equal; JSON text forms would not.
    """
    return value if isinstance(value, str) else None


# Approximate vector search breadth (Spanner's num_leaves_to_search option)
VECTOR_LEAVES_TO_SEARCH = 10
# Labels whose embedding is also kept in the vector column. Entity rows are in
# the vector index; Event rows are compared exactly (no index holds them).
VECTOR_COLUMN_LABELS = ("Entity", "Event")
VECTOR_SEARCH_OPTIONS = f'{{"num_leaves_to_search": {VECTOR_LEAVES_TO_SEARCH}}}'


def _node_props(props: Any, embedding: Any) -> Any:
    """A node's properties as callers see them: the vector column is its ``embedding``.

    Rows written before the embedding left ``props`` still hold it there and are
    returned as stored.
    """
    values = json_value(props)
    if embedding is not None and isinstance(values, dict) and "embedding" not in values:
        values["embedding"] = list(embedding)
    return values


def _edge_row(row: list[Any]) -> EdgeRow:
    src_label, src_id, edge_type, dst_label, dst_id, props = row
    return ((src_label, src_id), edge_type, (dst_label, dst_id)), json_value(props) or {}


def _sdk_deadline() -> dict[str, float]:
    """The active read budget as the Spanner client's ``timeout`` argument (#32).

    Passed to the client, the deadline ends the read in Spanner; cancelling the
    thread's ``await`` alone leaves it running. Empty when no budget is set, so
    the client keeps its own default.
    """
    remaining = remaining_read_seconds()
    return {} if remaining is None else {"timeout": remaining}


@contextmanager
def _client_deadline_as_timeout() -> Iterator[None]:
    """Raise the neutral timeout error when the client reports its deadline passed.

    ``GraphReads`` operations call the private read helpers directly, below the
    translation applied to public store methods, so the deadline error is
    translated where it is raised and every entry point sees the same one.
    """
    from google.api_core import exceptions as api_errors

    try:
        yield
    except api_errors.DeadlineExceeded as error:
        raise StorageTimeoutError(str(error)) from error


@translate_errors(translate_spanner_error)
class SpannerGraphReads(GraphOperationReads):
    """``GraphReads`` with a Spanner Graph (GQL) fast path for lineage."""

    def __init__(self, store: SpannerGraphStore) -> None:
        super().__init__(store)
        self._store = store

    @bounded_by_timeout_s
    async def lineage_chains(
        self,
        node_id: str,
        max_depth: int,
        max_nodes: int,
        *,
        timeout_s: float | None = None,
    ) -> list[dict[str, Any]]:
        from google.cloud.spanner_v1 import param_types

        hop_limit = min(max_depth, LINEAGE_MAX_HOPS)
        if hop_limit < 1:
            return []
        # One row per path: the node ids along it, start to ancestor.
        # Labels are matched on the key columns, not as `:Event` / `:CAUSED_BY`:
        # on a real instance a dynamic-label filter matched nothing while
        # LABELS() listed the label (trial of 2026-10-05); the emulator
        # matched both ways.
        rows = await self._store._query(
            "GRAPH EngramGraph "
            # The bound is an int we computed, so inlining it is safe.
            "MATCH p = TRAIL (start)-[e WHERE e.edge_type = 'CAUSED_BY']->"
            f"{{1,{int(hop_limit)}}}(ancestor) "
            "WHERE start.label = 'Event' AND start.node_id = @node_id "
            "RETURN ARRAY(SELECT n.node_id FROM UNNEST(NODES(p)) AS n WITH OFFSET o "
            "ORDER BY o) AS ids "
            "LIMIT @limit",
            {"node_id": node_id, "limit": max_nodes},
            {"node_id": param_types.STRING, "limit": param_types.INT64},
        )
        paths = [list(zip(row[0][:-1], row[0][1:], strict=True)) for row in rows]
        edge_keys: list[EdgeKey] = sorted(
            {(("Event", src), "CAUSED_BY", ("Event", dst)) for path in paths for src, dst in path}
        )
        edge_props = {key: props for key, props in await self._store._edge_rows_by_key(edge_keys)}
        node_keys = sorted({("Event", node_id)} | {k[2] for k in edge_keys})
        nodes = await self._store._get_nodes(node_keys)
        chains = []
        for path in paths:
            ids = [node_id] + [dst for _src, dst in path]
            chains.append(
                {
                    "nodes": [dict(nodes.get(("Event", i), {})) for i in ids],
                    "edges": [
                        {
                            "source": src,
                            "target": dst,
                            "properties": dict(
                                edge_props.get((("Event", src), "CAUSED_BY", ("Event", dst)), {})
                            ),
                        }
                        for src, dst in path
                    ],
                }
            )
        return chains


@translate_errors(translate_spanner_error)
class SpannerGraphStore(GraphOperations):
    """``GraphBackend`` over Spanner tables and Spanner Graph."""

    def __init__(
        self,
        database: Any,
        *,
        embedding_dimensions: int = 384,
        decay_settings: DecaySettings | None = None,
        ppr_settings: PPRSettings | None = None,
        commit_budget: CommitBudget | None = None,
        tenant_fence: TenantFence | None = None,
        tenant_read_operation: Literal["read", "processing"] = "read",
        node_search_index: bool = False,
        node_key_fields: Mapping[str, str] | None = None,
    ) -> None:
        super().__init__(
            decay_settings=decay_settings,
            ppr_settings=ppr_settings,
            provenance_source="spanner",
        )
        self._database = database
        self._tenant_fence = tenant_fence
        if tenant_read_operation not in ("read", "processing"):
            raise ValueError("Unknown tenant read operation")
        self._tenant_read_operation = tenant_read_operation
        if tenant_fence is not None:
            tenant_fence.check_database(database)
        self._dimensions = embedding_dimensions
        # True only where the database has the node search index (see schema)
        self._node_search_index = node_search_index
        # Record type -> its last key field, only where the database has the
        # key lookup index and ids of that type are built from the key (see schema)
        self._node_key_fields = dict(node_key_fields or {})
        self._budget = commit_budget or CommitBudget()
        self._reads = SpannerGraphReads(self)

    # ------------------------------------------------------------------
    # Client helpers (the Google client is synchronous: run in threads)
    # ------------------------------------------------------------------

    async def _query(
        self, sql: str, params: dict[str, Any] | None = None, types: dict[str, Any] | None = None
    ) -> list[list[Any]]:
        remaining_read_seconds()  # a spent budget sends nothing

        def query() -> list[list[Any]]:
            # Checked again in the thread: time spent queued must not start
            # the tenant check or the read.
            remaining_read_seconds()
            with (
                _client_deadline_as_timeout(),
                tenant_snapshot(
                    self._database, self._tenant_fence, operation=self._tenant_read_operation
                ) as snapshot,
            ):
                # Worked out here, after the thread started and the snapshot and tenant
                # check are done, so the time those took is not handed to Spanner again.
                deadline = _sdk_deadline()
                return [
                    list(row)
                    for row in snapshot.execute_sql(
                        sql, params=params, param_types=types, **deadline
                    )
                ]

        rows: list[list[Any]] = await asyncio.to_thread(query)
        return rows

    async def _read(
        self, table: str, columns: list[str], keyset: Any, index: str = ""
    ) -> list[list[Any]]:
        remaining_read_seconds()  # a spent budget sends nothing

        def read() -> list[list[Any]]:
            # Checked again in the thread: time spent queued must not start
            # the tenant check or the read.
            remaining_read_seconds()
            with (
                _client_deadline_as_timeout(),
                tenant_snapshot(
                    self._database, self._tenant_fence, operation=self._tenant_read_operation
                ) as snapshot,
            ):
                deadline = _sdk_deadline()
                return [
                    list(row)
                    for row in snapshot.read(table, columns, keyset, index=index, **deadline)
                ]

        rows: list[list[Any]] = await asyncio.to_thread(read)
        return rows

    async def _transact(self, fn: Any) -> Any:
        if self._tenant_fence is not None:
            return await asyncio.to_thread(
                self._tenant_fence.run, self._database, fn, operation="processing"
            )
        return await asyncio.to_thread(self._database.run_in_transaction, fn)

    async def _write_in_commits(
        self,
        groups: list[list[Any]],
        estimate: Callable[[list[Any]], tuple[int, int]],
        write: Callable[[list[Any], bool], Callable[[Any], Any]],
    ) -> list[Any]:
        """Write key groups in commit-sized transactions; each transaction's result.

        ``write(items, enforce)`` returns the transaction body. With
        ``enforce`` it raises ``CommitTooLarge`` once it knows its rows
        exceed the budget, and the run is split in two and retried. A run
        of one group is written whatever its size.
        """
        pending = self._budget.chunks(groups, estimate)
        results = []
        while pending:
            run = pending.pop(0)
            items = [item for group in run for item in group]
            try:
                results.append(await self._transact(write(items, len(run) > 1)))
            except CommitTooLarge:
                middle = len(run) // 2
                pending[:0] = [run[:middle], run[middle:]]
        return results

    def _node_rows(
        self,
        nodes: dict[NodeKey, dict[str, Any]],
        keys: Any,
        enforce: bool,
        previous: dict[NodeKey, dict[str, Any]] | None = None,
        previous_embeddings: dict[NodeKey, list[float] | None] | None = None,
    ) -> list[list[Any]]:
        """GraphNodes rows for ``keys``; with ``enforce``, checked against the budget."""
        rows = []
        costs = []
        for label, node_id in keys:
            props = nodes[(label, node_id)]
            rows.append(self._node_row((label, node_id), props))
            embedding = rows[-1][3]
            mutations, size = node_row_cost((label, node_id), props, embedding)
            if previous and (old := previous.get((label, node_id))) is not None:
                old_embedding = (
                    previous_embeddings.get((label, node_id))
                    if previous_embeddings is not None
                    else old.get("embedding")
                )
                _, old_size = node_row_cost((label, node_id), old, old_embedding)
                size += old_size
            costs.append((mutations, size))
        if enforce:
            self._budget.check(costs)
        return rows

    @staticmethod
    def _node_estimate(group: list[Any]) -> tuple[int, int]:
        """Cost of a node key's writes before its stored properties are read."""
        key = group[0][0]
        return node_row_cost(key, {k: v for item in group for k, v in item[1].items()}, None)

    @staticmethod
    def _prefix_keyset(prefixes: list[list[Any]]) -> Any:
        from google.cloud.spanner_v1 import KeyRange, KeySet

        return KeySet(
            ranges=[KeyRange(start_closed=prefix, end_closed=prefix) for prefix in prefixes]
        )

    def _node_row(self, key: NodeKey, props: dict[str, Any]) -> list[Any]:
        """One GraphNodes row. An embedding the vector column holds is left out of ``props``.

        Kept in both, every read of the properties carried the vector as JSON
        text too (about 13 KB for 384 values), and so did the session index.
        """
        embedding = self._embedding_column(key[0], props)
        stored = props
        if embedding is not None:
            stored = {name: value for name, value in props.items() if name != "embedding"}
        return [key[0], key[1], json_param(stored), embedding]

    def _embedding_column(self, label: str, props: dict[str, Any]) -> list[float] | None:
        embedding = props.get("embedding")
        if label not in VECTOR_COLUMN_LABELS or not embedding or len(embedding) != self._dimensions:
            return None
        return [float(v) for v in embedding]

    # ------------------------------------------------------------------
    # Primitives
    # ------------------------------------------------------------------

    async def _get_nodes(self, keys: list[NodeKey]) -> dict[NodeKey, dict[str, Any]]:
        from google.cloud.spanner_v1 import KeySet

        unique = sorted(set(keys))
        if not unique:
            return {}
        rows = await self._read(
            "GraphNodes",
            NODE_COLUMNS,
            KeySet(keys=[list(key) for key in unique]),
        )
        return {
            (label, node_id): _node_props(props, embedding)
            for label, node_id, props, embedding in rows
        }

    async def search_node_labels(
        self, fields: dict[str, list[str]], terms: list[str], limit: int
    ) -> dict[str, list[tuple[dict[str, Any], int]]]:
        """Read the requested label ranges together in one tenant-fenced snapshot."""
        searched = {label: names for label, names in fields.items() if names}
        if not terms or not searched or limit <= 0:
            return {label: [] for label in fields}
        grouped: dict[str, list[dict[str, Any]]] = {label: [] for label in fields}
        for label, props in await self._search_rows(searched, terms):
            grouped[label].append(props)
        return {
            label: score_node_matches(label, grouped[label], names, terms, limit)
            for label, names in fields.items()
        }

    async def _search_rows(
        self, fields: dict[str, list[str]], terms: list[str]
    ) -> list[tuple[str, dict[str, Any]]]:
        """(label, properties) of nodes that may hold a term; callers match exactly.

        With the node search index, Spanner looks the terms up and returns
        only candidate rows, so the work follows the matches. The index
        covers every property and splits text at punctuation, so it finds
        every row the exact match would accept and some it would not; that
        holds for printable ASCII terms with a letter or digit, which is when
        it is used. Rows whose text goes beyond ASCII come back for every search
        (``search_always``). Without the index, or for other terms, the
        labels are read whole.
        """
        from google.cloud.spanner_v1 import param_types

        labels = sorted(label for label, names in fields.items() if names)
        if not labels or not terms:
            return []
        wanted = list(dict.fromkeys(term.lower() for term in terms))
        indexed = (
            self._node_search_index
            and len(wanted) <= SEARCH_TERMS_LIMIT
            and sum(len(term) for term in wanted) <= SEARCH_TERMS_CHARACTERS_LIMIT
            and not SEARCH_UNINDEXED_LABELS.intersection(labels)
            # Printable: a control character is written as an escape in the indexed text
            and all(
                term.isascii() and term.isprintable() and any(c.isalnum() for c in term)
                for term in wanted
            )
        )
        if not indexed:
            rows = await self._read(
                "GraphNodes",
                ["label", "props", "embedding"],
                self._prefix_keyset([[label] for label in labels]),
            )
            return [(label, _node_props(props, embedding)) for label, props, embedding in rows]
        params: dict[str, Any] = {"labels": labels}
        types: dict[str, Any] = {"labels": param_types.Array(param_types.STRING)}
        for index, term in enumerate(wanted):
            params[f"term{index}"] = term
            types[f"term{index}"] = param_types.STRING
        found = " OR ".join(
            f"SEARCH_SUBSTRING(search_tokens, @term{index})" for index in range(len(wanted))
        )
        rows = await self._query(
            "SELECT label, node_id, props, embedding FROM GraphNodes "
            f"WHERE label IN UNNEST(@labels) AND ({found}) "
            "UNION ALL "
            "SELECT label, node_id, props, embedding "
            "FROM GraphNodes@{FORCE_INDEX=GraphNodesSearchAlways} "
            "WHERE label IN UNNEST(@labels) AND search_always = TRUE",
            params,
            types,
        )
        # A row both parts return is kept once.
        unique = {(label, node_id): (props, embedding) for label, node_id, props, embedding in rows}
        return [
            (label, _node_props(props, embedding))
            for (label, _node_id), (props, embedding) in unique.items()
        ]

    async def _find_nodes(
        self, label: str, where: dict[str, Any] | None = None
    ) -> list[dict[str, Any]]:
        conditions = dict(where or {})
        nodes = await self._label_nodes(label, [conditions])
        return [
            props
            for props in nodes
            if all(props.get(name) == value for name, value in conditions.items())
        ]

    async def _find_nodes_any(
        self, label: str, conditions: list[dict[str, Any]]
    ) -> list[dict[str, Any]]:
        return await self._label_nodes(label, conditions)

    # Maintenance reads (#253, #258). Spanner still scans the label, but it
    # counts and filters there and returns only what the caller uses: an Event's
    # properties can be several kilobytes, and these ran over every Event.

    async def _session_event_counts(self) -> dict[str, int]:
        # The stored session_id column is the text of the property, so the
        # properties are not parsed. A session id that is not text is counted
        # under its text here; events always carry a text session id.
        rows = await self._query(
            "SELECT session_id, COUNT(*) FROM GraphNodes "
            "WHERE label = 'Event' AND session_id IS NOT NULL GROUP BY session_id",
            {},
            {},
        )
        return {str(session_id): int(count) for session_id, count in rows}

    async def _label_and_type_counts(
        self, labels: tuple[str, ...], edge_types: tuple[str, ...]
    ) -> tuple[dict[str, int], dict[str, int]]:
        from google.cloud.spanner_v1 import param_types

        text = param_types.Array(param_types.STRING)
        node_rows = await self._query(
            "SELECT label, COUNT(*) FROM GraphNodes WHERE label IN UNNEST(@labels) GROUP BY label",
            {"labels": list(labels)},
            {"labels": text},
        )
        edge_rows = await self._query(
            "SELECT edge_type, COUNT(*) FROM GraphEdges "
            "WHERE edge_type IN UNNEST(@edge_types) GROUP BY edge_type",
            {"edge_types": list(edge_types)},
            {"edge_types": text},
        )
        node_counts = {label: 0 for label in labels} | {r[0]: int(r[1]) for r in node_rows}
        edge_counts = {name: 0 for name in edge_types} | {r[0]: int(r[1]) for r in edge_rows}
        return node_counts, edge_counts

    async def _events_before(self, cutoff: str) -> list[dict[str, Any]]:
        from google.cloud.spanner_v1 import param_types

        # Spanner drops the events whose occurred_at is text at or after the
        # cutoff; every other event comes back and is decided below exactly as
        # the default decides it.
        rows = await self._query(
            "SELECT JSON_TYPE(props.occurred_at), props.event_id, props.occurred_at, "
            "props.importance_score, props.access_count FROM GraphNodes "
            "WHERE label = 'Event' AND NOT IFNULL(JSON_TYPE(props.occurred_at) = 'string' "
            "AND JSON_VALUE(props, '$.occurred_at') >= @cutoff, FALSE)",
            {"cutoff": cutoff},
            {"cutoff": param_types.STRING},
        )
        events = []
        for occurred_type, event_id, occurred_at, importance_score, access_count in rows:
            event = {
                "importance_score": json_value(importance_score),
                "access_count": json_value(access_count),
            }
            # A property the event does not have stays absent, as in the default
            if event_id is not None:
                event["event_id"] = json_value(event_id)
            if occurred_type is not None:
                event["occurred_at"] = json_value(occurred_at)
            if str(event.get("occurred_at", "")) < cutoff:
                events.append(event)
        return events

    async def _linked_event_scores(self) -> list[tuple[str, int, Any]]:
        # Links are counted in the target index, and one field is read from
        # each Event that has any. An Event's id is its event_id.
        rows = await self._query(
            "SELECT linked.dst_id, linked.degree, node.props.importance_score "
            "FROM (SELECT dst_id, COUNT(*) AS degree "
            "FROM GraphEdges@{FORCE_INDEX=GraphEdgesByTarget} "
            "WHERE dst_label = 'Event' GROUP BY dst_id) AS linked "
            "JOIN GraphNodes AS node ON node.label = 'Event' AND node.node_id = linked.dst_id",
            {},
            {},
        )
        return [
            (event_id, int(degree), json_value(importance_score))
            for event_id, degree, importance_score in rows
        ]

    async def _unlinked_nodes(self, label: str) -> list[NodeKey]:
        from google.cloud.spanner_v1 import param_types

        # A node's id is the value of its key property, which the default reads.
        rows = await self._query(
            "SELECT node.node_id FROM GraphNodes AS node WHERE node.label = @label "
            "AND NOT EXISTS (SELECT 1 FROM GraphEdges AS outgoing "
            "WHERE outgoing.src_label = node.label AND outgoing.src_id = node.node_id) "
            "AND NOT EXISTS (SELECT 1 FROM GraphEdges@{FORCE_INDEX=GraphEdgesByTarget} AS incoming "
            "WHERE incoming.dst_label = node.label AND incoming.dst_id = node.node_id)",
            {"label": label},
            {"label": param_types.STRING},
        )
        return [(label, node_id) for (node_id,) in rows]

    async def _label_nodes(
        self, label: str, conditions: list[dict[str, Any]]
    ) -> list[dict[str, Any]]:
        """Nodes of ``label`` that may match one of ``conditions``; callers filter exactly.

        Equality on text properties is evaluated
        by Spanner, so only candidate rows are returned. Spanner still scans
        the label (or the session index): there is no index on pack properties.
        """
        from google.cloud.spanner_v1 import param_types

        if not conditions:
            return []
        text = param_types.Array(param_types.STRING)
        params: dict[str, Any] = {"label": label}
        types: dict[str, Any] = {"label": param_types.STRING}
        clauses = ["label = @label"]
        hint = ""
        key_field = self._node_key_fields.get(label)
        key_values = [condition.get(key_field) for condition in conditions] if key_field else []
        if (
            key_values
            and all(isinstance(value, str) for value in key_values)
            and len(set(key_values)) <= PUSHED_VALUES_LIMIT
        ):
            # The index holds each record's last key value as its id spells it,
            # so only records with those values are read. The property and
            # session conditions below still apply, and callers filter exactly.
            hint = f"@{{FORCE_INDEX={NODE_KEY_INDEX}}}"
            clauses.append(f"{NODE_KEY_COLUMN} IS NOT NULL")
            clauses.append(f"{NODE_KEY_COLUMN} IN UNNEST(@key_values)")
            params["key_values"] = sorted({node_id_segment(value) for value in key_values})
            types["key_values"] = text
        sessions = {_json_scalar_text(condition.get("session_id")) for condition in conditions}
        if None not in sessions and len(sessions) <= PUSHED_VALUES_LIMIT:
            hint = hint or "@{FORCE_INDEX=GraphNodesBySession}"
            clauses.append("session_id IN UNNEST(@session_ids)")
            params["session_ids"] = sorted(session for session in sessions if session is not None)
            types["session_ids"] = text
        shared = set.intersection(*(set(condition) for condition in conditions))
        pushed = [
            name
            for name in sorted(shared - {"session_id"})
            if PUSHED_PROPERTY_NAME.fullmatch(name)
            and all(isinstance(condition[name], str) for condition in conditions)
        ]
        # One comparison of the joined values, so a batch matches its own
        # combinations and not every pairing of their parts.
        combinations = {
            PUSHED_SEPARATOR.join(condition[name] for name in pushed) for condition in conditions
        }
        if pushed and len(combinations) <= PUSHED_VALUES_LIMIT:
            values = [f"JSON_VALUE(props, '$.{name}')" for name in pushed]
            joined = values[0] if len(values) == 1 else f"CONCAT({', @separator, '.join(values)})"
            clauses.append(f"{joined} IN UNNEST(@wanted)")
            params["wanted"] = sorted(combinations)
            types["wanted"] = text
            if len(values) > 1:
                params["separator"] = PUSHED_SEPARATOR
                types["separator"] = param_types.STRING
        if len(clauses) == 1:
            rows = await self._read(
                "GraphNodes", ["props", "embedding"], self._prefix_keyset([[label]])
            )
        else:
            rows = await self._query(
                f"SELECT props, embedding FROM GraphNodes{hint} WHERE " + " AND ".join(clauses),
                params,
                types,
            )
        return [_node_props(row[0], row[1]) for row in rows]

    async def _upsert_nodes(self, items: list[tuple[NodeKey, dict[str, Any]]]) -> None:
        from google.cloud.spanner_v1 import KeySet

        if not items:
            return

        def write(run: list[tuple[NodeKey, dict[str, Any]]], enforce: bool) -> Any:
            def work(transaction: Any) -> None:
                keys = sorted({key for key, _updates in run})
                stored = list(
                    transaction.read(
                        "GraphNodes",
                        ["label", "node_id", "props", "embedding"],
                        KeySet(keys=[list(key) for key in keys]),
                    )
                )
                current = {
                    (label, node_id): _node_props(props, embedding)
                    for label, node_id, props, embedding in stored
                }
                previous = {key: dict(props) for key, props in current.items()}
                previous_embeddings = {
                    (label, node_id): embedding for label, node_id, _, embedding in stored
                }
                for (label, node_id), updates in run:
                    props = current.setdefault((label, node_id), {key_property(label): node_id})
                    apply_set(props, updates)
                transaction.insert_or_update(
                    "GraphNodes",
                    NODE_COLUMNS,
                    self._node_rows(current, current, enforce, previous, previous_embeddings),
                )

            return work

        await self._write_in_commits(
            group_by_key(items, lambda item: item[0]), self._node_estimate, write
        )

    async def _add_event_reads(self, counts: Mapping[str, int], accessed_at: str) -> None:
        """Add read counts inside Spanner, so events are not fetched and sent back.

        The add happens in the update itself, so concurrent writers lose nothing.
        Spanner still rewrites ``props`` and its copy in the session index.
        """
        from google.cloud.spanner_v1 import param_types

        events = sorted(counts)
        for start in range(0, len(events), ACCESS_EVENTS_PER_COMMIT):
            batch = events[start : start + ACCESS_EVENTS_PER_COMMIT]
            params = {
                "ids": batch,
                "reads": [counts[event_id] for event_id in batch],
                "accessed_at": accessed_at,
            }

            def add(transaction: Any, params: dict[str, Any] = params) -> None:
                transaction.execute_update(
                    ADD_EVENT_READS,
                    params=params,
                    param_types={
                        "ids": param_types.Array(param_types.STRING),
                        "reads": param_types.Array(param_types.INT64),
                        "accessed_at": param_types.STRING,
                    },
                )

            await self._transact(add)

    async def _merge_nodes(
        self, items: list[tuple[NodeKey, dict[str, Any], dict[str, Any]]]
    ) -> None:
        """MERGE with create-only defaults, read and written in one transaction per run."""
        from google.cloud.spanner_v1 import KeySet

        if not items:
            return

        def write(run: list[tuple[NodeKey, dict[str, Any], dict[str, Any]]], enforce: bool) -> Any:
            def work(transaction: Any) -> None:
                keys = sorted({key for key, _u, _d in run})
                stored = list(
                    transaction.read(
                        "GraphNodes",
                        ["label", "node_id", "props", "embedding"],
                        KeySet(keys=[list(key) for key in keys]),
                    )
                )
                current = {
                    (label, node_id): _node_props(props, embedding)
                    for label, node_id, props, embedding in stored
                }
                previous = {key: dict(props) for key, props in current.items()}
                previous_embeddings = {
                    (label, node_id): embedding for label, node_id, _, embedding in stored
                }
                for (label, node_id), updates, defaults in run:
                    props = current.get((label, node_id))
                    if props is None:
                        props = current[(label, node_id)] = {
                            key_property(label): node_id,
                            **defaults,
                        }
                    apply_set(props, updates)
                transaction.insert_or_update(
                    "GraphNodes",
                    NODE_COLUMNS,
                    self._node_rows(current, current, enforce, previous, previous_embeddings),
                )

            return work

        await self._write_in_commits(
            group_by_key(items, lambda item: item[0]),
            lambda group: node_row_cost(
                group[0][0], {k: v for _key, u, d in group for k, v in (d | u).items()}, None
            ),
            write,
        )

    async def _apply_state_changes(self, changes: list[StateChange]) -> int:
        """Apply transitions in order; one node's transitions share a transaction."""
        from google.cloud.spanner_v1 import KeySet

        if not changes:
            return 0

        def write(run: list[StateChange], enforce: bool) -> Any:
            def work(transaction: Any) -> int:
                keys = sorted({(c.ref.label, c.ref.key) for c in run})
                stored = list(
                    transaction.read(
                        "GraphNodes",
                        ["label", "node_id", "props", "embedding"],
                        KeySet(keys=[list(key) for key in keys]),
                    )
                )
                current = {
                    (label, node_id): _node_props(props, embedding)
                    for label, node_id, props, embedding in stored
                }
                previous = {key: dict(props) for key, props in current.items()}
                previous_embeddings = {
                    (label, node_id): embedding for label, node_id, _, embedding in stored
                }
                changed: set[NodeKey] = set()
                count = 0
                for change in run:
                    key = (change.ref.label, change.ref.key)
                    props = current.get(key)
                    if not state_change_applies(props, change):
                        continue
                    assert props is not None
                    props["status"] = change.to_state
                    props["status_changed_at"] = change.changed_at
                    changed.add(key)
                    count += 1
                if changed:
                    rows = self._node_rows(
                        current, sorted(changed), enforce, previous, previous_embeddings
                    )
                    transaction.update("GraphNodes", NODE_COLUMNS, rows)
                return count

            return work

        counts = await self._write_in_commits(
            group_by_key(changes, lambda change: (change.ref.label, change.ref.key)),
            lambda group: node_row_cost((group[0].ref.label, group[0].ref.key), {}, None),
            write,
        )
        return sum(counts)

    def _incident_edges_sync(self, transaction: Any, keys: list[NodeKey]) -> list[list[Any]]:
        prefixes = [list(key) for key in keys]
        outgoing = transaction.read("GraphEdges", EDGE_COLUMNS[:5], self._prefix_keyset(prefixes))
        incoming = transaction.read(
            "GraphEdges",
            EDGE_COLUMNS[:5],
            self._prefix_keyset(prefixes),
            index="GraphEdgesByTarget",
        )
        return [list(row) for row in outgoing] + [list(row) for row in incoming]

    async def _delete_nodes(self, keys: list[NodeKey]) -> int:
        """Detach-delete nodes, in commit-sized transactions.

        A run whose incident edges would not fit in one commit deletes those
        edges first, in transactions of their own, and is then retried; the
        nodes and any edges added meanwhile go together.
        """
        from google.cloud.spanner_v1 import KeySet

        unique = sorted(set(keys))
        if not unique:
            return 0
        budget = self._budget.max_mutations
        deleted = 0
        for run in self._budget.chunks(unique, lambda _key: (NODE_DELETE_MUTATIONS, 0)):

            def work(transaction: Any, run: list[NodeKey] = run) -> int | list[list[Any]]:
                existing = [
                    (label, node_id)
                    for label, node_id in transaction.read(
                        "GraphNodes",
                        ["label", "node_id"],
                        KeySet(keys=[list(key) for key in run]),
                    )
                ]
                if not existing:
                    return 0
                edges = self._incident_edges_sync(transaction, existing)
                mutations = len(edges) * EDGE_DELETE_MUTATIONS
                if mutations + len(existing) * NODE_DELETE_MUTATIONS > budget:
                    return edges  # too many to delete with the nodes
                if edges:
                    transaction.delete("GraphEdges", KeySet(keys=edges))
                transaction.delete("GraphNodes", KeySet(keys=[list(key) for key in existing]))
                return len(existing)

            while True:
                outcome = await self._transact(work)
                if isinstance(outcome, int):
                    deleted += outcome
                    break
                await self._delete_edge_rows(outcome)
        return deleted

    async def _delete_edge_rows(self, rows: list[list[Any]]) -> None:
        """Delete GraphEdges rows by primary key, in commit-sized transactions."""
        from google.cloud.spanner_v1 import KeySet

        unique = sorted({tuple(row) for row in rows})
        for run in self._budget.chunks(unique, lambda _row: (EDGE_DELETE_MUTATIONS, 0)):

            def work(transaction: Any, run: list[tuple[Any, ...]] = run) -> None:
                transaction.delete("GraphEdges", KeySet(keys=[list(row) for row in run]))

            await self._transact(work)

    async def _edges(
        self,
        *,
        sources: list[NodeKey] | None = None,
        targets: list[NodeKey] | None = None,
        edge_type: str | None = None,
    ) -> list[EdgeRow]:
        from google.cloud.spanner_v1 import KeySet, param_types

        if (sources is not None and not sources) or (targets is not None and not targets):
            return []
        suffix = [edge_type] if edge_type is not None else []
        if sources is not None:
            rows = await self._read(
                "GraphEdges",
                EDGE_COLUMNS,
                self._prefix_keyset([[*key, *suffix] for key in sorted(set(sources))]),
            )
        elif targets is not None:
            rows = await self._read(
                "GraphEdges",
                EDGE_COLUMNS,
                self._prefix_keyset([[*key, *suffix] for key in sorted(set(targets))]),
                index="GraphEdgesByTarget",
            )
        elif edge_type is not None:
            rows = await self._query(
                "SELECT src_label, src_id, edge_type, dst_label, dst_id, props "
                "FROM GraphEdges@{FORCE_INDEX=GraphEdgesByType} WHERE edge_type = @edge_type",
                {"edge_type": edge_type},
                {"edge_type": param_types.STRING},
            )
        else:
            rows = await self._read("GraphEdges", EDGE_COLUMNS, KeySet(all_=True))
        edges = [_edge_row(row) for row in rows]
        target_set = set(targets) if targets is not None and sources is not None else None
        return [
            (key, props)
            for key, props in edges
            if (target_set is None or key[2] in target_set)
            and (edge_type is None or key[1] == edge_type)
        ]

    async def _newest_references(
        self,
        targets: list[NodeKey],
        limit: int,
        *,
        events_outside_session: str | None = None,
        skip_rejected: bool = False,
    ) -> list[ReferenceRow]:
        """Sorted and cut by Spanner, so only ``limit`` rows are returned (#257).

        Spanner still examines every link into the targets and each link's
        source: links carry no time, so there is no index to stop early on.

        Assumes ``occurred_at`` and ``session_id`` are stored as text, as every
        writer stores them. Another JSON type would sort or compare by its JSON
        text here and by its Python text in the default read.
        """
        from google.cloud.spanner_v1 import param_types

        wanted = sorted(set(targets))
        labels = {label for label, _node_id in wanted}
        if not wanted or limit == 0:
            return []
        if limit < 0 or len(labels) != 1 or len(wanted) > PUSHED_VALUES_LIMIT:
            return await super()._newest_references(
                targets,
                limit,
                events_outside_session=events_outside_session,
                skip_rejected=skip_rejected,
            )
        params: dict[str, Any] = {
            "target_label": labels.pop(),
            "target_ids": [node_id for _label, node_id in wanted],
            "row_limit": limit,
        }
        types: dict[str, Any] = {
            "target_label": param_types.STRING,
            "target_ids": param_types.Array(param_types.STRING),
            "row_limit": param_types.INT64,
        }
        clauses = [
            "link.dst_label = @target_label",
            "link.dst_id IN UNNEST(@target_ids)",
            "link.edge_type = 'REFERENCES'",
        ]
        if skip_rejected:
            clauses.append(
                "IFNULL(JSON_VALUE(link.props, '$.link_status'), 'confirmed') != 'rejected'"
            )
        if events_outside_session is not None:
            clauses.append("link.src_label = 'Event'")
            clauses.append("(source.session_id IS NULL OR source.session_id != @session_id)")
            params["session_id"] = events_outside_session
            types["session_id"] = param_types.STRING
        rows = await self._query(
            "SELECT link.src_label, link.src_id, link.dst_label, link.dst_id, "
            "link.props, source.props, source.embedding "
            "FROM GraphEdges@{FORCE_INDEX=GraphEdgesByTarget} AS link "
            # Look each link's source up by key. Left to choose, Spanner read
            # every Event row of the database to join against.
            "JOIN@{JOIN_METHOD=APPLY_JOIN} GraphNodes AS source "
            "ON source.label = link.src_label AND source.node_id = link.src_id "
            "WHERE " + " AND ".join(clauses) + " "
            "ORDER BY IFNULL(JSON_VALUE(source.props, '$.occurred_at'), '') DESC, "
            "link.dst_id, link.src_label, link.src_id LIMIT @row_limit",
            params,
            types,
        )
        return [
            (
                ((src_label, src_id), "REFERENCES", (dst_label, dst_id)),
                json_value(link_props) or {},
                _node_props(source_props, embedding) or {},
            )
            for src_label, src_id, dst_label, dst_id, link_props, source_props, embedding in rows
        ]

    async def _neighbor_edges(
        self,
        keys: list[NodeKey],
        edge_types: list[str] | None,
        side: Literal["out", "in"],
        limit: int,
    ) -> list[EdgeRow]:
        """The first ``limit`` edges of each (node, requested type), in one query.

        A request that names no edge types reads every edge at the nodes.
        """
        if edge_types is None:
            return await super()._neighbor_edges(keys, edge_types, side, limit)
        ranges: list[NeighborRange] = [
            (key, edge_type, None)
            for key in sorted(set(keys))
            for edge_type in sorted(set(edge_types))
        ]
        pages = await self._neighbor_edge_pages(ranges, side, limit)
        return [row for page in pages for row in page]

    async def _neighbor_edge_pages(
        self, ranges: list[NeighborRange], side: Literal["out", "in"], page: int
    ) -> list[list[EdgeRow]]:
        """One query: per range, a seek to its start and at most ``page`` rows.

        The primary key (source, type, target) and ``GraphEdgesByTarget``
        (target, type, then source) order each range by the other endpoint.
        Each range is two seekable parts: the rest of the ``after`` label,
        then later labels, each cut at ``page``. Spanner scans only rows it returns:
        up to ``page`` for a range read from its start, up to twice that for a
        resumed range that also has later labels.
        """
        from google.cloud.spanner_v1 import param_types

        if not ranges or page <= 0:
            return [[] for _range in ranges]
        here, other, index = (
            ("src", "dst", "_BASE_TABLE") if side == "out" else ("dst", "src", "GraphEdgesByTarget")
        )

        def part(position: str) -> str:
            return (
                "ARRAY(SELECT AS STRUCT g.src_label, g.src_id, g.edge_type, g.dst_label, "
                "g.dst_id, TO_JSON_STRING(g.props) AS props "
                f"FROM GraphEdges@{{FORCE_INDEX={index}}} AS g "
                f"WHERE g.{here}_label = node_label AND g.{here}_id = @node_ids[OFFSET(i)] "
                f"AND g.edge_type = @edge_types[OFFSET(i)] AND {position} "
                f"ORDER BY g.{other}_label, g.{other}_id LIMIT @page)"
            )

        same_label = (
            f"g.{other}_label = @after_labels[OFFSET(i)] AND g.{other}_id > @after_ids[OFFSET(i)]"
        )
        later_labels = f"g.{other}_label > @after_labels[OFFSET(i)]"
        rows = await self._query(
            "SELECT i, e.src_label, e.src_id, e.edge_type, e.dst_label, e.dst_id, e.props "
            "FROM UNNEST(@node_labels) AS node_label WITH OFFSET i, "
            f"UNNEST(ARRAY_CONCAT({part(same_label)}, {part(later_labels)})) AS e",
            {
                "node_labels": [node[0] for node, _edge_type, _after in ranges],
                "node_ids": [node[1] for node, _edge_type, _after in ranges],
                "edge_types": [edge_type for _node, edge_type, _after in ranges],
                # No label is empty, so "" starts a range at its first row.
                "after_labels": [after[0] if after else "" for _n, _t, after in ranges],
                "after_ids": [after[1] if after else "" for _n, _t, after in ranges],
                "page": page,
            },
            {
                **{
                    name: param_types.Array(param_types.STRING)
                    for name in (
                        "node_labels",
                        "node_ids",
                        "edge_types",
                        "after_labels",
                        "after_ids",
                    )
                },
                "page": param_types.INT64,
            },
        )
        pages: list[list[EdgeRow]] = [[] for _range in ranges]
        for range_index, *columns, props in rows:
            pages[range_index].append(_edge_row([*columns, props]))
        return [sorted(found, key=lambda row: far_end(row[0], side))[:page] for found in pages]

    async def _newest_neighbors(
        self,
        nodes: list[NodeKey],
        edge_type: str,
        side: Literal["out", "in"],
        neighbor_label: str,
        order_by: str,
        scan_limit: int,
    ) -> dict[NodeKey, NewestNeighbor]:
        """Spanner picks each node's newest neighbour and returns that one row.

        Per node it seeks to the node's links of this type and label, reads
        at most ``scan_limit + 1`` of them once (the extra one tells whether
        any was left out), joins the first ``scan_limit`` to their
        neighbours and keeps one. So the work on the server follows the
        node's link count, up to the limit, and one row per node comes
        back. Nodes go in batches of ``NEWEST_NEIGHBOR_BATCH`` per statement.
        """
        from google.cloud.spanner_v1 import param_types

        if not nodes or scan_limit <= 0:
            return {}
        if not PUSHED_PROPERTY_NAME.fullmatch(order_by):
            return await super()._newest_neighbors(
                nodes, edge_type, side, neighbor_label, order_by, scan_limit
            )
        here, other, index = (
            ("src", "dst", "_BASE_TABLE") if side == "out" else ("dst", "src", "GraphEdgesByTarget")
        )
        columns = "src_label, src_id, edge_type, dst_label, dst_id"
        statement = (
            f"SELECT s.i, ARRAY_LENGTH(s.links) AS linked, c.src_label, c.src_id, c.edge_type, "
            "c.dst_label, c.dst_id, c.props, c.neighbor_props, c.neighbor_embedding "
            "FROM (SELECT i, ARRAY("
            "SELECT AS STRUCT g.src_label, g.src_id, g.edge_type, g.dst_label, g.dst_id, g.props "
            f"FROM GraphEdges@{{FORCE_INDEX={index}}} AS g "
            f"WHERE g.{here}_label = node_label AND g.{here}_id = @node_ids[OFFSET(i)] "
            f"AND g.edge_type = @edge_type AND g.{other}_label = @neighbor_label "
            f"ORDER BY g.{other}_id LIMIT @one_more) AS links "
            "FROM UNNEST(@node_labels) AS node_label WITH OFFSET i) AS s "
            "LEFT JOIN UNNEST(ARRAY("
            f"SELECT AS STRUCT {', '.join('e.' + name for name in columns.split(', '))}, "
            "COALESCE(TO_JSON_STRING(e.props), '{}') AS props, "
            "COALESCE(TO_JSON_STRING(n.props), '{}') AS neighbor_props, "
            "n.embedding AS neighbor_embedding "
            "FROM UNNEST(s.links) AS e WITH OFFSET position "
            f"JOIN GraphNodes AS n ON n.label = e.{other}_label AND n.node_id = e.{other}_id "
            "WHERE position < @scan_limit "
            "AND COALESCE(JSON_VALUE(e.props, '$.link_status'), 'confirmed') != 'rejected' "
            f"ORDER BY IF(JSON_TYPE(JSON_QUERY(n.props, '$.{order_by}')) = 'string', "
            f"JSON_VALUE(n.props, '$.{order_by}'), '') DESC, e.{other}_id LIMIT 1)) AS c "
            # A node with nothing usable is reported only when links were left out.
            "WHERE c.src_label IS NOT NULL OR ARRAY_LENGTH(s.links) > @scan_limit"
        )
        types = {
            "node_labels": param_types.Array(param_types.STRING),
            "node_ids": param_types.Array(param_types.STRING),
            "edge_type": param_types.STRING,
            "neighbor_label": param_types.STRING,
            "scan_limit": param_types.INT64,
            "one_more": param_types.INT64,
        }
        newest: dict[NodeKey, NewestNeighbor] = {}
        for start in range(0, len(nodes), NEWEST_NEIGHBOR_BATCH):
            batch = nodes[start : start + NEWEST_NEIGHBOR_BATCH]
            rows = await self._query(
                statement,
                {
                    "node_labels": [node[0] for node in batch],
                    "node_ids": [node[1] for node in batch],
                    "edge_type": edge_type,
                    "neighbor_label": neighbor_label,
                    "scan_limit": scan_limit,
                    "one_more": scan_limit + 1,
                },
                types,
            )
            for node_index, linked, *edge, props, neighbor_props, neighbor_embedding in rows:
                complete = linked <= scan_limit
                if edge[0] is not None:
                    chosen = (
                        _edge_row([*edge, props]),
                        _node_props(neighbor_props, neighbor_embedding) or {},
                    )
                    newest[batch[node_index]] = (chosen, complete)
                elif not complete:
                    newest[batch[node_index]] = (None, False)
        return newest

    async def _edge_rows_by_key(self, keys: list[EdgeKey]) -> list[EdgeRow]:
        from google.cloud.spanner_v1 import KeySet

        if not keys:
            return []
        rows = await self._read(
            "GraphEdges",
            EDGE_COLUMNS,
            KeySet(keys=[[s[0], s[1], t, d[0], d[1]] for s, t, d in keys]),
        )
        return [_edge_row(row) for row in rows]

    async def _upsert_edges(self, items: list[tuple[EdgeKey, dict[str, Any]]]) -> int:
        from google.cloud.spanner_v1 import KeySet

        if not items:
            return 0
        budget = self._budget

        def write(run: list[tuple[EdgeKey, dict[str, Any]]], enforce: bool) -> Any:
            def work(transaction: Any) -> int:
                endpoints = sorted({key[0] for key, _u in run} | {key[2] for key, _u in run})
                existing_nodes = {
                    (label, node_id)
                    for label, node_id in transaction.read(
                        "GraphNodes",
                        ["label", "node_id"],
                        KeySet(keys=[list(key) for key in endpoints]),
                    )
                }
                wanted = sorted(
                    {
                        key
                        for key, _u in run
                        if key[0] in existing_nodes and key[2] in existing_nodes
                    }
                )
                if not wanted:
                    return 0
                current = {
                    key: props
                    for key, props in (
                        _edge_row(list(row))
                        for row in transaction.read(
                            "GraphEdges",
                            EDGE_COLUMNS,
                            KeySet(keys=[[s[0], s[1], t, d[0], d[1]] for s, t, d in wanted]),
                        )
                    )
                }
                wanted_set = set(wanted)
                for key, updates in run:
                    if key in wanted_set:
                        apply_set(current.setdefault(key, {}), updates)
                if enforce:
                    budget.check([edge_row_cost(key, props) for key, props in current.items()])
                transaction.insert_or_update(
                    "GraphEdges",
                    EDGE_COLUMNS,
                    [
                        [s[0], s[1], edge_type, d[0], d[1], json_param(props)]
                        for (s, edge_type, d), props in current.items()
                    ],
                )
                return len(wanted)

            return work

        counts = await self._write_in_commits(
            group_by_key(items, lambda item: item[0]),
            lambda group: edge_row_cost(
                group[0][0], {k: v for _key, updates in group for k, v in updates.items()}
            ),
            write,
        )
        return sum(counts)

    async def _change_graph(
        self,
        nodes: list[NodeKey],
        edges: list[EdgeKey],
        ends: list[NodeKey],
        change: GraphChange,
    ) -> None:
        """One transaction: three keyed reads, then one commit."""
        from google.cloud.spanner_v1 import KeySet

        def rows_at(transaction: Any, table: str, columns: list[str], keys: Any) -> list[Any]:
            if not keys:
                return []
            return list(transaction.read(table, columns, KeySet(keys=[list(k) for k in keys])))

        def work(transaction: Any) -> None:
            stored = rows_at(transaction, "GraphNodes", NODE_COLUMNS, sorted(set(nodes)))
            current = {(row[0], row[1]): _node_props(row[2], row[3]) or {} for row in stored}
            embeddings = {(row[0], row[1]): row[3] for row in stored}
            present = {
                (label, node_id)
                for label, node_id in rows_at(
                    transaction, "GraphNodes", ["label", "node_id"], sorted(set(ends))
                )
            }
            links = dict(
                _edge_row(list(row))
                for row in rows_at(
                    transaction,
                    "GraphEdges",
                    EDGE_COLUMNS,
                    sorted({(*source, kind, *target) for source, kind, target in edges}),
                )
            )
            node_updates, edge_updates = change(current, links, present)
            previous = {key: dict(props) for key, props in current.items()}
            for (label, node_id), updates in node_updates.items():
                props = current.setdefault((label, node_id), {key_property(label): node_id})
                apply_set(props, updates)
            exists = present | set(current)
            written = {}
            for key, updates in edge_updates.items():
                if key[0] in exists and key[2] in exists:
                    written[key] = links.get(key, {})
                    apply_set(written[key], updates)
            node_rows = self._node_rows(current, node_updates, False, previous, embeddings)
            if node_rows:
                transaction.insert_or_update("GraphNodes", NODE_COLUMNS, node_rows)
            if written:
                transaction.insert_or_update(
                    "GraphEdges",
                    EDGE_COLUMNS,
                    [
                        [*source, kind, *target, json_param(props)]
                        for (source, kind, target), props in written.items()
                    ],
                )

        await self._transact(work)

    async def _delete_edges(self, keys: list[EdgeKey]) -> None:
        if not keys:
            return
        await self._delete_edge_rows([[s[0], s[1], t, d[0], d[1]] for s, t, d in keys])

    async def _clear(self) -> None:
        if self._tenant_fence is not None:
            from context_graph.adapters.spanner.tenant_control import TenantFenceError

            # Partitioned DML cannot atomically read the ownership/epoch row.
            # Require a bounded, fenced rebuild implementation before enabling it.
            raise TenantFenceError("Tenant graph clear requires fenced rebuild support")

        def clear() -> None:
            self._database.execute_partitioned_dml("DELETE FROM GraphEdges WHERE TRUE")
            self._database.execute_partitioned_dml("DELETE FROM GraphNodes WHERE TRUE")

        await asyncio.to_thread(clear)

    # ------------------------------------------------------------------
    # Native fast paths and lifecycle
    # ------------------------------------------------------------------

    async def search_similar_events(
        self,
        query_embedding: list[float],
        *,
        session_id: str | None = None,
        top_k: int = 10,
        threshold: float = 0.0,
    ) -> list[tuple[str, float]]:
        """Exact cosine search over Event rows; one session's rows when scoped."""
        from google.cloud.spanner_v1 import param_types

        if len(query_embedding) != self._dimensions:
            return await super().search_similar_events(
                query_embedding, session_id=session_id, top_k=top_k, threshold=threshold
            )
        params: dict[str, Any] = {"query": [float(v) for v in query_embedding], "top_k": top_k}
        types: dict[str, Any] = {
            "query": param_types.Array(param_types.FLOAT64),
            "top_k": param_types.INT64,
        }
        scope = ""
        if session_id is not None:
            scope = "AND session_id = @session_id "
            params["session_id"] = session_id
            types["session_id"] = param_types.STRING
        rows = await self._query(
            "SELECT node_id, COSINE_DISTANCE(embedding, @query) AS distance "
            "FROM GraphNodes WHERE label = 'Event' AND embedding IS NOT NULL "
            f"{scope}ORDER BY distance, node_id LIMIT @top_k",
            params,
            types,
        )
        results = []
        for node_id, distance in rows:
            score = max(0.0, min(1.0, 1.0 - float(distance) / 2.0))
            if score >= threshold:
                results.append((str(node_id), score))
        return results

    async def search_similar_entities(
        self,
        query_embedding: list[float],
        top_k: int = 10,
        threshold: float = 0.75,
    ) -> list[dict[str, Any]]:
        from google.cloud.spanner_v1 import param_types

        if len(query_embedding) != self._dimensions:
            return await super().search_similar_entities(query_embedding, top_k, threshold)
        rows = await self._query(
            "SELECT node_id, props, APPROX_COSINE_DISTANCE(embedding, @query, "
            f"options => JSON '{VECTOR_SEARCH_OPTIONS}') AS distance "
            f"FROM GraphNodes@{{FORCE_INDEX={ENTITY_VECTOR_INDEX}}} "
            "WHERE embedding IS NOT NULL AND entity_embedding_member IS NOT NULL "
            "ORDER BY distance LIMIT @top_k",
            {"query": [float(v) for v in query_embedding], "top_k": top_k},
            {"query": param_types.Array(param_types.FLOAT64), "top_k": param_types.INT64},
        )
        results = []
        for node_id, props, distance in rows:
            score = max(0.0, min(1.0, 1.0 - float(distance) / 2.0))
            if score < threshold:
                continue
            values = json_value(props)
            if (
                not isinstance(values, dict)
                or not isinstance(values.get("entity_id"), str)
                or not values["entity_id"]
                or values["entity_id"] != node_id
            ):
                log.warning("spanner_entity_ann_invalid_identity")
                continue
            results.append(
                {
                    "entity_id": node_id,
                    "name": values.get("name"),
                    "entity_type": values.get("entity_type"),
                    "score": score,
                }
            )
        return results

    async def health_ping(self) -> bool:
        try:
            await self._query("SELECT 1")
        except RuntimeFencedError:
            raise
        except Exception:  # noqa: BLE001
            return False
        return True

    async def apply_ordered_mutations(
        self,
        nodes: list[NodeWrite],
        states: list[StateChange],
        edges: list[EdgeWrite],
        *,
        reinterpret: bool = False,
    ) -> dict[str, int]:
        return await self._commit_graph_rows(nodes, states, edges, reinterpret=reinterpret)

    async def apply_extraction(
        self, nodes: list[NodeWrite], edges: list[EdgeWrite]
    ) -> dict[str, int]:
        if not nodes and not edges:
            return {"nodes": 0, "edges": 0}
        return await self._commit_graph_rows(nodes, [], edges, extraction=True)

    async def _commit_graph_rows(
        self,
        nodes: list[NodeWrite],
        states: list[StateChange],
        edges: list[EdgeWrite],
        *,
        reinterpret: bool = False,
        extraction: bool = False,
    ) -> dict[str, int]:
        from google.cloud.spanner_v1 import KeySet

        from context_graph.adapters.extraction_writes import extraction_keys, extraction_rows
        from context_graph.domain.pack_removals import (
            validate_edge_removals,
            validate_node_removals,
        )
        from context_graph.domain.write_order import decide, snapshot_keys

        validate_node_removals(nodes)
        validate_edge_removals(edges)
        node_keys, edge_keys = (
            extraction_keys(nodes, edges) if extraction else snapshot_keys(nodes, states, edges)
        )

        def work(transaction: Any) -> dict[str, int]:
            rows = list(
                transaction.read(
                    "GraphNodes",
                    NODE_COLUMNS,
                    KeySet(keys=[list(key) for key in sorted(node_keys)]),
                )
            )
            current_nodes = {(r[0], r[1]): _node_props(r[2], r[3]) for r in rows}
            keys = [
                [key[0][0], key[0][1], key[1], key[2][0], key[2][1]] for key in sorted(edge_keys)
            ]
            edge_rows = (
                list(transaction.read("GraphEdges", EDGE_COLUMNS, KeySet(keys=keys)))
                if keys
                else []
            )
            current_edges = {
                ((r[0], r[1]), r[2], (r[3], r[4])): json_value(r[5]) for r in edge_rows
            }
            if extraction:
                node_updates, edge_updates, report = extraction_rows(
                    nodes, edges, current_nodes, current_edges
                )
            else:
                node_updates, edge_updates, report = decide(
                    nodes, states, edges, current_nodes, current_edges, reinterpret=reinterpret
                )
            self._budget.check(
                [
                    node_row_cost(k, v, self._embedding_column(k[0], v))
                    for k, v in node_updates.items()
                ]
                + [edge_row_cost(k, v) for k, v in edge_updates.items()]
            )
            if node_updates:
                transaction.insert_or_update(
                    "GraphNodes",
                    NODE_COLUMNS,
                    [self._node_row(key, props) for key, props in node_updates.items()],
                )
            if edge_updates:
                transaction.insert_or_update(
                    "GraphEdges",
                    EDGE_COLUMNS,
                    [
                        [key[0][0], key[0][1], key[1], key[2][0], key[2][1], json_param(props)]
                        for key, props in edge_updates.items()
                    ],
                )
            return report

        report: dict[str, int] = await self._transact(work)
        return report

    async def get_relationship_intents(self, keys: list[str]) -> dict[str, dict[str, Any]]:
        found = await self._get_nodes([(RECOVERY_LABEL, key) for key in keys])
        return {key: props for (_label, key), props in found.items()}

    async def put_relationship_intent(
        self, record: dict[str, Any], *, reinterpret: bool = False
    ) -> None:
        from google.cloud.spanner_v1 import KeySet

        def work(transaction: Any) -> None:
            rows = list(
                transaction.read(
                    "GraphNodes", ["props"], KeySet(keys=[[RECOVERY_LABEL, record["node_id"]]])
                )
            )
            before = json_value(rows[0][0]) if rows else None
            merged = merge_relationship_intent(before, record, reinterpret=reinterpret)
            if merged is None:
                return
            record_to_store = merged
            self._budget.check(
                [node_row_cost((RECOVERY_LABEL, record["node_id"]), record_to_store, None)]
            )
            transaction.insert_or_update(
                "GraphNodes",
                NODE_COLUMNS,
                [[RECOVERY_LABEL, record["node_id"], json_param(record_to_store), None]],
            )

        await self._transact(work)

    async def relationship_intents(self, after: str | None, limit: int) -> list[dict[str, Any]]:
        from google.cloud.spanner_v1 import param_types

        if not 0 < limit <= 1000:
            raise ValueError("Recovery page limit outside 1..1000")
        rows = await self._query(
            "SELECT props FROM GraphNodes WHERE label = @label AND node_id > @after "
            "ORDER BY node_id LIMIT @limit",
            {"label": RECOVERY_LABEL, "after": after or "", "limit": limit},
            {"label": param_types.STRING, "after": param_types.STRING, "limit": param_types.INT64},
        )
        return [json_value(row[0]) for row in rows]

    def _ordered_recovery_edge(
        self,
        transaction: Any,
        edge: EdgeWrite,
        existing: dict[str, Any] | None,
        *,
        reinterpret: bool = False,
    ) -> list[Any]:
        from google.cloud.spanner_v1 import KeySet

        from context_graph.domain.write_order import decide, edge_key, snapshot_keys

        key = edge_key(edge)
        keys, _edges = snapshot_keys([], [], [edge])
        rows = list(
            transaction.read(
                "GraphNodes",
                NODE_COLUMNS,
                KeySet(keys=[list(k) for k in sorted(keys)]),
            )
        )
        stored_nodes = {(row[0], row[1]): _node_props(row[2], row[3]) for row in rows}
        node_updates, edge_updates, _report = decide(
            [],
            [],
            [edge],
            stored_nodes,
            {key: existing} if existing is not None else {},
            reinterpret=reinterpret,
        )
        costs = [node_row_cost(k, props, None) for k, props in node_updates.items()]
        costs += [edge_row_cost(k, props) for k, props in edge_updates.items()]
        if node_updates:
            transaction.insert_or_update(
                "GraphNodes",
                NODE_COLUMNS,
                [self._node_row(k, props) for k, props in node_updates.items()],
            )
        if edge_updates:
            transaction.insert_or_update(
                "GraphEdges",
                EDGE_COLUMNS,
                [
                    [k[0][0], k[0][1], k[1], k[2][0], k[2][1], json_param(props)]
                    for k, props in edge_updates.items()
                ],
            )
        return costs

    async def settle_relationship_intent(
        self, key: str, generation: str, status: str, edge: EdgeWrite | None = None
    ) -> str:
        from google.cloud.spanner_v1 import KeySet

        def work(transaction: Any) -> str:
            rows = list(
                transaction.read("GraphNodes", ["props"], KeySet(keys=[[RECOVERY_LABEL, key]]))
            )
            if not rows:
                return "superseded"
            record = json_value(rows[0][0])
            if record["generation"] != generation:
                return "superseded"
            if record["status"] in {
                "recovered",
                "existing_relationship_kept",
                "superseded_by_replay",
            }:
                return str(record["status"])
            result = status
            costs = []
            if edge is not None:
                if [edge.edge_type, asdict(edge.source), asdict(edge.target)] != [
                    record["edge_type"],
                    record["source"],
                    record["target"],
                ]:
                    raise RuntimeFencedError("Recovery endpoint identity changed")
                source, target = self._ref_key(edge.source), self._ref_key(edge.target)
                endpoints = list(
                    transaction.read(
                        "GraphNodes",
                        ["label", "node_id"],
                        KeySet(keys=[list(source), list(target)]),
                    )
                )
                if {tuple(row) for row in endpoints} != {source, target}:
                    result = "endpoint_missing"
                else:
                    edge_key = [source[0], source[1], edge.edge_type, target[0], target[1]]
                    present = list(
                        transaction.read("GraphEdges", ["props"], KeySet(keys=[edge_key]))
                    )
                    if present:
                        if record.get("patch_existing"):
                            props = dict(json_value(present[0][0]))
                            updates, clears = existing_relationship_patch(
                                record, edge.properties, edge.remove_properties, props
                            )
                            if edge.order is not None:
                                from dataclasses import replace

                                costs.extend(
                                    self._ordered_recovery_edge(
                                        transaction,
                                        replace(
                                            edge,
                                            properties=updates,
                                            remove_properties=clears,
                                        ),
                                        props,
                                        reinterpret=bool(record.get("reinterpreting")),
                                    )
                                )
                            else:
                                props.update(updates)
                                for name in clears:
                                    props.pop(name, None)
                                costs.append(edge_row_cost((source, edge.edge_type, target), props))
                                transaction.insert_or_update(
                                    "GraphEdges", EDGE_COLUMNS, [[*edge_key, json_param(props)]]
                                )
                        result = "existing_relationship_kept"
                    else:
                        result = "recovered"
                        if edge.order is not None:
                            costs.extend(
                                self._ordered_recovery_edge(
                                    transaction,
                                    edge,
                                    None,
                                    reinterpret=bool(record.get("reinterpreting")),
                                )
                            )
                        else:
                            costs.append(
                                edge_row_cost((source, edge.edge_type, target), edge.properties)
                            )
                            transaction.insert(
                                "GraphEdges",
                                EDGE_COLUMNS,
                                [[*edge_key, json_param(edge.properties)]],
                            )
            record["status"] = result
            costs.append(node_row_cost((RECOVERY_LABEL, key), record, None))
            self._budget.check(costs)
            transaction.insert_or_update(
                "GraphNodes", NODE_COLUMNS, [[RECOVERY_LABEL, key, json_param(record), None]]
            )
            return result

        result: str = await self._transact(work)
        return result
