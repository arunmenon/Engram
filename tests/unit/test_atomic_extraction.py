"""All proposals for one admitted event share a transaction."""

from unittest.mock import MagicMock

import pytest

from context_graph.adapters.memory.graph import MemoryGraphStore
from context_graph.adapters.spanner.graph import SpannerGraphStore
from context_graph.ports.errors import ConflictError
from context_graph.ports.pack_graph import EdgeWrite, NodeRef, NodeWrite
from tests.unit.test_pack_extraction import PROFILE, _answer, _event


def proposals():
    event = _event("observation.input")
    plan = PROFILE.plan(_answer(links=[]), event, trusted=False, known=[]).plan
    order = NodeRef("PurchaseOrder", "po-1")
    request = NodeRef("PurchaseRequest", "pr-1")
    plan.edges.append(
        EdgeWrite("FULFILLS_REQUEST", order, request, {"link_status": "proposed"}, create_only=True)
    )
    return plan, [NodeRef("Event", str(event.event_id), "event_id"), order, request]


async def test_missing_endpoint_leaves_no_partial_decision_and_retry_preserves_review():
    graph = MemoryGraphStore()
    plan, refs = proposals()
    await graph.upsert_nodes([NodeWrite(ref) for ref in refs[:-1]])
    before = dict(graph.nodes)
    with pytest.raises(ConflictError):
        await graph.apply_extraction(plan.nodes, plan.edges)
    assert graph.nodes == before and not graph.edges
    await graph.upsert_nodes([NodeWrite(refs[-1])])
    assert await graph.apply_extraction(plan.nodes, plan.edges) == {"nodes": 1, "edges": 2}
    await graph.upsert_edges(
        [EdgeWrite("FULFILLS_REQUEST", refs[1], refs[2], {"link_status": "rejected"})]
    )
    await graph.upsert_nodes([NodeWrite(plan.nodes[0].ref, {"status": "confirmed"})])
    assert await graph.apply_extraction(plan.nodes, plan.edges) == {"nodes": 0, "edges": 0}
    assert graph.nodes[("Decision", plan.nodes[0].ref.key)]["status"] == "confirmed"
    assert (
        graph.edges[(("PurchaseOrder", "po-1"), "FULFILLS_REQUEST", ("PurchaseRequest", "pr-1"))][
            "link_status"
        ]
        == "rejected"
    )


@pytest.mark.parametrize("failure", [None, "budget", "endpoint"])
async def test_spanner_single_commit_with_combined_budget(failure):
    plan, refs = proposals()
    database = MagicMock()
    tx = MagicMock()
    if failure == "endpoint":
        refs.pop()
    tx.read.side_effect = [[[r.label, r.key, {}, None] for r in refs], []]
    database.run_in_transaction.side_effect = lambda work: work(tx)
    graph = SpannerGraphStore(database)
    graph._budget = MagicMock()
    if failure == "budget":
        graph._budget.check.side_effect = ValueError("over budget")
    if failure:
        with pytest.raises(ValueError if failure == "budget" else ConflictError):
            await graph.apply_extraction(plan.nodes, plan.edges)
        tx.insert_or_update.assert_not_called()
    else:
        assert await graph.apply_extraction(plan.nodes, plan.edges) == {"nodes": 1, "edges": 2}
        assert len(graph._budget.check.call_args.args[0]) == 3
        assert [c.args[0] for c in tx.insert_or_update.call_args_list] == [
            "GraphNodes",
            "GraphEdges",
        ]
    database.run_in_transaction.assert_called_once()


async def test_transaction_retry_rechecks_epoch_before_graph_access():
    from context_graph.adapters.spanner.tenant_control import TenantFenceError
    from tests.unit.test_spanner_tenant_control import FENCE, RESOURCE, owner

    plan, refs = proposals()
    database = MagicMock()
    database.name = RESOURCE
    first, retry = MagicMock(), MagicMock()
    first.read.side_effect = [[owner("draining")], [[r.label, r.key, {}, None] for r in refs], []]
    changed = owner()
    changed[3] += 1
    retry.read.return_value = [changed]

    def aborted_then_retried(callback):
        callback(first)
        return callback(retry)

    database.run_in_transaction.side_effect = aborted_then_retried
    graph = SpannerGraphStore(database, tenant_fence=FENCE, tenant_read_operation="processing")
    with pytest.raises(TenantFenceError):
        await graph.apply_extraction(plan.nodes, plan.edges)
    assert first.insert_or_update.call_count == 2
    assert [call.args[0] for call in retry.read.call_args_list] == ["TenantControl"]
    retry.insert_or_update.assert_not_called()


async def test_no_override_preserves_partial_acceptance_and_malformed_skip():
    import json
    from unittest.mock import AsyncMock

    from context_graph.domain.prompt_revision import PromptRevision, StepGuidance
    from context_graph.prompt_audit import PromptAuthority
    from tests.unit.test_pack_extraction import ScriptedModel, _consumer, _ingest

    baseline = None
    for step in (None, "intent", "hyde"):
        revision = None
        if step:
            with pytest.raises(ValueError, match="Only extraction"):
                StepGuidance(step=step, pack="pdlc", guidance="unrelated")
            revision = PromptRevision(
                tenant_id="a", revision="r1", steps=(StepGuidance(step=step, guidance="unrelated"),)
            )
        model = ScriptedModel("invalid", json.dumps(_answer(links=[{"type": "NotAllowed"}])))
        consumer, log, graph = await _consumer(model, revision, PromptAuthority(AsyncMock()))
        position = await _ingest(log, graph, {"body": "a decision about payments"})
        (entry,) = await log.read_after(None, 10)
        for _ in range(2):
            await consumer.process_message(position, {"event_id": entry.event_id})
        assert any(label == "Decision" for label, _ in graph.nodes)
        if step is None:
            baseline = model.prompts
        else:
            assert model.prompts == baseline
