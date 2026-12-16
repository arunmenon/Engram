"""Graph operations for ontology packs (ADR-0018 decision 7).

Pack projection, pack retrieval and query plugins use only these
operations, never backend query text. They are written to the stricter of
Neo4j and Spanner Graph semantics: one label per node, an edge is
identified by (source, type, target), upserts are explicit, and edges are
readable in both directions.

A node is addressed by ``NodeRef(label, key, key_property)``: types from
today's schema keep their own unique property (``Event`` by ``event_id``);
types added by packs are identified by ``node_id`` (``<Type>:<key>``).

Labels, edge types and property names must already be validated against
the ontology registry, whose names have a fixed shape.

Source: ADR-0018
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Literal, Protocol, runtime_checkable

from context_graph.ports.relationship_recovery import RelationshipRecoveryStore

if TYPE_CHECKING:
    from context_graph.domain.ontology import OntologyRegistry

Direction = Literal["out", "in", "both"]


@runtime_checkable
class AtomicExtraction(Protocol):
    """Create one event's proposals and provenance together or leave no changes."""

    async def apply_extraction(
        self, nodes: list[NodeWrite], edges: list[EdgeWrite]
    ) -> dict[str, int]: ...


@runtime_checkable
class GroupedLabelSearch(Protocol):
    """Optional backend operation equivalent to calling search_nodes once per label."""

    async def search_node_labels(
        self, fields: dict[str, list[str]], terms: list[str], limit: int
    ) -> dict[str, list[tuple[dict[str, Any], int]]]: ...


@dataclass(frozen=True)
class NodeRef:
    label: str
    key: str
    key_property: str = "node_id"


@dataclass(frozen=True)
class WriteOrder:
    contract: str
    source: str
    value: str
    event_id: str
    source_digest: str
    bundle: str
    ordinal: int = 0
    effect_digest: str = ""


@dataclass(frozen=True)
class NodeWrite:
    """MERGE a node by its key, then set ``properties``.

    ``defaults`` are set only when the node is created (a lifecycle's
    initial state). Properties whose value is None are not written.
    Explicit remove_properties are applied after defaults and sets.
    """

    ref: NodeRef
    properties: dict[str, Any] = field(default_factory=dict)
    defaults: dict[str, Any] = field(default_factory=dict)
    remove_properties: tuple[str, ...] = ()
    order: WriteOrder | None = None
    placeholder: bool = False


@dataclass(frozen=True)
class EdgeWrite:
    """MERGE one edge per (source, type, target), then set ``properties``.

    Nothing is written when either endpoint does not exist. With
    ``create_only``, ``properties`` are set only when the edge is created:
    an existing edge (a link a tool declared, or a person rejected) is left
    as it is. Explicit removals cannot currently be combined with create_only.
    """

    edge_type: str
    source: NodeRef
    target: NodeRef
    properties: dict[str, Any] = field(default_factory=dict)
    create_only: bool = False
    remove_properties: tuple[str, ...] = ()
    order: WriteOrder | None = None
    property_orders: dict[str, WriteOrder] | None = None
    required: bool = False


@dataclass(frozen=True)
class StateChange:
    """Move a node to ``to_state`` (``status``), recording when.

    Applied only when the node exists, is not already in ``to_state`` and,
    if ``only_from`` is given, is in one of those states.
    """

    ref: NodeRef
    to_state: str
    changed_at: str
    only_from: tuple[str, ...] = ()
    order: WriteOrder | None = None


