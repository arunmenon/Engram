"""Curated tasks in a pack (``retrieval.tasks``) and their use by artifact retrieval (#191)."""

from __future__ import annotations

from typing import Any

import httpx
import pytest
from fastapi import FastAPI

from context_graph.adapters.memory.graph import MemoryGraphStore
from context_graph.api.routes.artifacts import router
from context_graph.domain.models import AtlasResponse
from context_graph.domain.ontology import OntologyError, OntologyRegistry, Pack
from context_graph.domain.pack_intents import RegistryIntents
from context_graph.domain.pack_versioning import classify_change
from context_graph.ontology.evaluation import packs_needing_eval
from context_graph.ontology.loader import load_registry
from context_graph.ontology.task_bindings import BindingsError, tasks_for_pack
from context_graph.ports.pack_graph import EdgeWrite, NodeRef, NodeWrite
from context_graph.retrieval.artifacts import (
    ArtifactQuery,
    ArtifactRetriever,
    PendingIntentError,
)
from context_graph.settings import Settings

INVOICE = "Invoice:INV-7"
ORDER = "PurchaseOrder:PO-9"
APPROVER = "Approver:A-3"


def _orders(tasks: dict[str, Any] | None = None) -> dict[str, Any]:
    return {
        "pack": {"name": "orders", "version": "1.0.0", "requires": ["core>=1.1"]},
        "types": {
            "nodes": {
                "PurchaseOrder": {"key": ["po_id"], "properties": {"po_id": "string"}},
                "Approver": {"key": ["approver_id"], "properties": {"approver_id": "string"}},
            },
            "edges": {"APPROVED_BY": {"from": ["PurchaseOrder"], "to": ["Approver"]}},
        },
        "retrieval": {
            "seed_types": ["PurchaseOrder"],
            "key_patterns": {"PurchaseOrder": r"PO-\d+"},
            "intents": {
                "order_approval": {"keywords": ["approved"], "weights": {"APPROVED_BY": 5}}
            },
            "tasks": tasks
            if tasks is not None
            else {
                "TASK-O1.1": {
                    "question": "Who approved this order?",
                    "start_types": ["PurchaseOrder"],
                    "links": ["APPROVED_BY"],
                },
                "TASK-O1.2": {
                    "question": "Does this order exist?",
                    "start_types": ["PurchaseOrder"],
                },
                "TASK-O1.3": {
                    "question": "Was the approver within their limit?",
                    "status": "deferred",
                    "gap": "No approval limit is recorded.",
                },
            },
        },
    }


def _billing(tasks: dict[str, Any] | None = None) -> dict[str, Any]:
    return {
        "pack": {"name": "billing", "version": "1.0.0", "requires": ["core>=1.1", "orders>=1.0"]},
        "types": {
            "nodes": {"Invoice": {"key": ["invoice_id"], "properties": {"invoice_id": "string"}}},
            "edges": {"BILLED_AGAINST": {"from": ["Invoice"], "to": ["orders:PurchaseOrder"]}},
        },
        "retrieval": {
            "seed_types": ["Invoice"],
            "key_patterns": {"Invoice": r"INV-\d+"},
            "tasks": tasks
            if tasks is not None
            else {
                "TASK-B1.1": {
                    "question": "Which order does this invoice bill?",
                    "start_types": ["Invoice"],
                    "links": ["BILLED_AGAINST"],
                }
            },
        },
    }


def _registry(
    orders: dict[str, Any] | None = None, billing: dict[str, Any] | None = None
) -> OntologyRegistry:
    base = load_registry([], builtin_packs=[])
    return OntologyRegistry(
        [
            *base.packs,
            Pack.model_validate(orders or _orders()),
            Pack.model_validate(billing or _billing()),
        ]
    )


async def _retriever() -> ArtifactRetriever:
    graph = MemoryGraphStore()
    await graph.upsert_nodes(
        [
            NodeWrite(NodeRef("Invoice", INVOICE), {"node_id": INVOICE, "invoice_id": "INV-7"}),
            NodeWrite(NodeRef("PurchaseOrder", ORDER), {"node_id": ORDER, "po_id": "PO-9"}),
            NodeWrite(NodeRef("Approver", APPROVER), {"node_id": APPROVER, "approver_id": "A-3"}),
        ]
    )
    await graph.upsert_edges(
        [
            EdgeWrite(
                "BILLED_AGAINST", NodeRef("Invoice", INVOICE), NodeRef("PurchaseOrder", ORDER)
            ),
            EdgeWrite(
                "APPROVED_BY", NodeRef("PurchaseOrder", ORDER), NodeRef("Approver", APPROVER)
            ),
        ]
    )
    return ArtifactRetriever(
        graph,
        _registry(),
        default_max_depth=3,
        seed_limit=20,
        neighbor_limit=100,
        provenance_source="memory",
    )


