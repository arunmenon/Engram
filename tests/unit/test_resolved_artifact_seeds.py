"""Actual retriever regressions for G01 cloud-discovered seed pollution (#45).

Memory graph is only a local regression aid; real Spanner acceptance is separate.
"""

import pytest

from context_graph.adapters.memory.graph import MemoryGraphStore
from context_graph.ontology.loader import load_registry
from context_graph.ports.pack_graph import EdgeWrite, NodeRef, NodeWrite
from context_graph.retrieval.artifacts import ArtifactQuery, ArtifactRetriever


async def retriever():
    graph = MemoryGraphStore()
    changes = ["Change:acme/payments|7", "Change:acme/payments|8", "Change:acme/payments|70"]
    ticket = "WorkItem:jira|APP-42"
    await graph.upsert_nodes(
        [
            *[
                NodeWrite(
                    NodeRef("Change", cid),
                    {
                        "node_id": cid,
                        "repo": "acme/payments",
                        "number": number,
                        "title": "Payment fix",
                        "status": "open",
                        "source_trust": "trusted",
                    },
                )
                for cid, number in zip(changes, [7, 8, 70], strict=True)
            ],
            NodeWrite(
                NodeRef("WorkItem", ticket),
                {
                    "node_id": ticket,
                    "tracker": "jira",
                    "external_key": "APP-42",
                    "title": "Payment ticket",
                    "status": "todo",
                    "source_trust": "trusted",
                },
            ),
        ]
    )
    await graph.upsert_edges(
        [
            EdgeWrite(
                "IMPLEMENTS",
                NodeRef("Change", changes[0]),
                NodeRef("WorkItem", ticket),
                {"method": "declared", "confidence": 1.0, "link_status": "confirmed"},
            )
        ]
    )
    return ArtifactRetriever(
        graph,
        load_registry(["pdlc"], builtin_packs=[]),
        default_max_depth=5,
        seed_limit=20,
        neighbor_limit=100,
        provenance_source="memory",
    )


@pytest.mark.parametrize("punctuation", ["", ".", "?"])
async def test_exact_resolved_id_does_not_seed_its_repository_siblings(punctuation):
    engine = await retriever()
    response = await engine.retrieve(
        ArtifactQuery(
            query="trace Change:acme/payments|7" + punctuation,
            seed_node_ids=("Change:acme/payments|7",),
            intent="trace",
        )
    )
    assert {nid for nid, node in response.nodes.items() if node.node_type == "Change"} == {
        "Change:acme/payments|7"
    }
    assert "WorkItem:jira|APP-42" in response.nodes  # legitimate traversal preserved


async def test_independent_ticket_reference_is_still_discovered():
    engine = await retriever()
    response = await engine.retrieve(
        ArtifactQuery(
            query="trace Change:acme/payments|8 and APP-42",
            seed_node_ids=("Change:acme/payments|8",),
            intent="trace",
        )
    )
    assert "WorkItem:jira|APP-42" in response.nodes
    assert "WorkItem:jira|APP-42" in response.meta.seed_nodes


@pytest.mark.parametrize(
    "seed,literal",
    [
        ("Change:acme/payments|7", "Change:acme/payments|70"),
        ("Change:acme/payments|999", "Change:acme/payments|999"),
    ],
)
async def test_prefix_and_unresolved_ids_keep_independent_discovery(seed, literal):
    engine = await retriever()
    response = await engine.retrieve(
        ArtifactQuery(query="trace " + literal, seed_node_ids=(seed,), intent="trace")
    )
    assert "Change:acme/payments|70" in response.nodes


async def test_exact_identifier_survives_crowded_substrings():
    service = await retriever()
    service._seed_limit = 2
    for suffix in range(4):
        key = f"A-APP-42-{suffix}"
        ident = f"WorkItem:jira|{key}"
        await service._graph.upsert_nodes(
            [
                NodeWrite(
                    NodeRef("WorkItem", ident),
                    {"node_id": ident, "external_key": key, "tracker": "jira"},
                )
            ]
        )
    response = await service.retrieve(ArtifactQuery("APP-42"))
    assert response.meta.seed_nodes == ["WorkItem:jira|APP-42"]


async def test_repository_qualified_pr_number_excludes_other_scope():
    service = await retriever()
    ident = "Change:other/payments|7"
    await service._graph.upsert_nodes(
        [
            NodeWrite(
                NodeRef("Change", ident), {"node_id": ident, "repo": "other/payments", "number": 7}
            )
        ]
    )
    response = await service.retrieve(ArtifactQuery("PR 7 in acme/payments"))
    assert response.meta.seed_nodes == ["Change:acme/payments|7"]
    assert ident not in response.meta.seed_nodes
    assert "Change:acme/payments|7" in response.meta.seed_nodes


