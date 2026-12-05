"""Capture a fenced, consistent snapshot of synthetic experiment data."""

import hashlib
import json

from context_graph.adapters.spanner.tenant_control import tenant_snapshot


def digest(value):
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(encoded.encode()).hexdigest()


def snapshot_receipt(graph, registry):
    """Full physical rows and a declared-business-field digest serve different checks."""
    with tenant_snapshot(graph._database, graph._tenant_fence) as snapshot:
        nodes = list(
            snapshot.execute_sql(
                "SELECT label,node_id,TO_JSON_STRING(props) FROM GraphNodes ORDER BY label,node_id"
            )
        )
        edges = list(
            snapshot.execute_sql(
                "SELECT src_label,src_id,edge_type,dst_label,dst_id,TO_JSON_STRING(props) "
                "FROM GraphEdges ORDER BY src_label,src_id,edge_type,dst_label,dst_id"
            )
        )
        events = list(
            snapshot.execute_sql(
                "SELECT event_id,event_type_tag,occurred_at_ms FROM Events ORDER BY event_id"
            )
        )
        timestamp = snapshot._transaction_read_timestamp
        if timestamp is None:
            raise RuntimeError("Spanner did not return a transaction read timestamp")
    node_rows = [(label, key, json.loads(props)) for label, key, props in nodes]
    edge_rows = [(*row[:-1], json.loads(row[-1])) for row in edges]
    business = []
    for label, key, attrs in node_rows:
        definition = registry.node_types.get(label)
        if definition and definition.pack not in {"core", "memory", "user"}:
            business.append(
                (
                    label,
                    key,
                    {field: attrs[field] for field in definition.properties if field in attrs},
                )
            )
    business_ids = {(label, key) for label, key, _ in business}
    links = [r for r in edge_rows if tuple(r[:2]) in business_ids and tuple(r[3:5]) in business_ids]
    return {
        "snapshot_time": str(timestamp),
        "node_count": len(nodes),
        "edge_count": len(edges),
        "event_count": len(events),
        "all_node_properties_sha256": digest(node_rows),
        "all_edge_properties_sha256": digest(edge_rows),
        "event_id_type_time_sha256": digest(events),
        "declared_business_records_sha256": digest(business),
        "business_links_sha256": digest(links),
        "business_record_count": len(business),
        "business_link_count": len(links),
    }
