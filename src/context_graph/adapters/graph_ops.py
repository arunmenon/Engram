"""Generic graph operations over storage primitives (ADR-0019, ADR-0018).

``GraphOperations`` implements every method of the ``GraphBackend`` port
(GraphStore, GraphMaintenance, UserStore, and ``GraphReads`` via
``reads``) in terms of a few batch primitives a backend provides:

- ``_get_nodes(keys)``, ``_find_nodes(label, where)``
- ``_upsert_nodes(items)``, ``_delete_nodes(keys)`` (detach delete)
- ``_edges(sources=, targets=, edge_type=)``
- ``_upsert_edges(items)``, ``_delete_edges(keys)``, ``_clear()``

These are the "generic fallbacks built from the basic operations" of
ADR-0019 §1. A backend may override any method with a fast path; the
conformance suite checks both give the same answers. Semantics follow the
Neo4j adapter's Cypher, which the suites pin:

- nodes are keyed by label and id property (the uniqueness constraints);
- writes are MERGE: one node per key, one edge per (source, type, target);
- an edge whose endpoint does not exist is not created (MATCH fails);
- setting a property to None removes it;
- vector scores are ``(1 + cosine) / 2`` in [0, 1], as Neo4j's index.

Multi-step writes are not atomic across primitives, except through
``_change_graph(nodes, edges, ends, change)``: a read-then-write step that
backends with concurrent writers run as one transaction.

Source: ADR-0009, ADR-0011, ADR-0012, ADR-0014, ADR-0018, ADR-0019
"""

from __future__ import annotations

import math
from collections import Counter
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING, Any, Literal

import orjson
import structlog

from context_graph.domain.pack_removals import validate_edge_removals, validate_node_removals
from context_graph.domain.user_memory import (
    Observation,
    merged_preference,
    merged_skill_assessment,
    new_observations,
    preference_identity,
    skill_identity,
)
from context_graph.ports.deadlines import bounded_by_timeout_s
from context_graph.ports.errors import InvalidRequestError
from context_graph.ports.graph_reads import NEIGHBOR_ROW_KEYS

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping

    from context_graph.domain.models import (
        AtlasResponse,
        BeliefNode,
        Edge,
        EntityNode,
        EpisodeNode,
        EventNode,
        GoalNode,
        LineageQuery,
        SubgraphQuery,
        SummaryNode,
    )
    from context_graph.domain.ontology import OntologyRegistry
    from context_graph.ports.pack_graph import (
        Direction,
        EdgeWrite,
        NodeRef,
        NodeWrite,
        StateChange,
    )
    from context_graph.retrieval.engine import RetrievalEngine
    from context_graph.settings import DecaySettings, PPRSettings

log = structlog.get_logger(__name__)

# Label -> id property (the uniqueness constraints in adapters/neo4j/queries.py)
LABEL_KEYS: dict[str, str] = {
    "Event": "event_id",
    "Entity": "entity_id",
    "Summary": "summary_id",
    "UserProfile": "profile_id",
    "Preference": "preference_id",
    "Skill": "skill_id",
    "Workflow": "workflow_id",
    "BehavioralPattern": "pattern_id",
    "Belief": "belief_id",
    "Goal": "goal_id",
    "Episode": "episode_id",
}


def key_property(label: str) -> str:
    """The property identifying nodes of ``label``: today's id field, else ``node_id``."""
    return LABEL_KEYS.get(label, "node_id")


# Edge type -> (source label, target label), as the MERGE_* templates match
EDGE_ENDPOINTS: dict[str, tuple[str, str]] = {
    "FOLLOWS": ("Event", "Event"),
    "CAUSED_BY": ("Event", "Event"),
    "SIMILAR_TO": ("Event", "Event"),
    "REFERENCES": ("Event", "Entity"),
    "SUMMARIZES": ("Summary", "Event"),
    "SAME_AS": ("Entity", "Entity"),
    "RELATED_TO": ("Entity", "Entity"),
    "HAS_PROFILE": ("Entity", "UserProfile"),
    "HAS_PREFERENCE": ("Entity", "Preference"),
    "HAS_SKILL": ("Entity", "Skill"),
    "DERIVED_FROM": ("Preference", "Event"),
    "EXHIBITS_PATTERN": ("Entity", "BehavioralPattern"),
    "INTERESTED_IN": ("Entity", "Entity"),
    "ABOUT": ("Preference", "Entity"),
    "ABSTRACTED_FROM": ("Workflow", "Workflow"),
    "PARENT_SKILL": ("Skill", "Skill"),
    "CONTRADICTS": ("Belief", "Belief"),
    "SUPERSEDES": ("Belief", "Belief"),
    "PURSUES": ("Entity", "Goal"),
    "CONTAINS": ("Episode", "Event"),
}

STATS_NODE_LABELS = (
    "Event",
    "Entity",
    "Summary",
    "UserProfile",
    "Preference",
    "Skill",
    "Workflow",
    "BehavioralPattern",
)
STATS_EDGE_TYPES = (
    "FOLLOWS",
    "CAUSED_BY",
    "SIMILAR_TO",
    "REFERENCES",
    "SUMMARIZES",
    "SAME_AS",
    "RELATED_TO",
)
ORPHAN_LABELS = ("Entity", "Preference", "Skill", "Workflow", "BehavioralPattern")

# DERIVED_FROM sources allowed by write_derived_from_edge (user_queries allowlist)
DERIVED_FROM_SOURCES: dict[str, str] = {
    "preference_id": "Preference",
    "skill_id": "Skill",
    "pattern_id": "BehavioralPattern",
    "workflow_id": "Workflow",
}

ENTITY_EVENTS_LIMIT = 100
SAME_AS_MAX_HOPS = 3
LINEAGE_MAX_HOPS = 10

NodeKey = tuple[str, str]  # (label, id)
EdgeKey = tuple[NodeKey, str, NodeKey]  # (source, type, target)
EdgeRow = tuple[EdgeKey, dict[str, Any]]
# A REFERENCES link with its properties and the properties of the node it starts at
ReferenceRow = tuple[EdgeKey, dict[str, Any], dict[str, Any]]
NodeProps = dict[NodeKey, dict[str, Any]]
EdgeProps = dict[EdgeKey, dict[str, Any]]
# One read-then-write step: stored nodes, stored edges and existing link ends -> updates
type GraphChange = Callable[[NodeProps, EdgeProps, set[NodeKey]], tuple[NodeProps, EdgeProps]]

# Evidence links written together with their memory; the rest of a longer list follows
EVIDENCE_LINKS_PER_STEP = 1000
# One page request: edges of one type at one node, after an other-endpoint key (None: start)
NeighborRange = tuple[NodeKey, str, NodeKey | None]
# (the chosen link and the neighbour's properties, or None; every link was looked at).
# A node with no usable neighbour among the links looked at has an entry only
# when it has further links, so "no neighbour" is never mistaken for "none found yet".
NewestNeighbor = tuple[tuple[EdgeRow, dict[str, Any]] | None, bool]


def near_end(key: EdgeKey, side: Literal["out", "in"]) -> NodeKey:
    """The node an edge is read from: its source going out, its target coming in."""
    return key[0] if side == "out" else key[2]


def far_end(key: EdgeKey, side: Literal["out", "in"]) -> NodeKey:
    """The other endpoint of an edge read from ``near_end``."""
    return key[2] if side == "out" else key[0]


def stored_values(values: dict[str, Any]) -> dict[str, Any]:
    """Property values as every backend stores them (PackGraph contract).

    None is not written; nested maps, and lists holding maps or lists,
    become JSON text, as Neo4j properties cannot hold them.
    """
    stored: dict[str, Any] = {}
    for name, value in values.items():
        if value is None:
            continue
        if isinstance(value, dict) or (
            isinstance(value, list) and any(isinstance(item, dict | list) for item in value)
        ):
            value = orjson.dumps(value).decode()
        stored[name] = value
    return stored


def state_change_applies(props: dict[str, Any] | None, change: StateChange) -> bool:
    """Whether a transition moves this node (it exists, is elsewhere, is allowed from here)."""
    if props is None or props.get("status") == change.to_state:
        return False
    return not change.only_from or props.get("status") in change.only_from


def iso_now() -> str:
    return datetime.now(UTC).isoformat()


def apply_set(props: dict[str, Any], updates: dict[str, Any]) -> None:
    """Neo4j SET semantics: assign values, remove keys set to None."""
    for key, value in updates.items():
        if value is None:
            props.pop(key, None)
        else:
            props[key] = value


def newest_first(rows: list[dict[str, Any]], key: str = "occurred_at") -> list[dict[str, Any]]:
    return sorted(rows, key=lambda r: str(r.get(key, "")), reverse=True)


def cosine_score(query: list[float], vector: list[float]) -> float | None:
    """Neo4j cosine vector-index score, (1 + cosine) / 2; None if undefined."""
    if not vector or len(vector) != len(query):
        return None
    query_norm = math.sqrt(sum(v * v for v in query))
    norm = math.sqrt(sum(v * v for v in vector))
    if query_norm == 0 or norm == 0:
        return None
    cosine = sum(a * b for a, b in zip(query, vector, strict=True)) / (query_norm * norm)
    return (1.0 + cosine) / 2.0