@pytest.mark.parametrize("leaf", ["R-42", "PO-905"])
async def test_purchase_request_scope_and_ambiguity(leaf):
    from context_graph.domain.ontology import OntologyRegistry, Pack
    from context_graph.retrieval.artifacts import AmbiguousSeedError

    base = load_registry([], builtin_packs=[])
    procurement = Pack.model_validate(
        {
            "pack": {"name": "procure", "version": "1.0.0", "requires": ["core>=1.1"]},
            "types": {
                "nodes": {
                    "RequestRecord": {
                        "key": ["unit", "id"],
                        "properties": {"unit": "string", "id": "string"},
                    }
                }
            },
            "retrieval": {
                "seed_types": ["RequestRecord"],
                "key_patterns": {"RequestRecord": r"(?:PO|R)-\d+"},
            },
        }
    )
    graph = MemoryGraphStore()
    for unit in ("east", "north", "west"):
        ident = f"RequestRecord:{unit}|{leaf}"
        await graph.upsert_nodes(
            [
                NodeWrite(
                    NodeRef("RequestRecord", ident), {"node_id": ident, "unit": unit, "id": leaf}
                )
            ]
        )
    engine = ArtifactRetriever(
        graph,
        OntologyRegistry([*base.packs, procurement]),
        default_max_depth=2,
        seed_limit=1,
        neighbor_limit=10,
        provenance_source="memory",
    )
    response = await engine.retrieve(ArtifactQuery(f"{leaf} in west"))
    assert response.meta.seed_nodes == [f"RequestRecord:west|{leaf}"]
    with pytest.raises(AmbiguousSeedError) as err:
        await engine.retrieve(ArtifactQuery(leaf))
    assert err.value.candidates_truncated
    assert len(err.value.candidates) == 2
    resolved = await engine.retrieve(
        ArtifactQuery(leaf, seed_node_ids=(f"RequestRecord:west|{leaf}",))
    )
    assert resolved.meta.seed_nodes == [f"RequestRecord:west|{leaf}"]

    engine._seed_limit = 10
    supplied = await engine.retrieve(
        ArtifactQuery(leaf, seed_node_ids=(f"RequestRecord:west|{leaf}",))
    )
    assert supplied.meta.seed_nodes == [f"RequestRecord:west|{leaf}"]
    two = await engine.retrieve(ArtifactQuery(f"{leaf} in west and east"))
    assert set(two.meta.seed_nodes) == {f"RequestRecord:west|{leaf}", f"RequestRecord:east|{leaf}"}


@pytest.mark.parametrize(
    "question",
    [
        "What are the latest test run outcome and latest review verdict for PR 7 in acme/payments?",
        "For PR 7 in acme/payments, after repeated failures, did the check pass and get approved?",
    ],
)
async def test_latest_run_and_review_follow_the_exact_change(question):
    service = await retriever()
    change = NodeRef("Change", "Change:acme/payments|7")
    graph = service._graph
    for label, relation, field, results in [
        ("TestRun", "RAN_AGAINST", "outcome", ("failure", "success")),
        ("Review", "REVIEWS", "verdict", ("changes_requested", "approved")),
    ]:
        for month, value in zip(("08", "11"), results, strict=True):
            key = f"{label}:{month}"
            ref = NodeRef(label, key)
            event_id = f"event-{label}-{month}"
            event = NodeRef("Event", event_id, "event_id")
            await graph.upsert_nodes(
                [
                    NodeWrite(ref, {"node_id": key, field: value, "source_trust": "trusted"}),
                    NodeWrite(
                        event, {"event_id": event_id, "occurred_at": f"2026-{month}-01T00:00:00Z"}
                    ),
                ]
            )
            await graph.upsert_edges(
                [
                    EdgeWrite(relation, ref, change, {"link_status": "confirmed"}),
                    EdgeWrite("DERIVED_FROM", ref, event, {}),
                ]
            )

    answer = await service.retrieve(ArtifactQuery(question))
    assert answer.meta.seed_nodes == [change.key]
    for label in ("Review", "TestRun"):
        records = [node for node in answer.nodes.values() if node.node_type == label]
        assert records
        assert records[0].node_id == f"{label}:11"