# -- pack definition -----------------------------------------------------------------


def test_active_tasks_join_the_catalogue_apart_from_intents() -> None:
    registry = _registry()
    summary = registry.summary()
    assert summary["tasks"] == ["TASK-B1.1", "TASK-O1.1", "TASK-O1.2"]
    assert "order_approval" in summary["intents"]
    assert not set(summary["tasks"]) & set(summary["intents"])
    generated = registry.intents["TASK-B1.1"]
    assert generated.task and generated.pack == "billing"
    assert generated.definition.prefer_types == ["Invoice"]
    assert generated.definition.direction == "outbound"
    assert generated.definition.max_depth == 1
    assert set(generated.weights) == {"BILLED_AGAINST"}


def test_deferred_task_is_kept_with_the_pack_and_out_of_the_catalogue() -> None:
    registry = _registry()
    assert "TASK-O1.3" not in registry.intents
    orders = next(pack for pack in registry.packs if pack.name == "orders")
    assert orders.retrieval.tasks["TASK-O1.3"].gap == "No approval limit is recorded."


def test_tasks_are_never_classified_or_added_to_unnamed_weights() -> None:
    registry = _registry()
    catalogue = RegistryIntents.for_artifacts(registry)
    assert catalogue.names == ["order_approval"]
    assert catalogue.tasks == ["TASK-O1.1", "TASK-O1.2", "TASK-B1.1"]
    assert catalogue.classify("who approved this order") == {"order_approval": 1.0}
    assert RegistryIntents(registry).tasks == []
    assert not any(registry.intents[name].task for name in RegistryIntents(registry).names)
    assert RegistryIntents.for_artifacts(registry, frozenset({"billing"})).tasks == [
        "TASK-O1.1",
        "TASK-O1.2",
    ]


@pytest.mark.parametrize(
    ("task_id", "task", "message"),
    [
        ("TASK-B9.1", {"start_types": ["Ledger"]}, "task TASK-B9.1 refers to unknown type"),
        ("TASK-B9.1", {}, "task TASK-B9.1 is active and names no start type"),
        (
            "TASK-B9.1",
            {"start_types": ["Invoice"], "links": ["PAID_BY"]},
            "task TASK-B9.1 follows unknown edge 'PAID_BY'",
        ),
        (
            "TASK-B9.1",
            {"start_types": ["Invoice"], "links": ["BILLED_AGAINST"], "direction": "inbound"},
            "task TASK-B9.1 follows BILLED_AGAINST inbound, which does not connect to Invoice",
        ),
        (
            "TASK-B9.1",
            {"start_types": ["Invoice"], "links": ["APPROVED_BY"]},
            "task TASK-B9.1 follows APPROVED_BY outbound, which does not connect to Invoice",
        ),
        (
            "TASK-B9.1",
            {"start_types": ["orders:Approver"]},
            "task TASK-B9.1 starts at Approver, which no pack lists in retrieval.seed_types",
        ),
        ("invoice_order", {"start_types": ["Invoice"]}, "task id 'invoice_order'"),
    ],
)
def test_a_wrong_binding_fails_at_load_naming_the_task(
    task_id: str, task: dict[str, Any], message: str
) -> None:
    with pytest.raises(OntologyError) as raised:
        _registry(billing=_billing({task_id: task}))
    assert message in str(raised.value)


def test_a_task_declared_by_two_packs_fails() -> None:
    duplicate = {"TASK-O1.1": {"start_types": ["Invoice"]}}
    with pytest.raises(OntologyError, match="task 'TASK-O1.1' declared by"):
        _registry(billing=_billing(duplicate))


def test_a_deferred_task_may_name_what_the_pack_lacks() -> None:
    gap = {"TASK-B9.2": {"status": "deferred", "start_types": ["Ledger"], "links": ["PAID_BY"]}}
    assert "TASK-B9.2" not in _registry(billing=_billing(gap)).intents


def test_a_cross_pack_start_type_is_allowed() -> None:
    cross = {"TASK-B2.1": {"start_types": ["orders:PurchaseOrder"], "links": ["APPROVED_BY"]}}
    registry = _registry(billing=_billing(cross))
    assert registry.intents["TASK-B2.1"].definition.prefer_types == ["PurchaseOrder"]


