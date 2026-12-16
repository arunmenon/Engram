"""Create-only extraction rows for one event, decided from a single snapshot."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from context_graph.adapters.graph_ops import stored_values
from context_graph.domain.ontology import PROVENANCE_EDGE
from context_graph.domain.write_order import edge_key, node_key
from context_graph.ports.errors import ConflictError, InvalidRequestError

if TYPE_CHECKING:
    from context_graph.domain.write_order import EdgeKey, NodeKey
    from context_graph.ports.pack_graph import EdgeWrite, NodeWrite


def extraction_keys(
    nodes: list[NodeWrite], edges: list[EdgeWrite]
) -> tuple[set[NodeKey], set[EdgeKey]]:
    keys = {node_key(n.ref) for n in nodes}
    keys.update(node_key(ref) for e in edges for ref in (e.source, e.target))
    return keys, {edge_key(e) for e in edges}


def extraction_rows(
    nodes: list[NodeWrite],
    edges: list[EdgeWrite],
    existing_nodes: dict[NodeKey, dict[str, Any]],
    existing_edges: dict[EdgeKey, dict[str, Any]],
) -> tuple[dict[NodeKey, dict[str, Any]], dict[EdgeKey, dict[str, Any]], dict[str, int]]:
    added_nodes: dict[NodeKey, dict[str, Any]] = {}
    added_edges: dict[EdgeKey, dict[str, Any]] = {}
    for node in nodes:
        if node.order or node.remove_properties or node.placeholder:
            raise InvalidRequestError("Unexpected mutation in extraction")
        key = node_key(node.ref)
        if key not in existing_nodes:
            props = stored_values({**node.defaults, **node.properties})
            props[node.ref.key_property] = node.ref.key
            added_nodes.setdefault(key, props)
    for edge in edges:
        if (
            edge.order
            or edge.remove_properties
            or edge.property_orders
            or (not edge.create_only and edge.edge_type != PROVENANCE_EDGE)
        ):
            raise InvalidRequestError("Unexpected edge mutation in extraction")
        for ref in (edge.source, edge.target):
            if node_key(ref) not in existing_nodes and node_key(ref) not in added_nodes:
                raise ConflictError("Extraction endpoint unavailable")
        link = edge_key(edge)
        if link not in existing_edges:
            added_edges.setdefault(link, stored_values(edge.properties))
    return added_nodes, added_edges, {"nodes": len(added_nodes), "edges": len(added_edges)}
