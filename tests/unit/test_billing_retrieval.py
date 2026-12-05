import yaml

from context_graph.adapters.memory.graph import MemoryGraphStore
from context_graph.ontology.loader import load_registry
from context_graph.ports.pack_graph import EdgeWrite, NodeRef, NodeWrite
from context_graph.retrieval.artifacts import ArtifactQuery, ArtifactRetriever


async def test_billing_latest_per_type_and_exact_payment_method(tmp_path):
    labels = ("Account", "Payment", "Refund", "Method")
    pack = {
        "pack": {
            "name": "billing",
            "version": "1.0.0",
            "requires": ["core>=1.1"],
            "owner": "review",
        },
        "types": {
            "nodes": {
                n: {"key": ["id"], "properties": {"id": "string", "name": "string"}} for n in labels
            },
            "edges": {
                edge: {"from": [a], "to": [b]}
                for edge, a, b in [
                    ("PAID_IN", "Payment", "Account"),
                    ("REFUNDED_IN", "Refund", "Account"),
                    ("USED_METHOD", "Payment", "Method"),
                ]
            },
        },
        "retrieval": {
            "seed_types": list(labels),
            "intents": {
                "account_activity": {
                    "description": "account activity",
                    "keywords": ["latest"],
                    "weights": {"PAID_IN": 4, "REFUNDED_IN": 4, "USED_METHOD": 4},
                }
            },
        },
    }
    (tmp_path / "billing.pack.yaml").write_text(yaml.safe_dump(pack))
    registry = load_registry(["billing"], [tmp_path], builtin_packs=[])
    g = MemoryGraphStore()

    def ref(label, key):
        return NodeRef(label, f"{label}:{key}")

    def node(r, **attrs):
        return NodeWrite(
            r, {"node_id": r.key, "id": r.key.split(":")[1], "source_trust": "trusted", **attrs}
        )

    account = ref("Account", "acct")
    await g.upsert_nodes([node(account)])
    for day in range(1, 9):
        label = "Refund" if day == 1 else "Payment"
        record = ref(label, str(day))
        method = ref("Method", "card-present" if day == 8 else "card")
        event = NodeRef("Event", f"e{day}", "event_id")
        await g.upsert_nodes(
            [
                node(record),
                node(method),
                NodeWrite(
                    event, {"event_id": event.key, "occurred_at": f"2026-11-{day:02d}T00:00:00Z"}
                ),
            ]
        )
        edges = [
            EdgeWrite(
                "REFUNDED_IN" if day == 1 else "PAID_IN",
                record,
                account,
                {"link_status": "confirmed"},
            ),
            EdgeWrite("DERIVED_FROM", record, event, {}),
        ]
        if day > 1:
            edges.append(EdgeWrite("USED_METHOD", record, method, {"link_status": "confirmed"}))
        await g.upsert_edges(edges)
    service = ArtifactRetriever(
        g,
        registry,
        default_max_depth=3,
        seed_limit=20,
        neighbor_limit=100,
        provenance_source="memory",
    )
    for question, expected in [
        (
            "What are the latest payment and latest refund?",
            {"Account:acct", "Payment:8", "Refund:1"},
        ),
        (
            "What is the latest payment for the exact method named card?",
            {"Account:acct", "Payment:7", "Method:card"},
        ),
    ]:
        result = await service.retrieve(
            ArtifactQuery(question, seed_node_ids=(account.key,), seed_mode="explicit", max_nodes=3)
        )
        assert set(result.nodes) == expected