def score_node_matches(
    label: str, rows: list[dict[str, Any]], fields: list[str], terms: list[str], limit: int
) -> list[tuple[dict[str, Any], int]]:
    scored = []
    for props in rows:
        texts: list[str] = []
        for field_name in fields:
            value = props.get(field_name)
            if isinstance(value, str):
                texts.append(value.lower())
            elif isinstance(value, list):
                texts.extend(item.lower() for item in value if isinstance(item, str))
        hits = sum(1 for term in terms if any(term in text for text in texts))
        if hits:
            scored.append((dict(props), hits))
    scored.sort(key=lambda row: (-row[1], str(row[0].get(key_property(label)))))
    return scored[:limit]


class GraphOperations:
    """Every ``GraphBackend`` method, built on primitives a subclass supplies."""

    def __init__(
        self,
        *,
        decay_settings: DecaySettings | None = None,
        ppr_settings: PPRSettings | None = None,
        provenance_source: str = "memory",
    ) -> None:
        self._reads = GraphOperationReads(self)
        self._decay_settings = decay_settings
        self._ppr_settings = ppr_settings
        self._provenance_source = provenance_source
        self._engine: RetrievalEngine | None = None

    async def get_relationship_intents(self, keys: list[str]) -> dict[str, dict[str, Any]]:
        raise NotImplementedError("Backend must implement atomic relationship recovery")

    async def put_relationship_intent(
        self, record: dict[str, Any], *, reinterpret: bool = False
    ) -> None:
        raise NotImplementedError("Backend must implement atomic relationship recovery")

    async def relationship_intents(self, after: str | None, limit: int) -> list[dict[str, Any]]:
        raise NotImplementedError("Backend must implement bounded relationship recovery scans")

    async def settle_relationship_intent(
        self, key: str, generation: str, status: str, edge: EdgeWrite | None = None
    ) -> str:
        raise NotImplementedError("Backend must implement atomic relationship recovery")

    # ------------------------------------------------------------------
    # Primitives (subclasses implement)
    # ------------------------------------------------------------------

    async def _get_nodes(self, keys: list[NodeKey]) -> dict[NodeKey, dict[str, Any]]:
        """Properties of the nodes that exist, by key."""
        raise NotImplementedError

    async def _find_nodes(
        self, label: str, where: dict[str, Any] | None = None
    ) -> list[dict[str, Any]]:
        """Properties of nodes with ``label`` whose properties equal ``where``."""
        raise NotImplementedError

    async def _find_nodes_any(
        self, label: str, conditions: list[dict[str, Any]]
    ) -> list[dict[str, Any]]:
        """Nodes of ``label`` that may match at least one condition (a superset).

        Callers filter exactly, so a backend may narrow this read as far as
        it can do so safely. The default reads the whole label.
        """
        return await self._find_nodes(label) if conditions else []

    async def _search_rows(
        self, fields: dict[str, list[str]], terms: list[str]
    ) -> list[tuple[str, dict[str, Any]]]:
        """(label, properties) of nodes that may hold one of ``terms`` (a superset).

        ``fields`` names the properties searched per label. ``search_nodes``
        matches and ranks exactly, so a backend may narrow this read as far
        as it can do so safely. The default reads each label whole.
        """
        if not terms:
            return []
        return [
            (label, props)
            for label, names in fields.items()
            if names
            for props in await self._find_nodes(label, {})
        ]

    async def _upsert_nodes(self, items: list[tuple[NodeKey, dict[str, Any]]]) -> None:
        """MERGE each node by key, then apply ``apply_set`` with the updates."""
        raise NotImplementedError

    async def _add_event_reads(self, counts: Mapping[str, int], accessed_at: str) -> None:
        """Add to the read counts of the events that exist; never creates one.

        Backends with concurrent writers override this with an atomic add.
        """
        nodes = await self._get_nodes([("Event", event_id) for event_id in counts])
        updates = [
            (
                key,
                {
                    "access_count": int(props.get("access_count") or 0) + counts[key[1]],
                    "last_accessed_at": accessed_at,
                },
            )
            for key, props in nodes.items()
        ]
        if updates:
            await self._upsert_nodes(updates)

    async def _delete_nodes(self, keys: list[NodeKey]) -> int:
        """Detach-delete nodes; return how many existed."""
        raise NotImplementedError

    async def _edges(
        self,
        *,
        sources: list[NodeKey] | None = None,
        targets: list[NodeKey] | None = None,
        edge_type: str | None = None,
    ) -> list[EdgeRow]:
        """Edges matching every given filter (None means any)."""
        raise NotImplementedError

    async def _neighbor_edges(
        self,
        keys: list[NodeKey],
        edge_types: list[str] | None,
        side: Literal["out", "in"],
        limit: int,
    ) -> list[EdgeRow]:
        """Candidate edges leaving (``out``) or entering (``in``) ``keys``.

        Must include, for every key and requested edge type, at least the first
        ``limit`` edges in (other endpoint label, other endpoint id) order; it may
        return more, and edges of other types. ``neighbors`` filters, orders and
        cuts the result, so a backend that bounds this read changes cost only.
        The default reads every edge at the keys.
        """
        if side == "out":
            return await self._edges(sources=keys)
        return await self._edges(targets=keys)

    async def _neighbor_edge_pages(
        self, ranges: list[NeighborRange], side: Literal["out", "in"], page: int
    ) -> list[list[EdgeRow]]:
        """For each (node, edge type, after) range, its next ``page`` edges.

        Edges leave (``out``) or enter (``in``) the node, ordered by the other
        endpoint (label, id), starting after ``after``. The default reads
        every edge at the nodes; a backend should read only the pages.
        """
        if not ranges or page <= 0:
            return [[] for _range in ranges]
        nodes = sorted({node for node, _edge_type, _after in ranges})
        rows = await (self._edges(sources=nodes) if side == "out" else self._edges(targets=nodes))
        pages = []
        for node, edge_type, after in ranges:
            matched = sorted(
                (
                    (key, props)
                    for key, props in rows
                    if near_end(key, side) == node
                    and key[1] == edge_type
                    and (after is None or far_end(key, side) > after)
                ),
                key=lambda row: far_end(row[0], side),
            )
            pages.append(matched[:page])
        return pages

    async def _newest_neighbors(
        self,
        nodes: list[NodeKey],
        edge_type: str,
        side: Literal["out", "in"],
        neighbor_label: str,
        order_by: str,
        scan_limit: int,
    ) -> dict[NodeKey, NewestNeighbor]:
        """Per node, the neighbour ``newest_neighbors`` describes.

        The default reads each node's first ``scan_limit`` links and every
        neighbour on them; a backend should choose on the server.
        """
        if not nodes or scan_limit <= 0:
            return {}
        # No node id is empty, so this starts each range at the label's first link.
        start = (neighbor_label, "")
        pages = await self._neighbor_edge_pages(
            [(node, edge_type, start) for node in nodes], side, scan_limit + 1
        )
        looked_at: dict[NodeKey, tuple[list[EdgeRow], bool]] = {}
        for node, found in zip(nodes, pages, strict=True):
            linked = [row for row in found if far_end(row[0], side)[0] == neighbor_label]
            looked_at[node] = (
                [
                    (key, props)
                    for key, props in linked[:scan_limit]
                    if props.get("link_status", "confirmed") != "rejected"
                ],
                len(linked) <= scan_limit,
            )
        neighbors = await self._get_nodes(
            sorted({far_end(key, side) for rows, _all in looked_at.values() for key, _p in rows})
        )
        newest: dict[NodeKey, NewestNeighbor] = {}
        for node, (rows, complete) in looked_at.items():
            best: tuple[str, EdgeRow] | None = None
            for key, props in rows:
                neighbor = neighbors.get(far_end(key, side))
                if neighbor is None:
                    continue
                value = neighbor.get(order_by)
                text = value if isinstance(value, str) else ""
                if best is None or text > best[0]:
                    best = (text, (key, props))
            if best is not None:
                key, props = best[1]
                chosen = ((key, dict(props)), dict(neighbors[far_end(key, side)]))
                newest[node] = (chosen, complete)
            elif not complete:
                newest[node] = (None, False)
        return newest

    async def _upsert_edges(self, items: list[tuple[EdgeKey, dict[str, Any]]]) -> int:
        """MERGE each edge whose endpoints both exist, then apply the updates."""
        raise NotImplementedError

    async def _change_graph(
        self,
        nodes: list[NodeKey],
        edges: list[EdgeKey],
        ends: list[NodeKey],
        change: GraphChange,
    ) -> None:
        """Read these rows, then write what ``change`` returns for them, as one step.

        ``change`` gets the rows that exist, and which of ``ends`` exist (their
        contents are not read), and returns the values to set. It may run again
        after a conflict, so it must not have side effects. Links whose ends do
        not exist are skipped. Backends with concurrent writers override this
        with one transaction.
        """
        wanted = set(edges)
        stored = [
            row
            for row in await self._edges(sources=sorted({key[0] for key in wanted}))
            if row[0] in wanted
        ]
        present = set(await self._get_nodes(ends))
        node_updates, edge_updates = change(await self._get_nodes(nodes), dict(stored), present)
        await self._upsert_nodes(list(node_updates.items()))
        await self._upsert_edges(list(edge_updates.items()))

    async def _delete_edges(self, keys: list[EdgeKey]) -> None:
        raise NotImplementedError

    async def _clear(self) -> None:
        raise NotImplementedError

    # ------------------------------------------------------------------
    # Shared helpers
    # ------------------------------------------------------------------

    @property
    def reads(self) -> GraphOperationReads:
        return self._reads

    async def read_keyed_nodes(self, keys: list[NodeKey]) -> dict[NodeKey, dict[str, Any]]:
        """Complete primitive read for composed views, retaining backend error translation."""
        return await self._get_nodes(keys)

    async def read_label_nodes(
        self, label: str, where: dict[str, Any] | None = None
    ) -> list[dict[str, Any]]:
        return await self._find_nodes(label, where)

    async def read_search_rows(
        self, fields: dict[str, list[str]], terms: list[str]
    ) -> list[tuple[str, dict[str, Any]]]:
        """Rows that may hold a search term, for composed views to check and rank."""
        return await self._search_rows(fields, terms)

    async def read_label_nodes_any(
        self, label: str, conditions: list[dict[str, Any]]
    ) -> list[dict[str, Any]]:
        """Nodes that may match one of ``conditions`` (a superset), for composed views."""
        return await self._find_nodes_any(label, conditions)

    async def read_matching_edges(
        self,
        *,
        sources: list[NodeKey] | None = None,
        targets: list[NodeKey] | None = None,
        edge_type: str | None = None,
    ) -> list[EdgeRow]:
        return await self._edges(sources=sources, targets=targets, edge_type=edge_type)

    async def read_neighbor_edge_pages(
        self, ranges: list[NeighborRange], side: Literal["out", "in"], page: int
    ) -> list[list[EdgeRow]]:
        """Up to ``page`` edges per range, in other-endpoint order, for composed views."""
        return await self._neighbor_edge_pages(ranges, side, page)

    async def read_newest_neighbors(
        self,
        nodes: list[NodeKey],
        edge_type: str,
        side: Literal["out", "in"],
        neighbor_label: str,
        order_by: str,
        scan_limit: int,
    ) -> dict[NodeKey, NewestNeighbor]:
        """Per node, its neighbour with the greatest ``order_by``, for composed views."""
        return await self._newest_neighbors(
            nodes, edge_type, side, neighbor_label, order_by, scan_limit
        )

    async def record_event_access(self, event_ids: list[str], accessed_at: str) -> None:
        await self.reads.record_access(event_ids, accessed_at)

    async def _node(self, key: NodeKey) -> dict[str, Any] | None:
        return (await self._get_nodes([key])).get(key)

    async def _merge_node(self, label: str, node_id: str, updates: dict[str, Any]) -> None:
        await self._upsert_nodes([((label, node_id), updates)])

    async def _merge_edge(
        self, source: NodeKey, edge_type: str, target: NodeKey, updates: dict[str, Any]
    ) -> None:
        await self._upsert_edges([((source, edge_type, target), updates)])

    async def _typed_edge_items(
        self, edges: list[tuple[str, str, str, dict[str, Any]]]
    ) -> list[tuple[EdgeKey, dict[str, Any]]]:
        items = []
        for source_id, target_id, edge_type, props in edges:
            source_label, target_label = EDGE_ENDPOINTS[edge_type]
            items.append((((source_label, source_id), edge_type, (target_label, target_id)), props))
        return items

    # ------------------------------------------------------------------
    # GraphStore: node writes
    # ------------------------------------------------------------------

    @staticmethod
    def _event_props(node: EventNode) -> dict[str, Any]:
        return {
            "event_type": node.event_type,
            "occurred_at": node.occurred_at.isoformat(),
            "session_id": node.session_id,
            "agent_id": node.agent_id,
            "trace_id": node.trace_id,
            "tool_name": node.tool_name,
            "global_position": node.global_position,
            "keywords": node.keywords,
            "summary": node.summary,
            "importance_score": node.importance_score,
            "access_count": node.access_count,
            "last_accessed_at": (
                node.last_accessed_at.isoformat() if node.last_accessed_at else None
            ),
        }

    async def merge_event_node(self, node: EventNode) -> None:
        await self._merge_node("Event", node.event_id, self._event_props(node))

    async def merge_event_nodes_batch(self, nodes: list[EventNode]) -> None:
        if nodes:
            await self._upsert_nodes(
                [(("Event", node.event_id), self._event_props(node)) for node in nodes]
            )

    async def merge_entity_node(self, node: EntityNode) -> None:
        await self._merge_node(
            "Entity",
            node.entity_id,
            {
                "name": node.name,
                "entity_type": str(node.entity_type),
                "first_seen": node.first_seen.isoformat(),
                "last_seen": node.last_seen.isoformat(),
                "mention_count": node.mention_count,
                "embedding": node.embedding,
            },
        )

    async def merge_summary_node(self, node: SummaryNode) -> None:
        await self._merge_node(
            "Summary",
            node.summary_id,
            {
                "scope": node.scope,
                "scope_id": node.scope_id,
                "content": node.content,
                "created_at": node.created_at.isoformat(),
                "event_count": node.event_count,
                "time_range": [dt.isoformat() for dt in node.time_range],
            },
        )

    async def merge_belief_node(self, node: BeliefNode) -> None:
        await self._merge_node(
            "Belief",
            node.belief_id,
            {
                "belief_text": node.belief_text,
                "confidence": node.confidence,
                "category": str(node.category),
                "created_at": node.created_at.isoformat(),
                "last_confirmed_at": node.last_confirmed_at.isoformat(),
                "confirmation_count": node.confirmation_count,
                "superseded_by": node.superseded_by,
            },
        )

    async def merge_goal_node(self, node: GoalNode) -> None:
        await self._merge_node(
            "Goal",
            node.goal_id,
            {
                "description": node.description,
                "status": str(node.status),
                "created_at": node.created_at.isoformat(),
                "last_active_at": node.last_active_at.isoformat(),
                "priority": node.priority,
                "evidence_count": node.evidence_count,
            },
        )

    async def merge_episode_node(self, node: EpisodeNode) -> None:
        await self._merge_node(
            "Episode",
            node.episode_id,
            {
                "session_id": node.session_id,
                "start_time": node.start_time.isoformat(),
                "end_time": node.end_time.isoformat(),
                "event_count": node.event_count,
                "episode_type": str(node.episode_type),
                "summary_id": node.summary_id,
            },
        )

    async def merge_entity_node_raw(
        self,
        entity_id: str,
        name: str,
        entity_type: str,
        first_seen: str,
        last_seen: str,
        mention_count: int,
        embedding: list[float] | None = None,
    ) -> None:
        await self._merge_node(
            "Entity",
            entity_id,
            {
                "name": name,
                "entity_type": entity_type,
                "first_seen": first_seen,
                "last_seen": last_seen,
                "mention_count": mention_count,
                "embedding": embedding or [],
            },
        )

    # ------------------------------------------------------------------
    # GraphStore: edges
    # ------------------------------------------------------------------

    async def create_edge(self, edge: Edge) -> None:
        edge_type = str(edge.edge_type)
        if edge_type not in EDGE_ENDPOINTS:
            msg = f"Unknown edge type: {edge.edge_type}"
            raise ValueError(msg)
        await self._upsert_edges(
            await self._typed_edge_items(
                [(edge.source, edge.target, edge_type, dict(edge.properties))]
            )
        )

    async def create_edges_batch(self, edges: list[Edge]) -> None:
        typed = []
        for edge in edges:
            edge_type = str(edge.edge_type)
            if edge_type not in EDGE_ENDPOINTS:
                log.warning("skipping_unknown_edge_type", edge_type=edge_type)
                continue
            typed.append((edge.source, edge.target, edge_type, dict(edge.properties)))
        if typed:
            await self._upsert_edges(await self._typed_edge_items(typed))

    async def merge_typed_edge(
        self, source_id: str, target_id: str, edge_type: str, props: dict[str, Any] | None = None
    ) -> None:
        if edge_type not in EDGE_ENDPOINTS:
            msg = f"Unknown edge type: {edge_type}"
            raise ValueError(msg)
        await self._upsert_edges(
            await self._typed_edge_items([(source_id, target_id, edge_type, props or {})])
        )

    # ------------------------------------------------------------------
    # GraphStore: enrichment, entities, vectors
    # ------------------------------------------------------------------

    async def _update_existing(self, key: NodeKey, updates: dict[str, Any]) -> bool:
        if await self._node(key) is None:
            return False
        await self._upsert_nodes([(key, updates)])
        return True

    async def update_event_enrichment(
        self, event_id: str, keywords: list[str], importance_score: int
    ) -> None:
        await self._update_existing(
            ("Event", event_id), {"keywords": keywords, "importance_score": importance_score}
        )

    async def store_event_embedding(self, event_id: str, embedding: list[float]) -> None:
        await self._update_existing(("Event", event_id), {"embedding": embedding})

    async def adjust_node_importance(
        self,
        node_id: str,
        delta: int,
        min_value: int = 1,
        max_value: int = 10,
    ) -> bool:
        props = await self._node(("Event", node_id))
        if props is None:
            return False
        current = props.get("importance_score")
        if current is None:
            value = max(min_value, min(max_value, max(min_value, 5 + delta)))
        else:
            value = int(max(min_value, min(max_value, current + delta)))
        await self._upsert_nodes([(("Event", node_id), {"importance_score": value})])
        return True

    async def get_entities(self, limit: int = 1000) -> list[dict[str, Any]]:
        entities = await self._find_nodes("Entity")
        return [
            {
                "entity_id": p["entity_id"],
                "name": p.get("name"),
                "entity_type": p.get("entity_type"),
            }
            for p in entities[:limit]
        ]

    async def _newest_references(
        self,
        targets: list[NodeKey],
        limit: int,
        *,
        events_outside_session: str | None = None,
        skip_rejected: bool = False,
    ) -> list[ReferenceRow]:
        """The ``limit`` REFERENCES links into ``targets`` whose source is newest.

        Newest by the source's ``occurred_at`` text; equal times keep link order
        (target, then source). ``events_outside_session`` keeps only links from
        events of another session. A link whose source no longer exists is left
        out. This default reads every link and source; a backend that can sort
        and cut in storage overrides it.
        """
        references = await self._edges(targets=targets, edge_type="REFERENCES")
        sources = await self._get_nodes([edge_key[0] for edge_key, _props in references])
        rows: list[ReferenceRow] = []
        for edge_key, props in references:
            source = sources.get(edge_key[0])
            if source is None:
                continue
            if skip_rejected and props.get("link_status", "confirmed") == "rejected":
                continue
            if events_outside_session is not None and (
                edge_key[0][0] != "Event" or source.get("session_id") == events_outside_session
            ):
                continue
            rows.append((edge_key, props, source))
        rows.sort(key=lambda row: str(row[2].get("occurred_at", "")), reverse=True)
        return rows[:limit]

    async def read_newest_references(
        self,
        targets: list[NodeKey],
        limit: int,
        *,
        events_outside_session: str | None = None,
        skip_rejected: bool = False,
    ) -> list[ReferenceRow]:
        """``_newest_references`` for composed views, retaining backend error translation."""
        return await self._newest_references(
            targets,
            limit,
            events_outside_session=events_outside_session,
            skip_rejected=skip_rejected,
        )

    async def _referencing_events(self, entities: list[NodeKey]) -> list[dict[str, Any]]:
        """The newest ``ENTITY_EVENTS_LIMIT`` nodes that reference ``entities``."""
        rows = await self._newest_references(entities, ENTITY_EVENTS_LIMIT)
        return [dict(source) | {"ref_props": dict(props)} for _key, props, source in rows]

    async def get_entity(self, entity_id: str) -> dict[str, Any] | None:
        entity = ("Entity", entity_id)
        props = await self._node(entity)
        if props is None:
            return None
        events = await self._referencing_events([entity])
        return {"entity": dict(props), "connected_events": events}

    async def get_entity_with_cluster(self, entity_id: str) -> dict[str, Any] | None:
        start = ("Entity", entity_id)
        if await self._node(start) is None:
            return None
        cluster = [start]
        frontier = [start]
        for _hop in range(SAME_AS_MAX_HOPS):
            if not frontier:
                break
            outgoing = await self._edges(sources=frontier, edge_type="SAME_AS")
            incoming = await self._edges(targets=frontier, edge_type="SAME_AS")
            next_frontier = []
            for (source, _type, target), _props in outgoing + incoming:
                for other in (source, target):
                    if other not in cluster:
                        cluster.append(other)
                        next_frontier.append(other)
            frontier = next_frontier
        nodes = await self._get_nodes(cluster)
        return {
            "entities": {key[1]: dict(nodes[key]) for key in cluster if key in nodes},
            "connected_events": await self._referencing_events(cluster),
        }

    async def consolidate_entity_cluster(self, cluster_ids: list[str], canonical_id: str) -> None:
        if not cluster_ids or not canonical_id:
            return
        resolved_at = iso_now()
        await self._upsert_edges(
            [
                (
                    (("Entity", member_id), "SAME_AS", ("Entity", canonical_id)),
                    {
                        "confidence": 1.0,
                        "justification": "transitive_closure",
                        "resolved_at": resolved_at,
                    },
                )
                for member_id in cluster_ids
                if member_id != canonical_id
            ]
        )

    async def search_similar_entities(
        self,
        query_embedding: list[float],
        top_k: int = 10,
        threshold: float = 0.75,
    ) -> list[dict[str, Any]]:
        scored: list[tuple[float, dict[str, Any]]] = []
        for props in await self._find_nodes("Entity"):
            score = cosine_score(query_embedding, props.get("embedding") or [])
            if score is not None:
                scored.append((score, props))
        scored.sort(key=lambda item: item[0], reverse=True)
        return [
            {
                "entity_id": props["entity_id"],
                "name": props.get("name"),
                "entity_type": props.get("entity_type"),
                "score": score,
            }
            for score, props in scored[:top_k]
            if score >= threshold
        ]

    async def search_similar_events(
        self,
        query_embedding: list[float],
        *,
        session_id: str | None = None,
        top_k: int = 10,
        threshold: float = 0.0,
    ) -> list[tuple[str, float]]:
        """Event ids nearest ``query_embedding``, best first, scored (1 + cosine) / 2.

        With ``session_id`` only that session's events are read.
        """
        where = {"session_id": session_id} if session_id is not None else None
        scored: list[tuple[str, float]] = []
        for props in await self._find_nodes("Event", where):
            score = cosine_score(query_embedding, props.get("embedding") or [])
            event_id = props.get("event_id")
            if score is not None and score >= threshold and isinstance(event_id, str):
                scored.append((event_id, score))
        scored.sort(key=lambda item: (-item[1], item[0]))
        return scored[:top_k]

    # ------------------------------------------------------------------
    # PackGraph: generic operations for ontology packs (ADR-0018)
    # ------------------------------------------------------------------

    async def ensure_pack_schema(
        self, registry: OntologyRegistry, embedding_dimensions: int
    ) -> None:
        """Nothing to create: nodes and edges are stored by label and key."""

    @staticmethod
    def _ref_key(ref: NodeRef) -> NodeKey:
        return (ref.label, ref.key)

    async def _merge_nodes(
        self, items: list[tuple[NodeKey, dict[str, Any], dict[str, Any]]]
    ) -> None:
        """MERGE nodes, applying ``defaults`` only to the ones created.

        Reads, then writes; a backend with concurrent writers (Spanner)
        overrides this to do both in one transaction.
        """
        existing = await self._get_nodes([key for key, _u, _d in items])
        created: set[NodeKey] = set()
        merged: list[tuple[NodeKey, dict[str, Any]]] = []
        for key, updates, defaults in items:
            if key not in existing and key not in created:
                updates = {**defaults, **updates}
                created.add(key)
            merged.append((key, updates))
        await self._upsert_nodes(merged)

    async def _apply_state_changes(self, changes: list[StateChange]) -> int:
        """Apply transitions in order; Spanner overrides this to do it in one transaction."""
        changed = 0
        for change in changes:
            key = self._ref_key(change.ref)
            props = (await self._get_nodes([key])).get(key)
            if not state_change_applies(props, change):
                continue
            await self._upsert_nodes(
                [(key, {"status": change.to_state, "status_changed_at": change.changed_at})]
            )
            changed += 1
        return changed

    async def apply_ordered_mutations(
        self,
        nodes: list[NodeWrite],
        states: list[StateChange],
        edges: list[EdgeWrite],
        *,
        reinterpret: bool = False,
    ) -> dict[str, int]:
        raise InvalidRequestError("Backend lacks atomic declared-order writes")

    async def upsert_nodes(self, writes: list[NodeWrite]) -> None:
        validate_node_removals(writes)
        if not writes:
            return
        items = []
        for write in writes:
            updates = stored_values(write.properties)
            updates.update(dict.fromkeys(write.remove_properties))
            updates[write.ref.key_property] = write.ref.key
            defaults = stored_values(write.defaults)
            if write.placeholder:
                defaults.update(updates)
                updates = {write.ref.key_property: write.ref.key}
            items.append((self._ref_key(write.ref), updates, defaults))
        await self._merge_nodes(items)

    async def upsert_edges(self, writes: list[EdgeWrite]) -> int:
        """Writes whose endpoints both exist; each write counts, repeated or not."""
        validate_edge_removals(writes)
        if not writes:
            return 0
        ends = {self._ref_key(w.source) for w in writes} | {self._ref_key(w.target) for w in writes}
        existing = await self._get_nodes(list(ends))
        items = [
            (
                (self._ref_key(w.source), w.edge_type, self._ref_key(w.target)),
                {**stored_values(w.properties), **dict.fromkeys(w.remove_properties)},
            )
            for w in writes
            if self._ref_key(w.source) in existing and self._ref_key(w.target) in existing
        ]
        written = len(items)
        create_only = {
            key
            for w in writes
            if w.create_only
            for key in [(self._ref_key(w.source), w.edge_type, self._ref_key(w.target))]
        }
        if create_only:
            sources = sorted({key[0] for key in create_only})
            present = {key for key, _props in await self._edges(sources=sources)}
            items = [item for item in items if not (item[0] in create_only and item[0] in present)]
        if items:
            await self._upsert_edges(items)
        return written

    async def change_states(self, changes: list[StateChange]) -> int:
        return await self._apply_state_changes(changes) if changes else 0

    async def get_nodes(self, refs: list[NodeRef]) -> dict[NodeRef, dict[str, Any]]:
        found = await self._get_nodes([self._ref_key(r) for r in refs])
        return {ref: dict(found[key]) for ref in refs if (key := self._ref_key(ref)) in found}

    async def find_nodes(
        self, label: str, equals: dict[str, Any], limit: int
    ) -> list[dict[str, Any]]:
        rows = await self._find_nodes(label, stored_values(equals))
        key = key_property(label)
        rows = sorted(rows, key=lambda row: str(row.get(key, "")))
        return [dict(row) for row in rows[:limit]]

    async def find_nodes_matching(
        self, label: str, conditions: list[dict[str, Any]], limit: int
    ) -> list[list[dict[str, Any]]]:
        if not conditions:
            return []
        # One read of the label, filtered per condition
        key = key_property(label)
        stored = [stored_values(condition) for condition in conditions]
        rows = sorted(
            await self._find_nodes_any(label, stored), key=lambda row: str(row.get(key, ""))
        )
        answers = []
        for wanted in stored:
            matched = [row for row in rows if all(row.get(k) == v for k, v in wanted.items())]
            answers.append([dict(row) for row in matched[:limit]])
        return answers

    async def find_latest(
        self, label: str, equals: dict[str, Any], order_by: str, not_after: str | None
    ) -> dict[str, Any] | None:
        key = key_property(label)
        candidates: list[dict[str, Any]] = [
            row
            for row in await self._find_nodes(label, stored_values(equals))
            if row.get(order_by) is not None
            and (not_after is None or str(row[order_by]) <= not_after)
        ]
        if not candidates:
            return None
        latest = max(candidates, key=lambda row: (str(row[order_by]), str(row.get(key, ""))))
        return dict(latest)

    async def search_nodes(
        self, label: str, fields: list[str], terms: list[str], limit: int
    ) -> list[tuple[dict[str, Any], int]]:
        if not terms or not fields or limit <= 0:
            return []
        rows = [props for _label, props in await self._search_rows({label: fields}, terms)]
        return score_node_matches(label, rows, fields, terms, limit)

    async def neighbors(
        self,
        refs: list[NodeRef],
        edge_types: list[str] | None,
        direction: Direction,
        limit: int,
    ) -> list[dict[str, Any]]:
        keys = [self._ref_key(r) for r in refs]
        if not keys:
            return []
        rows: list[EdgeRow] = []
        if limit <= 0:
            return []
        if direction in ("out", "both"):
            rows += await self._neighbor_edges(keys, edge_types, "out", limit)
        if direction in ("in", "both"):
            rows += await self._neighbor_edges(keys, edge_types, "in", limit)
        wanted = set(keys)
        seen: set[EdgeKey] = set()
        picked: list[tuple[EdgeKey, dict[str, Any], NodeKey]] = []
        for edge_key, props in rows:
            source, edge_type, target = edge_key
            if edge_key in seen or (edge_types is not None and edge_type not in edge_types):
                continue
            seen.add(edge_key)
            other = target if source in wanted and direction != "in" else source
            picked.append((edge_key, props, other))
        picked.sort(key=lambda item: (item[0][1], item[0][0], item[0][2]))
        picked = picked[:limit]
        others = await self._get_nodes(list({other for _e, _p, other in picked}))
        return [
            {
                "edge_type": edge_key[1],
                "properties": dict(props),
                "source_label": edge_key[0][0],
                "source_key": edge_key[0][1],
                "target_label": edge_key[2][0],
                "target_key": edge_key[2][1],
                "node_label": other[0],
                "node": dict(others.get(other, {})),
            }
            for edge_key, props, other in picked
        ]

    async def newest_neighbors(
        self,
        refs: list[NodeRef],
        edge_type: str,
        direction: Literal["out", "in"],
        neighbor_label: str,
        order_by: str,
        scan_limit: int,
    ) -> list[dict[str, Any]]:
        nodes = sorted({self._ref_key(ref) for ref in refs})
        newest = await self._newest_neighbors(
            nodes, edge_type, direction, neighbor_label, order_by, scan_limit
        )
        rows = []
        for node in nodes:
            if node not in newest:
                continue
            chosen, complete = newest[node]
            if chosen is None:
                source, target = (node, None) if direction == "out" else (None, node)
                properties: dict[str, Any] = {}
                neighbor = None
            else:
                ((source, _edge_type, target), properties), neighbor = chosen
            rows.append(
                {
                    "edge_type": edge_type,
                    "properties": properties,
                    "source_label": source[0] if source else neighbor_label,
                    "source_key": source[1] if source else None,
                    "target_label": target[0] if target else neighbor_label,
                    "target_key": target[1] if target else None,
                    "node_label": neighbor_label,
                    "node": neighbor,
                    "complete": complete,
                }
            )
        return rows

    # ------------------------------------------------------------------
    # GraphStore: schema, health, lifecycle (backends override as needed)
    # ------------------------------------------------------------------

    async def ensure_constraints(self) -> None:
        """Uniqueness is structural: nodes are keyed by label and id."""

    async def ensure_vector_indexes(self) -> None:
        """Nothing to create by default."""

    async def health_ping(self) -> bool:
        return True

    async def close(self) -> None:
        """Nothing to release by default."""

    # ------------------------------------------------------------------
    # GraphStore: deprecated query methods (ADR-0019 C3)
    # ------------------------------------------------------------------

    def _retrieval(self) -> RetrievalEngine:
        if self._engine is None:
            from context_graph.adapters.search import GraphVectorIndex
            from context_graph.retrieval.engine import RetrievalEngine
            from context_graph.settings import DecaySettings

            self._engine = RetrievalEngine(
                self._reads,
                decay=self._decay_settings or DecaySettings(),
                vector_index=GraphVectorIndex(self),
                ppr_settings=self._ppr_settings,
                provenance_source=self._provenance_source,
            )
        return self._engine

    async def get_context(
        self,
        session_id: str,
        max_nodes: int = 100,
        query: str | None = None,
        max_depth: int = 3,
        cursor: str | None = None,
    ) -> AtlasResponse:
        return await self._retrieval().get_context(session_id, max_nodes, query, max_depth, cursor)

    async def get_lineage(
        self, query: LineageQuery, query_text: str | None = None
    ) -> AtlasResponse:
        return await self._retrieval().get_lineage(query, query_text)

    async def get_subgraph(self, query: SubgraphQuery) -> AtlasResponse:
        return await self._retrieval().get_subgraph(query)

    # ------------------------------------------------------------------
    # GraphMaintenance
    # ------------------------------------------------------------------

    async def _session_event_counts(self) -> dict[str, int]:
        """Number of Event nodes per session id.

        The default reads every Event with all its properties. A backend that
        can count on its side should override this (#253).
        """
        return Counter(
            p["session_id"]
            for p in await self._find_nodes("Event")
            if p.get("session_id") is not None
        )

    async def _label_and_type_counts(
        self, labels: tuple[str, ...], edge_types: tuple[str, ...]
    ) -> tuple[dict[str, int], dict[str, int]]:
        """Number of nodes per label and of edges per type, zero when there are none.

        The default reads every one of those nodes and edges to count them. A
        backend that can count on its side should override this (#258).
        """
        node_counts = {label: len(await self._find_nodes(label)) for label in labels}
        edge_counts = {
            edge_type: len(await self._edges(edge_type=edge_type)) for edge_type in edge_types
        }
        return node_counts, edge_counts

    async def _events_before(self, cutoff: str) -> list[dict[str, Any]]:
        """Events whose ``occurred_at`` sorts before ``cutoff``.

        Each carries at least ``event_id``, ``occurred_at``, ``importance_score``
        and ``access_count`` where the event has them. The default reads every
        Event with all its properties; a backend may return only those fields
        of the events that match (#253).
        """
        return [
            p for p in await self._find_nodes("Event") if str(p.get("occurred_at", "")) < cutoff
        ]

    async def _linked_event_scores(self) -> list[tuple[str, int, Any]]:
        """(event id, incoming links, ``importance_score``) of each Event with an incoming link.

        The default reads every Event with all its properties, and every link
        into them. A backend that can count on its side should override this (#253).
        """
        events = await self._find_nodes("Event")
        if not events:
            return []
        in_degree = Counter(
            key[2]
            for key, _props in await self._edges(targets=[("Event", e["event_id"]) for e in events])
        )
        return [
            (props["event_id"], degree, props.get("importance_score"))
            for props in events
            if (degree := in_degree.get(("Event", props["event_id"]), 0)) > 0
        ]

    async def _unlinked_nodes(self, label: str) -> list[NodeKey]:
        """Nodes of ``label`` with no link in either direction.

        The default reads every node of the label with all its properties, and
        every link at them. A backend may find them on its side (#253).
        """
        id_field = LABEL_KEYS[label]
        keys = [(label, p[id_field]) for p in await self._find_nodes(label)]
        connected: set[NodeKey] = set()
        if keys:
            for (source, _type, target), _props in await self._edges(
                sources=keys
            ) + await self._edges(targets=keys):
                connected.update((source, target))
        return [key for key in keys if key not in connected]

    async def get_session_event_counts(self) -> dict[str, int]:
        counts = await self._session_event_counts()
        return dict(sorted(counts.items(), key=lambda item: -item[1]))

    async def get_graph_stats(self) -> dict[str, Any]:
        node_counts, edge_counts = await self._label_and_type_counts(
            STATS_NODE_LABELS, STATS_EDGE_TYPES
        )
        return {
            "nodes": node_counts,
            "edges": edge_counts,
            "total_nodes": sum(node_counts.values()),
            "total_edges": sum(edge_counts.values()),
        }

    async def write_summary_with_edges(
        self,
        summary_id: str,
        scope: str,
        scope_id: str,
        content: str,
        created_at: str,
        event_count: int,
        time_range: list[str],
        event_ids: list[str],
    ) -> None:
        await self._merge_node(
            "Summary",
            summary_id,
            {
                "scope": scope,
                "scope_id": scope_id,
                "content": content,
                "created_at": created_at,
                "event_count": event_count,
                "time_range": time_range,
            },
        )
        if event_ids:
            await self._upsert_edges(
                [
                    (
                        (("Summary", summary_id), "SUMMARIZES", ("Event", event_id)),
                        {"created_at": created_at},
                    )
                    for event_id in event_ids
                ]
            )

    @staticmethod
    def _cutoff_iso(hours: int) -> str:
        return (datetime.now(UTC) - timedelta(hours=hours)).isoformat()

    async def _similar_edges_for_pruning(
        self, min_score: float, max_age_hours: int
    ) -> list[EdgeKey]:
        cutoff = self._cutoff_iso(max_age_hours)
        rows = await self._edges(edge_type="SIMILAR_TO")
        low = [
            (key, props)
            for key, props in rows
            if key[0][0] == "Event"
            and key[2][0] == "Event"
            and props.get("similarity_score") is not None
            and props["similarity_score"] < min_score
        ]
        sources = await self._get_nodes([key[0] for key, _props in low])
        doomed = [
            key
            for key, _props in low
            if key[0] in sources and str(sources[key[0]].get("occurred_at", "")) < cutoff
        ]
        return doomed

    async def count_edges_by_type_and_age(self, min_score: float, max_age_hours: int) -> int:
        return len(await self._similar_edges_for_pruning(min_score, max_age_hours))

    async def delete_edges_by_type_and_age(self, min_score: float, max_age_hours: int) -> int:
        doomed = await self._similar_edges_for_pruning(min_score, max_age_hours)
        if doomed:
            await self._delete_edges(doomed)
        return len(doomed)

    async def delete_cold_events(
        self,
        max_age_hours: int,
        min_importance: int,
        min_access_count: int,
    ) -> int:
        cutoff = self._cutoff_iso(max_age_hours)
        doomed = [
            ("Event", p["event_id"])
            for p in await self._events_before(cutoff)
            if (p.get("importance_score") is None or p["importance_score"] < min_importance)
            and int(p.get("access_count") or 0) < min_access_count
        ]
        return await self._delete_nodes(doomed) if doomed else 0

    async def delete_archive_events(self, event_ids: list[str]) -> int:
        if not event_ids:
            return 0
        return await self._delete_nodes([("Event", event_id) for event_id in event_ids])

    async def get_archive_event_ids(self, max_age_hours: int) -> list[str]:
        cutoff = self._cutoff_iso(max_age_hours)
        return [p["event_id"] for p in await self._events_before(cutoff)]

    async def delete_orphan_nodes(self, batch_size: int = 500) -> tuple[dict[str, int], list[str]]:
        counts: dict[str, int] = {}
        deleted_entity_ids: list[str] = []
        for label in ORPHAN_LABELS:
            orphans = await self._unlinked_nodes(label)
            counts[label] = await self._delete_nodes(orphans) if orphans else 0
            if label == "Entity":
                deleted_entity_ids = [key[1] for key in orphans]
        return counts, deleted_entity_ids

    async def update_importance_from_centrality(self) -> int:
        linked = await self._linked_event_scores()
        updates = []
        for event_id, degree, importance_score in linked:
            if degree >= 10:
                value = 10
            elif degree >= 5:
                value = 8
            elif degree >= 3:
                value = 6
            else:
                value = importance_score or 5
            # An event that already holds this exact value is not written again:
            # the write would rewrite the whole node to store what is there.
            if type(importance_score) is int and importance_score == value:
                continue
            updates.append((("Event", event_id), {"importance_score": value}))
        if updates:
            await self._upsert_nodes(updates)
        return len(linked)

    async def run_session_query(self, cypher: str, params: dict[str, Any]) -> list[dict[str, Any]]:
        """Not supported: query text never crosses a port (ADR-0019 C6)."""
        msg = "run_session_query is not supported by this backend; use a named operation"
        raise InvalidRequestError(msg)

    async def session_agent_id(self, session_id: str) -> str | None:
        events = await self._find_nodes("Event", {"session_id": session_id})
        if not events:
            return None
        agent_id: str | None = events[0].get("agent_id")
        return agent_id

    async def _session_in_time_order(self, session_id: str) -> list[dict[str, Any]]:
        events = await self._find_nodes("Event", {"session_id": session_id})
        return sorted(events, key=lambda p: str(p.get("occurred_at", "")))

    async def session_events(self, session_id: str, limit: int) -> list[dict[str, Any]]:
        return [dict(p) for p in (await self._session_in_time_order(session_id))[:limit]]

    async def session_event_timeline(self, session_id: str) -> list[dict[str, Any]]:
        fields = ("event_id", "event_type", "occurred_at", "tool_name", "status")
        return [
            {name: p.get(name) for name in fields}
            for p in await self._session_in_time_order(session_id)
        ]

    async def events_for_pruning(self, limit: int) -> list[dict[str, Any]]:
        ordered = sorted(
            await self._find_nodes("Event"), key=lambda p: str(p.get("occurred_at", ""))
        )
        return [
            {
                "event_id": p.get("event_id"),
                "occurred_at": p.get("occurred_at"),
                "importance_score": p.get("importance_score"),
                "access_count": int(p.get("access_count") or 0),
                "similarity_score": p.get("similarity_score"),
            }
            for p in ordered[:limit]
        ]

    async def delete_all(self, *, confirm: bool = False) -> None:
        if not confirm:
            msg = "delete_all requires confirm=True"
            raise InvalidRequestError(msg)
        await self._clear()
        log.warning("graph_deleted_all")

    # ------------------------------------------------------------------
    # UserStore (ADR-0012), mirroring adapters/neo4j/user_queries.py
    # ------------------------------------------------------------------

    async def _user_targets(self, user_id: str, edge_type: str) -> list[dict[str, Any]]:
        rows = await self._edges(sources=[("Entity", user_id)], edge_type=edge_type)
        targets = await self._get_nodes([key[2] for key, _props in rows])
        return [targets[key[2]] for key, _props in rows if key[2] in targets]

    async def _ensure_user_entity(self, user_entity_id: str, now: str) -> None:
        if await self._node(("Entity", user_entity_id)) is not None:
            return
        await self._merge_node(
            "Entity",
            user_entity_id,
            {
                "entity_type": "user",
                "name": user_entity_id,
                "first_seen": now,
                "last_seen": now,
                "mention_count": 1,
            },
        )

    async def _merge_target_entity(
        self, entity_id: str, name: str, entity_type: str, now: str
    ) -> None:
        if await self._node(("Entity", entity_id)) is not None:
            await self._merge_node("Entity", entity_id, {"last_seen": now})
            return
        await self._merge_node(
            "Entity",
            entity_id,
            {
                "name": name,
                "entity_type": entity_type,
                "first_seen": now,
                "last_seen": now,
                "mention_count": 1,
            },
        )

    async def get_user_profile(self, user_id: str) -> dict[str, Any] | None:
        profiles = await self._user_targets(user_id, "HAS_PROFILE")
        return dict(profiles[0]) if profiles else None

    async def get_user_preferences(
        self, user_id: str, active_only: bool = True
    ) -> list[dict[str, Any]]:
        preferences = [
            p
            for p in await self._user_targets(user_id, "HAS_PREFERENCE")
            if not active_only or p.get("superseded_by") is None
        ]
        return [dict(p) for p in newest_first(preferences, "last_confirmed_at")]

    async def get_user_skills(self, user_id: str) -> list[dict[str, Any]]:
        skills = await self._user_targets(user_id, "HAS_SKILL")
        return [dict(s) for s in sorted(skills, key=lambda s: str(s.get("name", "")))]

    async def get_user_patterns(self, user_id: str) -> list[dict[str, Any]]:
        patterns = await self._user_targets(user_id, "EXHIBITS_PATTERN")
        return [dict(p) for p in newest_first(patterns, "last_confirmed_at")]

    async def _interests(self, user_id: str) -> list[dict[str, Any]]:
        rows = await self._edges(sources=[("Entity", user_id)], edge_type="INTERESTED_IN")
        targets = await self._get_nodes([key[2] for key, _props in rows])
        return [
            {
                "entity_id": targets[key[2]].get("entity_id"),
                "name": targets[key[2]].get("name"),
                "entity_type": targets[key[2]].get("entity_type"),
                "weight": props.get("weight"),
                "source": props.get("source"),
            }
            for key, props in rows
            if key[2] in targets
        ]

    async def get_user_interests(self, user_id: str) -> list[dict[str, Any]]:
        return sorted(
            await self._interests(user_id), key=lambda r: r.get("weight") or 0, reverse=True
        )

    async def write_user_profile(self, profile_data: dict[str, Any]) -> None:
        now = iso_now()
        user_id = profile_data.get("user_id", "")
        profile_id = profile_data.get("profile_id", f"profile:{user_id}")
        display_name = profile_data.get("display_name")
        if await self._node(("Entity", user_id)) is not None:
            await self._merge_node("Entity", user_id, {"last_seen": now})
        else:
            await self._merge_node(
                "Entity",
                user_id,
                {
                    "name": display_name,
                    "entity_type": "user",
                    "first_seen": now,
                    "last_seen": now,
                    "mention_count": 1,
                },
            )
        existing = await self._node(("UserProfile", profile_id)) or {}
        await self._merge_node(
            "UserProfile",
            profile_id,
            {
                "user_id": user_id,
                "display_name": display_name,
                "timezone": profile_data.get("timezone"),
                "language": profile_data.get("language"),
                "communication_style": profile_data.get("communication_style"),
                "technical_level": profile_data.get("technical_level"),
                "created_at": existing.get("created_at", now),
                "updated_at": now,
            },
        )
        await self._merge_edge(("Entity", user_id), "HAS_PROFILE", ("UserProfile", profile_id), {})

    @staticmethod
    def _derivation(event_id: str, derivation_info: dict[str, Any], now: str) -> dict[str, Any]:
        """Properties of the DERIVED_FROM link to one event."""
        turn_indexes = derivation_info.get("turn_index_by_event") or {}
        return {
            "method": derivation_info.get("method", "llm_extraction"),
            "session_id": derivation_info.get("session_id", ""),
            "extracted_at": now,
            "model_id": derivation_info.get("model_id"),
            "prompt_version": derivation_info.get("prompt_version"),
            "evidence_quote": derivation_info.get("evidence_quote"),
            "source_turn_index": turn_indexes.get(
                event_id, derivation_info.get("source_turn_index")
            ),
        }

    async def write_preference_with_edges(
        self,
        user_entity_id: str,
        preference_data: dict[str, Any],
        source_event_ids: list[str],
        derivation_info: dict[str, Any],
    ) -> None:
        preference_id = preference_data.get("preference_id") or preference_identity(
            user_entity_id, preference_data
        )
        preference = ("Preference", preference_id)
        links: list[EdgeKey] = [(("Entity", user_entity_id), "HAS_PREFERENCE", preference)]
        if about := preference_data.get("about_entity"):
            links.append((preference, "ABOUT", ("Entity", f"entity:{about}")))

        def merge(
            stored: dict[str, Any], _links: EdgeProps, seen: Observation
        ) -> tuple[dict[str, Any], EdgeProps]:
            properties = merged_preference(
                stored, preference_data, observed_at=seen.at, added=seen.added
            )
            return properties, {key: {} for key in links}

        await self._write_memory(
            user_entity_id, preference, links, source_event_ids, derivation_info, merge, about
        )

    async def write_skill_with_edges(
        self,
        user_entity_id: str,
        skill_data: dict[str, Any],
        source_event_ids: list[str],
        derivation_info: dict[str, Any],
    ) -> None:
        skill_id = skill_data.get("skill_id") or skill_identity(user_entity_id, skill_data)
        skill = ("Skill", skill_id)
        held: EdgeKey = (("Entity", user_entity_id), "HAS_SKILL", skill)

        def merge(
            stored: dict[str, Any], links: EdgeProps, seen: Observation
        ) -> tuple[dict[str, Any], EdgeProps]:
            properties = {
                "name": skill_data.get("name", ""),
                "category": skill_data.get("category", "domain_knowledge"),
                "description": skill_data.get("description"),
                "created_at": stored.get("created_at", seen.now),
            }
            assessment = merged_skill_assessment(
                links.get(held, {}), skill_data, observed_at=seen.at, now=seen.now, added=seen.added
            )
            return properties, {held: assessment}

        await self._write_memory(
            user_entity_id, skill, [held], source_event_ids, derivation_info, merge
        )

    async def _write_memory(
        self,
        owner: str,
        memory: NodeKey,
        links: list[EdgeKey],
        source_event_ids: list[str],
        derivation_info: dict[str, Any],
        merge: Callable[
            [dict[str, Any], EdgeProps, Observation],
            tuple[dict[str, Any], EdgeProps],
        ],
        about: str | None = None,
    ) -> None:
        """Write one memory, its owner, links and evidence as one step.

        Counting and linking together means a retry never counts evidence twice.
        """
        now = iso_now()
        user, target = ("Entity", owner), ("Entity", f"entity:{about}")
        event_ids = list(dict.fromkeys(source_event_ids))
        together, later = (
            event_ids[:EVIDENCE_LINKS_PER_STEP],
            event_ids[EVIDENCE_LINKS_PER_STEP:],
        )
        evidence: dict[EdgeKey, str] = {
            (memory, "DERIVED_FROM", ("Event", event_id)): event_id for event_id in together
        }

        def new_entity(name: str, entity_type: str) -> dict[str, Any]:
            return {
                "name": name,
                "entity_type": entity_type,
                "first_seen": now,
                "last_seen": now,
                "mention_count": 1,
            }

        def change(
            nodes: NodeProps, edges: EdgeProps, present: set[NodeKey]
        ) -> tuple[NodeProps, EdgeProps]:
            seen = Observation(
                at=derivation_info.get("observed_at") or now,
                now=now,
                added=new_observations(
                    together,
                    linked={event_id for key, event_id in evidence.items() if key in edges},
                    present={event_id for _label, event_id in present},
                    derivation=derivation_info,
                ),
            )
            properties, link_updates = merge(nodes.get(memory, {}), edges, seen)
            node_updates = {memory: properties}
            if user not in nodes:
                node_updates[user] = new_entity(owner, "user")
            if about:
                node_updates[target] = (
                    {"last_seen": now} if target in nodes else new_entity(about, "concept")
                )
            for key, event_id in evidence.items():
                link_updates[key] = self._derivation(event_id, derivation_info, now)
            return node_updates, link_updates

        await self._change_graph(
            [user, memory, *([target] if about else [])],
            [*links, *evidence],
            [("Event", event_id) for event_id in together],
            change,
        )
        if later:
            await self._upsert_edges(
                [
                    (
                        (memory, "DERIVED_FROM", ("Event", event_id)),
                        self._derivation(event_id, derivation_info, now),
                    )
                    for event_id in later
                ]
            )

    async def write_interest_edge(
        self,
        user_entity_id: str,
        entity_name: str,
        entity_type: str,
        weight: float,
        source: str,
    ) -> None:
        now = iso_now()
        await self._ensure_user_entity(user_entity_id, now)
        target_id = f"entity:{entity_name}"
        await self._merge_target_entity(target_id, entity_name, entity_type, now)
        await self._merge_edge(
            ("Entity", user_entity_id),
            "INTERESTED_IN",
            ("Entity", target_id),
            {"weight": weight, "source": source, "updated_at": now},
        )

    async def write_derived_from_edge(
        self,
        source_node_id: str,
        source_id_field: str,
        event_id: str,
        method: str,
        session_id: str,
    ) -> None:
        if source_id_field not in DERIVED_FROM_SOURCES:
            msg = (
                f"Unknown source_id_field: {source_id_field!r}. "
                f"Allowed: {sorted(DERIVED_FROM_SOURCES)}"
            )
            raise ValueError(msg)
        await self._merge_edge(
            (DERIVED_FROM_SOURCES[source_id_field], source_node_id),
            "DERIVED_FROM",
            ("Event", event_id),
            self._derivation(event_id, {"method": method, "session_id": session_id}, iso_now()),
        )

    async def set_preference_superseded(self, preference_id: str, superseded_by: str) -> None:
        await self._update_existing(("Preference", preference_id), {"superseded_by": superseded_by})

    async def delete_user_data(self, user_id: str) -> int:
        user = ("Entity", user_id)
        if await self._node(user) is None:
            return 0
        owned: list[NodeKey] = []
        for edge_type in ("HAS_PROFILE", "HAS_PREFERENCE", "EXHIBITS_PATTERN"):
            owned.extend(
                key[2] for key, _props in await self._edges(sources=[user], edge_type=edge_type)
            )
        # A skill's evidence links quote the user: delete skills nobody else has
        skills = [key[2] for key, _p in await self._edges(sources=[user], edge_type="HAS_SKILL")]
        if skills:
            holders = await self._edges(targets=skills, edge_type="HAS_SKILL")
            shared = {key[2] for key, _props in holders if key[0] != user}
            owned.extend(skill for skill in skills if skill not in shared)
        if owned:
            await self._delete_nodes(owned)
        dropped: list[EdgeKey] = []
        for edge_type in ("HAS_SKILL", "INTERESTED_IN", "SAME_AS"):
            dropped.extend(
                key for key, _p in await self._edges(sources=[user], edge_type=edge_type)
            )
        dropped.extend(key for key, _p in await self._edges(targets=[user], edge_type="SAME_AS"))
        if dropped:
            await self._delete_edges(dropped)
        await self._merge_node("Entity", user_id, {"name": "REDACTED", "entity_type": "user"})
        return 1

    async def export_user_data(self, user_id: str) -> dict[str, Any]:
        user = ("Entity", user_id)
        profiles = await self._user_targets(user_id, "HAS_PROFILE")
        provenance: list[dict[str, Any]] = []
        for edge_type, source_label in (
            ("HAS_PREFERENCE", "Preference"),
            ("HAS_SKILL", "Skill"),
        ):
            sources = [key[2] for key, _p in await self._edges(sources=[user], edge_type=edge_type)]
            if not sources:
                continue
            for (source, _type, target), props in await self._edges(
                sources=sources, edge_type="DERIVED_FROM"
            ):
                provenance.append(
                    {
                        "source_id": source[1],
                        "source_type": source_label,
                        "event_id": target[1],
                        "method": props.get("method"),
                        "session_id": props.get("session_id"),
                        "extracted_at": props.get("extracted_at"),
                    }
                )
        return {
            "user_id": user_id,
            "profile": dict(profiles[0]) if profiles else None,
            "preferences": [dict(p) for p in await self._user_targets(user_id, "HAS_PREFERENCE")],
            "skills": [dict(s) for s in await self._user_targets(user_id, "HAS_SKILL")],
            "patterns": [dict(p) for p in await self._user_targets(user_id, "EXHIBITS_PATTERN")],
            "interests": await self._interests(user_id),
            "provenance_chains": provenance,
        }


