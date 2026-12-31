"""Read-only pack selection over the complete Memory/Spanner primitives.

Filter before shared retrieval operations count, rank or limit rows. The
original graph remains available for writes and privacy maintenance; this view
never changes its configuration. Other adapter implementations need their own
pre-limit read scope and are not covered by this adapter.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Literal

from context_graph.adapters.graph_ops import (
    EdgeKey,
    EdgeRow,
    GraphOperations,
    NeighborRange,
    NewestNeighbor,
    NodeKey,
    ReferenceRow,
    far_end,
    score_node_matches,
)

if TYPE_CHECKING:
    from context_graph.domain.pack_bundle import ActiveBundle

# Largest page a neighbour read grows to while skipping hidden edges (the limit, if larger)
NEIGHBOR_PAGE_LIMIT = 1000


@dataclass(frozen=True)
class ReadScope:
    identity: str
    node_types: frozenset[str]
    edges: frozenset[tuple[str, str, str]]
    key_fields: tuple[tuple[str, str], ...]

    @classmethod
    def from_bundle(cls, bundle: ActiveBundle) -> ReadScope:
        registry = bundle.registry
        return cls(
            bundle.identity,
            bundle.node_types,
            frozenset(
                (source, edge, target)
                for edge in registry.edge_types
                for source in registry.node_types
                for target in registry.node_types
                if registry.allows(edge, source, target)
            ),
            tuple((name, node.key_property) for name, node in registry.node_types.items()),
        )

    def key_field(self, label: str) -> str:
        return dict(self.key_fields)[label]


class ComposedReadView(GraphOperations):
    """Shared retrieval algorithms over active, immutable graph vocabulary."""

    def __init__(self, graph: GraphOperations, scope: ReadScope) -> None:
        super().__init__()
        self._graph = graph
        self.scope = scope

    async def _get_nodes(self, keys: list[NodeKey]) -> dict[NodeKey, dict[str, Any]]:
        wanted = {key for key in keys if key[0] in self.scope.node_types}
        if not wanted:
            return {}
        return {
            key: dict(props)
            for key, props in (await self._graph.read_keyed_nodes(sorted(wanted))).items()
            if key in wanted and str(props.get(self.scope.key_field(key[0]), "")) == key[1]
        }

    async def _find_nodes(
        self, label: str, where: dict[str, Any] | None = None
    ) -> list[dict[str, Any]]:
        if label not in self.scope.node_types:
            return []
        field = self.scope.key_field(label)
        rows = await self._graph.read_label_nodes(label, where)
        keys = [(label, str(row[field])) for row in rows if row.get(field) is not None]
        canonical = await self._get_nodes(keys)
        return [
            props
            for props in canonical.values()
            if all(props.get(name) == value for name, value in (where or {}).items())
        ]

    async def _find_nodes_any(
        self, label: str, conditions: list[dict[str, Any]]
    ) -> list[dict[str, Any]]:
        if label not in self.scope.node_types:
            return []
        field = self.scope.key_field(label)
        rows = await self._graph.read_label_nodes_any(label, conditions)
        keys = [
            (label, str(row[field]))
            for row in rows
            if row.get(field) is not None
            and any(
                all(row.get(name) == value for name, value in condition.items())
                for condition in conditions
            )
        ]
        return list((await self._get_nodes(keys)).values())

    async def _search_rows(
        self, fields: dict[str, list[str]], terms: list[str]
    ) -> list[tuple[str, dict[str, Any]]]:
        """Candidates from the graph, each read again through this view's scope.

        Only rows that may hold a term are fetched and re-read by key, so the
        rows that come back follow the matches and not the size of the types.
        """
        searched = {
            label: names
            for label, names in fields.items()
            if names and label in self.scope.node_types
        }
        if not searched or not terms:
            return []
        rows = await self._graph.read_search_rows(searched, terms)
        keys = list(
            dict.fromkeys(
                (label, str(props[self.scope.key_field(label)]))
                for label, props in rows
                if label in searched and props.get(self.scope.key_field(label)) is not None
            )
        )
        if not keys:
            return []
        return [(key[0], props) for key, props in (await self._get_nodes(keys)).items()]

    async def search_node_labels(
        self, fields: dict[str, list[str]], terms: list[str], limit: int
    ) -> dict[str, list[tuple[dict[str, Any], int]]]:
        """``search_nodes`` for several labels: one candidate read, one read by key."""
        grouped: dict[str, list[dict[str, Any]]] = {label: [] for label in fields}
        if terms and limit > 0:
            for label, props in await self._search_rows(fields, terms):
                grouped[label].append(props)
        return {
            label: score_node_matches(label, grouped[label], names, terms, limit)
            if terms and names and limit > 0
            else []
            for label, names in fields.items()
        }

    async def _edges(
        self,
        *,
        sources: list[NodeKey] | None = None,
        targets: list[NodeKey] | None = None,
        edge_type: str | None = None,
    ) -> list[EdgeRow]:
        if sources is not None:
            sources = [key for key in sources if key[0] in self.scope.node_types]
            if not sources:
                return []
        if targets is not None:
            targets = [key for key in targets if key[0] in self.scope.node_types]
            if not targets:
                return []
        if edge_type is not None and not any(edge == edge_type for _, edge, _ in self.scope.edges):
            return []
        rows = await self._graph.read_matching_edges(
            sources=sources, targets=targets, edge_type=edge_type
        )
        source_set = set(sources) if sources is not None else None
        target_set = set(targets) if targets is not None else None
        filtered = [
            (key, dict(props))
            for key, props in rows
            if (key[0][0], key[1], key[2][0]) in self.scope.edges
            and props.get("link_status", "confirmed") != "rejected"
            and (source_set is None or key[0] in source_set)
            and (target_set is None or key[2] in target_set)
            and (edge_type is None or key[1] == edge_type)
        ]
        endpoints = {key[0] for key, _props in filtered} | {key[2] for key, _props in filtered}
        existing = await self._get_nodes(sorted(endpoints))
        return [
            (key, props) for key, props in filtered if key[0] in existing and key[2] in existing
        ]

    async def _newest_references(
        self,
        targets: list[NodeKey],
        limit: int,
        *,
        events_outside_session: str | None = None,
        skip_rejected: bool = False,
    ) -> list[ReferenceRow]:
        """Newest references that are visible in this selection.

        Links from events of other sessions are sorted and cut by the backend,
        with the selection's own conditions applied there: the link type is in
        the selection, the link is not rejected and its event exists. Any other
        request takes the full scoped read.
        """
        if events_outside_session is None or "Event" not in self.scope.node_types:
            return await super()._newest_references(
                targets,
                limit,
                events_outside_session=events_outside_session,
                skip_rejected=skip_rejected,
            )
        visible = [
            key
            for key in await self._get_nodes(targets)
            if ("Event", "REFERENCES", key[0]) in self.scope.edges
        ]
        if not visible:
            return []
        rows = await self._graph.read_newest_references(
            sorted(visible),
            limit,
            events_outside_session=events_outside_session,
            skip_rejected=True,
        )
        event_key_field = self.scope.key_field("Event")
        if any(str(source.get(event_key_field, "")) != key[0][1] for key, _props, source in rows):
            # An event stored under another id is hidden by this view. The backend
            # counted it towards the limit, so take the full scoped read instead.
            return await super()._newest_references(
                targets,
                limit,
                events_outside_session=events_outside_session,
                skip_rejected=skip_rejected,
            )
        return [(key, dict(props), dict(source)) for key, props, source in rows]

    async def _neighbor_edges(
        self,
        keys: list[NodeKey],
        edge_types: list[str] | None,
        side: Literal["out", "in"],
        limit: int,
    ) -> list[EdgeRow]:
        """The first ``limit`` visible edges of each (node, edge type), read in pages.

        Out-of-scope, rejected and dangling edges are dropped before they
        count, as in ``_edges``. A range whose page lost rows to that filter
        is read further, with a doubled page (up to ``NEIGHBOR_PAGE_LIMIT``),
        until it has ``limit`` visible edges or ends. So the work follows the
        limit, not the node's degree, unless most of a node's edges are hidden.
        """
        # (label of the starting node, edge type) pairs the selection allows on this side
        allowed = {
            (source if side == "out" else target, edge)
            for source, edge, target in self.scope.edges
            if edge_types is None or edge in edge_types
        }
        visible: dict[tuple[NodeKey, str], list[EdgeRow]] = {
            (node, edge_type): []
            for node in sorted(set(keys))
            for label, edge_type in sorted(allowed)
            if label == node[0]
        }
        pending: list[NeighborRange] = [(node, edge_type, None) for node, edge_type in visible]
        page = limit
        while pending:
            pages = await self._graph.read_neighbor_edge_pages(pending, side, page)
            passing = {
                key
                for found in pages
                for key, props in found
                if (key[0][0], key[1], key[2][0]) in self.scope.edges
                and props.get("link_status", "confirmed") != "rejected"
            }
            # A starting node matters only where a full page may need another read.
            filled = {
                node
                for (node, _edge_type, _after), found in zip(pending, pages, strict=True)
                if len(found) == page
            }
            existing = await self._get_nodes(
                sorted({end for key in passing for end in (key[0], key[2])} | filled)
            )
            following: list[NeighborRange] = []
            for (node, edge_type, _after), found in zip(pending, pages, strict=True):
                kept = visible[node, edge_type]
                kept += [
                    (key, dict(props))
                    for key, props in found
                    if key in passing and key[0] in existing and key[2] in existing
                ]
                if len(found) == page and len(kept) < limit and node in existing:
                    following.append((node, edge_type, far_end(found[-1][0], side)))
            pending, page = following, min(page * 2, max(limit, NEIGHBOR_PAGE_LIMIT))
        return [row for rows in visible.values() for row in rows]

    async def _newest_neighbors(
        self,
        nodes: list[NodeKey],
        edge_type: str,
        side: Literal["out", "in"],
        neighbor_label: str,
        order_by: str,
        scan_limit: int,
    ) -> dict[NodeKey, NewestNeighbor]:
        """The graph's own choice, kept only where the selection can see it.

        The graph picks one neighbour per node; this view then reads that
        node and neighbour through its own scope. A choice the scope hides
        (rare: a stale record) is made again from the visible links only,
        which reads up to ``scan_limit`` of that node's links and neighbours.
        """
        near_labels = {
            source if side == "out" else target
            for source, edge, target in self.scope.edges
            if edge == edge_type and (target if side == "out" else source) == neighbor_label
        }
        wanted = [node for node in nodes if node[0] in near_labels & self.scope.node_types]
        if not wanted or neighbor_label not in self.scope.node_types:
            return {}
        chosen = await self._graph.read_newest_neighbors(
            wanted, edge_type, side, neighbor_label, order_by, scan_limit
        )
        if not chosen:
            return {}
        visible = await self._get_nodes(
            sorted(
                set(chosen)
                | {far_end(pick[0][0], side) for pick, _complete in chosen.values() if pick}
            )
        )
        newest: dict[NodeKey, NewestNeighbor] = {}
        hidden: list[NodeKey] = []
        for node, (pick, complete) in chosen.items():
            if node not in visible:
                continue
            if pick is None:
                newest[node] = (None, complete)
                continue
            neighbor = visible.get(far_end(pick[0][0], side))
            if neighbor is None:
                hidden.append(node)
            else:
                newest[node] = ((pick[0], neighbor), complete)
        if hidden:
            newest.update(
                await super()._newest_neighbors(
                    hidden, edge_type, side, neighbor_label, order_by, scan_limit
                )
            )
        return newest

    async def _upsert_nodes(self, items: list[tuple[NodeKey, dict[str, Any]]]) -> None:
        raise PermissionError("Composed graph view is read-only")

    async def _delete_nodes(self, keys: list[NodeKey]) -> int:
        raise PermissionError("Composed graph view is read-only")

    async def _upsert_edges(self, items: list[tuple[EdgeKey, dict[str, Any]]]) -> int:
        raise PermissionError("Composed graph view is read-only")

    async def _delete_edges(self, keys: list[EdgeKey]) -> None:
        raise PermissionError("Composed graph view is read-only")

    async def _clear(self) -> None:
        raise PermissionError("Composed graph view is read-only")


class ComposedGraphReads:
    """Expose GraphReads only, forwarding the one intentional access write."""

    def __init__(self, view: ComposedReadView) -> None:
        self._view = view

    def __getattr__(self, name: str) -> Any:
        # GraphOperationReads methods operate entirely on the scoped view.
        return getattr(self._view.reads, name)

    async def record_access(self, event_ids: list[str], accessed_at: str) -> None:
        # Counting never creates a node, so the ids need no check read first
        if event_ids and "Event" in self._view.scope.node_types:
            await self._view._graph.record_event_access(event_ids, accessed_at)