def test_a_pack_without_tasks_keeps_its_version() -> None:
    orders = Pack.model_validate(_orders({}))
    assert '"tasks"' not in orders.canonical_json()
    assert '"tasks"' in Pack.model_validate(_orders()).canonical_json()


def test_task_changes_follow_the_pack_change_rules() -> None:
    before = _registry(billing=_billing({}))
    after = _registry()
    assert before.version != after.version
    plan = classify_change(before, after)
    assert plan.kind == "additive"
    assert "billing" in plan.eval_required
    assert "billing" in packs_needing_eval(after)
    assert "billing" not in packs_needing_eval(before)


# -- retrieval -----------------------------------------------------------------------


async def test_a_task_starts_at_its_record_and_follows_its_link() -> None:
    engine = await _retriever()
    answer = await engine.retrieve(ArtifactQuery("what does INV-7 bill", task="TASK-B1.1"))
    assert answer.meta.seed_nodes == [INVOICE]
    # The cross-pack link is followed; the order's own approval link is not this task's
    assert set(answer.nodes) == {INVOICE, ORDER}
    assert answer.meta.inferred_intents == {"TASK-B1.1": 1.0}


async def test_a_task_without_links_is_a_direct_lookup() -> None:
    engine = await _retriever()
    answer = await engine.retrieve(ArtifactQuery("is PO-9 on file", task="TASK-O1.2"))
    assert set(answer.nodes) == {ORDER}


async def test_a_task_starts_only_from_its_own_record_types() -> None:
    engine = await _retriever()
    # "bill" also matches nothing else here, so name both records by key
    question = "what does INV-7 bill, and is PO-9 involved"
    unnamed = await engine.retrieve(ArtifactQuery(question))
    assert set(unnamed.meta.seed_nodes) == {INVOICE, ORDER}
    by_task = await engine.retrieve(ArtifactQuery(question, task="TASK-B1.1"))
    assert by_task.meta.seed_nodes == [INVOICE]
    assert set(by_task.nodes) == {INVOICE, ORDER}
    # No record of the task's start type is named: the other matches still start it
    fallback = await engine.retrieve(ArtifactQuery("is PO-9 on file", task="TASK-B1.1"))
    assert fallback.meta.seed_nodes == [ORDER]


async def test_selected_packs_limit_the_intents_and_links_used() -> None:
    engine = await _retriever()
    everything = await engine.retrieve(ArtifactQuery("who approved PO-9"))
    assert APPROVER in everything.nodes
    billing_only = await engine.retrieve(
        ArtifactQuery("who approved PO-9", unselected_packs=frozenset({"orders"}))
    )
    assert APPROVER not in billing_only.nodes
    assert billing_only.meta.inferred_intents == {}


async def test_a_task_of_an_inactive_pack_is_refused() -> None:
    engine = await _retriever()
    for inactive in (
        {"unselected_packs": frozenset({"billing"})},
        {"exclude_packs": frozenset({"billing"})},
    ):
        with pytest.raises(PendingIntentError):
            await engine.retrieve(ArtifactQuery("INV-7", task="TASK-B1.1", **inactive))
    with pytest.raises(ValueError, match="Unsupported task"):
        await engine.retrieve(ArtifactQuery("INV-7", task="TASK-B7.7"))
    with pytest.raises(ValueError, match="not both"):
        ArtifactQuery("INV-7", task="TASK-B1.1", intent="order_approval")


# -- route ---------------------------------------------------------------------------


class _Recorder:
    intents = ["order_approval"]
    tasks = ["TASK-O1.1", "TASK-O1.2", "TASK-B1.1"]

    def __init__(self) -> None:
        self.queries: list[ArtifactQuery] = []

    async def retrieve(self, query: ArtifactQuery) -> AtlasResponse:
        self.queries.append(query)
        return AtlasResponse()


class _Pending:
    readiness = None

    def __init__(self, packs: frozenset[str]) -> None:
        self._packs = packs

    async def packs(self) -> frozenset[str]:
        return self._packs


def _app(pending: frozenset[str] = frozenset()) -> tuple[FastAPI, _Recorder]:
    app = FastAPI()
    app.include_router(router, prefix="/v1")
    recorder = _Recorder()
    app.state.artifacts = recorder
    app.state.settings = Settings()
    app.state.ontology = _registry()
    app.state.eval_pending = _Pending(pending)
    return app, recorder