class GraphOperationReads:
    """``GraphReads`` built on a ``GraphOperations`` backend's primitives."""

    def __init__(self, ops: GraphOperations) -> None:
        self._ops = ops

    async def _session_events(self, session_id: str | None) -> list[dict[str, Any]]:
        if session_id is None:
            # Every event belongs to a session. Without one, the lookup would
            # read every event of the tenant and keep none of them.
            return []
        return await self._ops._find_nodes("Event", {"session_id": session_id})

    @bounded_by_timeout_s
    async def seed_events(
        self,
        strategy: str,
        session_id: str | None,
        limit: int,
        *,
        timeout_s: float | None = None,
    ) -> list[dict[str, Any]]:
        ops = self._ops
        events = await self._session_events(session_id)
        keys = [("Event", p["event_id"]) for p in events]

        def ranked(rows: list[tuple[float, dict[str, Any]]]) -> list[dict[str, Any]]:
            by_time = sorted(rows, key=lambda r: str(r[1].get("occurred_at", "")), reverse=True)
            ordered = sorted(by_time, key=lambda r: r[0], reverse=True)
            return [dict(props) for _score, props in ordered[:limit]]

        if strategy == "causal_roots":
            caused = (
                Counter(
                    key[2]
                    for key, _p in await ops._edges(targets=keys, edge_type="CAUSED_BY")
                    if key[0][0] == key[2][0] == "Event"
                )
                if keys
                else Counter()
            )
            return ranked(
                [
                    (float(caused[("Event", p["event_id"])]), p)
                    for p in events
                    if caused[("Event", p["event_id"])]
                ]
            )
        if strategy == "entity_hubs":
            refs = (
                Counter(
                    key[0]
                    for key, _p in await ops._edges(sources=keys, edge_type="REFERENCES")
                    if key[2][0] == "Entity"
                )
                if keys
                else Counter()
            )
            return ranked(
                [
                    (float(refs[("Event", p["event_id"])]), p)
                    for p in events
                    if refs[("Event", p["event_id"])]
                ]
            )
        if strategy == "temporal_anchors":
            anchored = [p for p in events if p.get("importance_score") is not None]
            by_time = sorted(anchored, key=lambda p: str(p.get("occurred_at", "")))
            ordered = sorted(by_time, key=lambda p: p["importance_score"], reverse=True)
            return [dict(p) for p in ordered[:limit]]
        if strategy == "user_profile":
            references = await ops._edges(sources=keys, edge_type="REFERENCES") if keys else []
            entities = sorted({key[2] for key, _p in references})
            profiled: set[NodeKey] = set()
            if entities:
                for edge_type in ("HAS_PROFILE", "HAS_PREFERENCE"):
                    profiled.update(
                        key[0]
                        for key, _p in await ops._edges(sources=entities, edge_type=edge_type)
                    )
            linked = Counter(key[0] for key, _p in references if key[2] in profiled)
            return ranked(
                [
                    (float(linked[("Event", p["event_id"])]), p)
                    for p in events
                    if linked[("Event", p["event_id"])]
                ]
            )
        if strategy == "similar_cluster":
            similar: Counter[NodeKey] = Counter()
            if keys:
                for key, _p in await ops._edges(sources=keys, edge_type="SIMILAR_TO"):
                    if key[2][0] == "Event":
                        similar[key[0]] += 1
                for key, _p in await ops._edges(targets=keys, edge_type="SIMILAR_TO"):
                    if key[0][0] == "Event":
                        similar[key[2]] += 1
            return ranked([(float(similar[("Event", p["event_id"])]), p) for p in events])
        if strategy == "workflow_pattern":
            matching = [
                p for p in events if str(p.get("event_type", "")).startswith(("tool.", "workflow."))
            ]
            ordered = sorted(matching, key=lambda p: str(p.get("occurred_at", "")))
            return [dict(p) for p in ordered[:limit]]
        # "general" and unknown strategies: most recent events
        return [dict(p) for p in newest_first(events)[:limit]]

    @bounded_by_timeout_s
    async def get_event_nodes(
        self, event_ids: list[str], *, timeout_s: float | None = None
    ) -> list[dict[str, Any]]:
        nodes = await self._ops._get_nodes([("Event", eid) for eid in event_ids])
        return [dict(nodes[("Event", eid)]) for eid in event_ids if ("Event", eid) in nodes]

    @bounded_by_timeout_s
    async def cross_session_entity_events(
        self, session_id: str | None, limit: int, *, timeout_s: float | None = None
    ) -> list[dict[str, Any]]:
        ops = self._ops
        keys = [("Event", p["event_id"]) for p in await self._session_events(session_id)]
        if not keys:
            return []
        entities: list[NodeKey] = []
        for key, _p in await ops._edges(sources=keys, edge_type="REFERENCES"):
            if key[2][0] == "Entity" and key[2] not in entities:
                entities.append(key[2])
        if not entities:
            return []
        rows = await ops._newest_references(entities, limit, events_outside_session=session_id)
        return [dict(source) for _key, _props, source in rows]

    @bounded_by_timeout_s
    async def event_neighbors(
        self, event_ids: list[str], neighbor_limit: int, *, timeout_s: float | None = None
    ) -> list[dict[str, Any]]:
        ops = self._ops
        seeds = [("Event", eid) for eid in event_ids]
        existing = await ops._get_nodes(seeds)
        outgoing = await ops._edges(sources=[s for s in seeds if s in existing]) if existing else []
        # GraphReads exposes Event/Entity/Summary identities only. Domain
        # artifacts are served through PackGraph, not this event-only port.
        outgoing = [row for row in outgoing if row[0][2][0] in {"Event", "Entity", "Summary"}]
        targets = await ops._get_nodes(sorted({key[2] for key, _p in outgoing}))
        by_seed: dict[NodeKey, list[tuple[EdgeKey, dict[str, Any]]]] = {}
        for key, props in outgoing:
            by_seed.setdefault(key[0], []).append((key, props))
        rows: list[dict[str, Any]] = []
        for seed in seeds:
            if seed not in existing:
                continue
            edges = by_seed.get(seed, [])
            if not edges:
                rows.append(dict.fromkeys(NEIGHBOR_ROW_KEYS) | {"seed_event_id": seed[1]})
            for (_src, edge_type, target), props in edges:
                target_props = targets.get(target, {})
                rows.append(
                    {
                        "seed_event_id": seed[1],
                        "rel_type": edge_type,
                        "rel_props": dict(props),
                        "neighbor_labels": [target[0]],
                        "neighbor_props": dict(target_props),
                        "neighbor_event_id": target_props.get("event_id"),
                        "neighbor_entity_id": target_props.get("entity_id"),
                        "neighbor_summary_id": target_props.get("summary_id"),
                    }
                )
        return rows[:neighbor_limit]

    @bounded_by_timeout_s
    async def session_events_page(
        self,
        session_id: str,
        limit: int,
        *,
        after: tuple[str, str] | None = None,
        timeout_s: float | None = None,
    ) -> list[dict[str, Any]]:
        events = await self._session_events(session_id)
        if after is None:
            return [dict(p) for p in newest_first(events)[:limit]]
        cursor_ts, cursor_id = after
        later = [
            p
            for p in events
            if str(p.get("occurred_at", "")) > cursor_ts
            or (str(p.get("occurred_at", "")) == cursor_ts and p["event_id"] > cursor_id)
        ]
        ordered = sorted(later, key=lambda p: str(p.get("occurred_at", "")))
        return [dict(p) for p in ordered[:limit]]

    @bounded_by_timeout_s
    async def session_edges(
        self, session_id: str, event_ids: list[str], *, timeout_s: float | None = None
    ) -> list[dict[str, Any]]:
        ops = self._ops
        keys = [("Event", eid) for eid in event_ids]
        if not keys:
            return []
        nodes = await ops._get_nodes(keys)
        rows = []
        for (source, edge_type, target), props in await ops._edges(sources=keys, targets=keys):
            if source not in nodes or target not in nodes:
                continue
            if (
                nodes[source].get("session_id") != session_id
                or nodes[target].get("session_id") != session_id
            ):
                continue
            rows.append(
                {
                    "source": source[1],
                    "target": target[1],
                    "edge_type": edge_type,
                    "props": dict(props),
                }
            )
        return rows

    @bounded_by_timeout_s
    async def lineage_chains(
        self,
        node_id: str,
        max_depth: int,
        max_nodes: int,
        *,
        timeout_s: float | None = None,
    ) -> list[dict[str, Any]]:
        ops = self._ops
        start = ("Event", node_id)
        if await ops._node(start) is None:
            return []
        hop_limit = min(max_depth, LINEAGE_MAX_HOPS)
        chains: list[list[EdgeRow]] = []
        frontier: list[list[EdgeRow]] = [[]]
        # Breadth-first over paths, no repeated edge within a path (TRAIL)
        while frontier and len(chains) < max_nodes:
            tips = sorted({path[-1][0][2] if path else start for path in frontier})
            outgoing = await ops._edges(sources=tips, edge_type="CAUSED_BY")
            by_source: dict[NodeKey, list[EdgeRow]] = {}
            for row in outgoing:
                if row[0][2][0] != "Event":
                    continue
                by_source.setdefault(row[0][0], []).append(row)
            next_frontier: list[list[EdgeRow]] = []
            for path in frontier:
                tip = path[-1][0][2] if path else start
                used = {row[0] for row in path}
                for row in by_source.get(tip, []):
                    if row[0] in used:
                        continue
                    extended = [*path, row]
                    chains.append(extended)
                    if len(extended) < hop_limit:
                        next_frontier.append(extended)
            frontier = next_frontier
        chains = chains[:max_nodes]
        node_keys = {start} | {row[0][2] for chain in chains for row in chain}
        nodes = await ops._get_nodes(sorted(node_keys))
        return [
            {
                "nodes": [dict(nodes.get(start, {}))]
                + [dict(nodes.get(row[0][2], {})) for row in chain],
                "edges": [
                    {
                        "source": row[0][0][1],
                        "target": row[0][2][1],
                        "properties": dict(row[1]),
                    }
                    for row in chain
                ],
            }
            for chain in chains
        ]

    async def record_access(self, event_ids: list[str], accessed_at: str) -> None:
        if event_ids:
            await self._ops._add_event_reads(Counter(event_ids), accessed_at)