class PackGraph(RelationshipRecoveryStore, Protocol):
    """Generic node, edge and lifecycle operations every graph backend provides."""

    async def apply_ordered_mutations(
        self,
        nodes: list[NodeWrite],
        states: list[StateChange],
        edges: list[EdgeWrite],
        *,
        reinterpret: bool = False,
    ) -> dict[str, int]:
        """Atomically compare per-field clocks and commit protected mutations.

        Conflicts/prerequisite failures leave this unit unchanged. Native
        transactions must include domain records and internal clock rows.
        """
        ...

    async def ensure_pack_schema(
        self, registry: OntologyRegistry, embedding_dimensions: int
    ) -> None:
        """Create what the backend needs for the registry's types (idempotent).

        Neo4j creates key constraints and indexes; schemaless backends do nothing.
        """
        ...

    async def upsert_nodes(self, writes: list[NodeWrite]) -> None:
        """MERGE the nodes and set their properties."""
        ...

    async def upsert_edges(self, writes: list[EdgeWrite]) -> int:
        """MERGE the edges whose endpoints exist; return how many were written."""
        ...

    async def change_states(self, changes: list[StateChange]) -> int:
        """Apply lifecycle transitions; return how many nodes changed state."""
        ...

    async def get_nodes(self, refs: list[NodeRef]) -> dict[NodeRef, dict[str, Any]]:
        """Properties of the nodes that exist."""
        ...

    async def find_nodes(
        self, label: str, equals: dict[str, Any], limit: int
    ) -> list[dict[str, Any]]:
        """Properties of up to ``limit`` nodes of ``label`` whose properties equal ``equals``."""
        ...

    async def find_nodes_matching(
        self, label: str, conditions: list[dict[str, Any]], limit: int
    ) -> list[list[dict[str, Any]]]:
        """For each condition, what ``find_nodes(label, condition, limit)`` returns, in one call.

        Every condition names the same properties. The answer has one list
        per condition, in order.
        """
        ...

    async def find_latest(
        self, label: str, equals: dict[str, Any], order_by: str, not_after: str | None
    ) -> dict[str, Any] | None:
        """The node of ``label`` matching ``equals`` with the greatest ``order_by``.

        Only nodes that have ``order_by`` count, and with ``not_after``
        only those whose value is not after it (values are canonical ISO
        datetimes, compared as text). Ties go to the greatest node key.
        The backend orders and limits, so the answer does not depend on
        how many nodes match.
        """
        ...

    async def search_nodes(
        self, label: str, fields: list[str], terms: list[str], limit: int
    ) -> list[tuple[dict[str, Any], int]]:
        """Nodes of ``label`` where a field contains a term, with the number of terms matched.

        Matching is case-insensitive substring on text fields and on each
        element of list fields; ``terms`` are lowercase. Ordered by terms
        matched (most first), then node key; at most ``limit`` rows.
        """
        ...

    async def neighbors(
        self,
        refs: list[NodeRef],
        edge_types: list[str] | None,
        direction: Direction,
        limit: int,
    ) -> list[dict[str, Any]]:
        """Edges at the given nodes, with the node at the other end.

        Each row: ``edge_type``, ``properties``, ``source_label``,
        ``source_key``, ``target_label``, ``target_key``, ``node_label``
        and ``node`` (the other end's properties). Ordered by edge type,
        then source and target, and at most ``limit`` rows.
        """
        ...

    async def newest_neighbors(
        self,
        refs: list[NodeRef],
        edge_type: str,
        direction: Literal["out", "in"],
        neighbor_label: str,
        order_by: str,
        scan_limit: int,
    ) -> list[dict[str, Any]]:
        """For each node, its linked ``neighbor_label`` node with the greatest ``order_by``.

        Looks at the node's first ``scan_limit`` links of ``edge_type`` to
        ``neighbor_label`` nodes, in neighbour key order; links marked
        rejected and links whose other end is missing are then skipped.
        ``order_by`` values compare as text (a missing or non-text value is
        the empty text); equal values go to the smallest neighbour key.

        One row per node that has such a neighbour, ordered by node: the
        fields of ``neighbors`` plus ``complete``, False when the node has
        more links than were looked at, so a greater value may exist. A node
        with more links than were looked at and no usable neighbour among
        them still gets a row, with ``node`` and the neighbour's key None.
        """
        ...