async def _post(app: FastAPI, body: dict[str, Any]) -> httpx.Response:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        return await client.post("/v1/query/artifacts", json=body)


async def test_route_passes_the_task_and_the_unselected_packs() -> None:
    app, recorder = _app()
    response = await _post(
        app, {"query": "INV-7", "task": "TASK-B1.1", "selected_packs": ["billing"]}
    )
    assert response.status_code == 200
    assert recorder.queries[0].task == "TASK-B1.1"
    assert recorder.queries[0].unselected_packs == frozenset({"orders"})
    assert recorder.queries[0].exclude_packs == frozenset()


@pytest.mark.parametrize(
    ("body", "detail"),
    [
        ({"task": "TASK-Z9"}, "task must be one of"),
        ({"task": "TASK-B1.1", "intent": "order_approval"}, "not both"),
        ({"selected_packs": ["payroll"]}, "selected_packs names ['payroll']"),
        ({"selected_packs": ["core"]}, "selected_packs names ['core']"),
        ({"task": "TASK-B1.1", "selected_packs": ["orders"]}, "which selected_packs leaves out"),
        (
            {"intent": "order_approval", "selected_packs": ["billing"]},
            "which selected_packs leaves out",
        ),
    ],
)
async def test_route_rejects_a_choice_it_cannot_honour(body: dict[str, Any], detail: str) -> None:
    app, recorder = _app()
    response = await _post(app, {"query": "INV-7", **body})
    assert response.status_code == 422
    assert detail in response.json()["detail"]
    assert recorder.queries == []


async def test_route_refuses_a_task_whose_pack_awaits_evaluation() -> None:
    app, recorder = _app(pending=frozenset({"billing"}))
    response = await _post(app, {"query": "INV-7", "task": "TASK-B1.1"})
    assert response.status_code == 409
    assert "task 'TASK-B1.1' belongs to pack 'billing'" in response.json()["detail"]
    assert recorder.queries == []


# -- curated bindings ----------------------------------------------------------------


def _bindings() -> dict[str, Any]:
    return {
        "tasks": [
            {
                "task": "TASK-B1.1",
                "tree": ["Billing", "Payables", "CAP-B1.1", "match an invoice to its order"],
                "ontology": "billing",
                "verification": "partial",
                "remaining_condition": "Order lines are absent.",
                "lookups": [
                    {
                        "ontology": "billing",
                        "start_type": "Invoice",
                        "edge": {"name": "BILLED_AGAINST", "direction": "outgoing"},
                        "answerable": "Which order does this invoice bill?",
                    },
                    {
                        "ontology": "orders",
                        "start_type": "PurchaseOrder",
                        "edge": {"name": "BILLED_AGAINST", "direction": "incoming"},
                        "answerable": "Which invoices bill this order?",
                    },
                    {"ontology": "billing", "start_type": "Invoice", "answerable": None},
                ],
            },
            {
                "task": "TASK-B1.2",
                "tree": ["Billing", "Payables", "CAP-B1.1", "release a payment hold"],
                "ontology": "billing",
                "verification": "unavailable",
                "remaining_condition": "No hold record exists.",
                "lookups": [],
            },
            {"task": "TASK-O1.1", "ontology": "orders", "verification": "supported", "lookups": []},
        ]
    }


def test_bindings_become_the_tasks_section_of_their_pack() -> None:
    tasks = tasks_for_pack(_bindings(), "billing")
    assert tasks == {
        "TASK-B1.1": {
            "question": "Which order does this invoice bill?",
            "start_types": ["Invoice", "orders:PurchaseOrder"],
            "links": ["BILLED_AGAINST"],
            "direction": "both",
            "gap": "Order lines are absent.",
        },
        "TASK-B1.2": {
            "question": "release a payment hold",
            "status": "deferred",
            "gap": "No hold record exists.",
        },
    }
    registry = _registry(billing=_billing(tasks))
    assert registry.summary()["tasks"] == ["TASK-B1.1", "TASK-O1.1", "TASK-O1.2"]


def test_bindings_with_a_wrong_shape_are_refused() -> None:
    with pytest.raises(BindingsError, match="no 'tasks' list"):
        tasks_for_pack({}, "billing")
    broken = _bindings()
    broken["tasks"][0]["lookups"][0]["edge"]["direction"] = "sideways"
    with pytest.raises(BindingsError, match="TASK-B1.1: edge needs"):
        tasks_for_pack(broken, "billing")