@pytest.mark.parametrize("name", ["unit-tests", "unit-tests-nightly", "unknown-check"])
async def test_exact_named_check_retains_only_its_run_path(name):
    service = await retriever()
    graph = service._graph
    change = NodeRef("Change", "Change:acme/payments|7")
    run_ids = {"unit-tests": "900", "unit-tests-nightly": "901"}
    for check, run_id in run_ids.items():
        case = NodeRef("TestCase", f"TestCase:acme/payments|{check}")
        run = NodeRef("TestRun", f"TestRun:{run_id}")
        await graph.upsert_nodes(
            [
                NodeWrite(case, {"node_id": case.key, "test_id": check, "source_trust": "trusted"}),
                NodeWrite(run, {"node_id": run.key, "run_id": run_id, "source_trust": "trusted"}),
            ]
        )
        await graph.upsert_edges(
            [
                EdgeWrite("RAN_AGAINST", run, change, {"link_status": "confirmed"}),
                EdgeWrite("EXECUTES", run, case, {"link_status": "confirmed"}),
            ]
        )
    answer = await service.retrieve(
        ArtifactQuery(
            f"On PR 7 in acme/payments, what was the outcome of the exact check named {name}?"
        )
    )
    expected = {change.key}
    if name != "unknown-check":
        expected.update((f"TestCase:acme/payments|{name}", f"TestRun:{run_ids[name]}"))
    assert set(answer.nodes) == expected


@pytest.mark.parametrize("neighbor_limit", [4, 100])
async def test_latest_run_for_exact_named_check_with_crowded_results(neighbor_limit):
    service = await retriever()
    change = NodeRef("Change", "Change:acme/payments|7")
    service._neighbor_limit = neighbor_limit
    for day in range(1, 9):
        name = "integration-tests" if day == 8 else "unit-tests"
        case = NodeRef("TestCase", f"TestCase:acme/payments|{name}")
        run = NodeRef("TestRun", f"TestRun:{900 + day}")
        event = NodeRef("Event", f"event-{day}", "event_id")
        await service._graph.upsert_nodes(
            [
                NodeWrite(case, {"node_id": case.key, "test_id": name, "source_trust": "trusted"}),
                NodeWrite(
                    run, {"node_id": run.key, "run_id": str(900 + day), "source_trust": "trusted"}
                ),
                NodeWrite(
                    event, {"event_id": event.key, "occurred_at": f"2026-11-{day:02d}T00:00:00Z"}
                ),
            ]
        )
        await service._graph.upsert_edges(
            [
                EdgeWrite("EXECUTES", run, case, {"link_status": "confirmed"}),
                EdgeWrite("RAN_AGAINST", run, change, {"link_status": "confirmed"}),
                EdgeWrite("DERIVED_FROM", run, event, {}),
            ]
        )
    answer = await service.retrieve(
        ArtifactQuery(
            "On PR 7 in acme/payments, what is the latest test run "
            "for the exact check named unit-tests?",
            max_nodes=3,
        )
    )
    if neighbor_limit < 8:
        assert answer.meta.truncated
        return
    assert set(answer.nodes) == {change.key, "TestRun:907", "TestCase:acme/payments|unit-tests"}
    assert len(answer.edges) == 2


async def test_latest_request_reserves_space_for_each_requested_type():
    engine = await retriever()
    change = NodeRef("Change", "Change:acme/payments|7")
    for day in range(1, 7):
        label, edge = ("Review", "REVIEWS") if day == 1 else ("TestRun", "RAN_AGAINST")
        record = NodeRef(label, f"{label}:record-{day}")
        event = NodeRef("Event", f"event-{day}", "event_id")
        await engine._graph.upsert_nodes(
            [
                NodeWrite(record, {"node_id": record.key, "source_trust": "trusted"}),
                NodeWrite(
                    event, {"event_id": event.key, "occurred_at": f"2026-11-{day:02d}T00:00:00Z"}
                ),
            ]
        )
        await engine._graph.upsert_edges(
            [
                EdgeWrite(edge, record, change, {"link_status": "confirmed"}),
                EdgeWrite("DERIVED_FROM", record, event, {}),
            ]
        )
    answer = await engine.retrieve(
        ArtifactQuery(
            "What are the latest test run and latest review for PR 7 in acme/payments?",
            max_nodes=4,
        )
    )
    assert set(answer.nodes) == {
        change.key,
        "TestRun:record-6",
        "TestRun:record-5",
        "Review:record-1",
    }


async def test_latest_with_zero_depth_stays_at_the_seed():
    service = await retriever()
    response = await service.retrieve(
        ArtifactQuery(
            "latest test run for PR 7 in acme/payments",
            max_depth=0,
        )
    )
    assert response.meta.capacity.max_depth == 0
    assert list(response.nodes) == ["Change:acme/payments|7"]
