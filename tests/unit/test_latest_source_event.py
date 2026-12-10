"""The cited source event is the newest one, however many a record has (#170).

Each case builds one record with a known list of source events, asks the
retriever for it through the pack selection view (the path the API uses), and
compares the cited event with an oracle computed from the input list alone.
"""

from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from context_graph.adapters.composed_reads import ComposedReadView, ReadScope
from context_graph.adapters.memory.graph import MemoryGraphStore
from context_graph.domain.pack_bundle import resolve_bundle
from context_graph.ontology.loader import load_registry
from context_graph.retrieval.artifacts import ArtifactQuery, ArtifactRetriever

ROOT = Path(__file__).resolve().parents[2]
NEIGHBOR_LIMIT = 3

# (pack, where its file is, record label, record node id)
PACKS = [
    ("pdlc", None, "Requirement", "Requirement:r1"),
    ("procurement_ops", ROOT / "docs/examples/procurement", "Supplier", "Supplier:us|ACME"),
]


def newest_first_seen(events: list[tuple[str, str]]) -> str:
    """Oracle: the greatest timestamp; among equals, the smallest event id."""
    latest = max(moment for _event_id, moment in events)
    return min(event_id for event_id, moment in events if moment == latest)


def rising(count: int) -> list[tuple[str, str]]:
    """``count`` events whose newest is last in key order."""
    first = datetime(2026, 3, 1, 10, tzinfo=UTC)
    return [(f"event-{n:04d}", (first + timedelta(days=n)).isoformat()) for n in range(count)]


async def record_with_events(
    pack: str, pack_dir: Path | None, label: str, node_id: str, events: list[tuple[str, str]]
) -> tuple[MemoryGraphStore, ComposedReadView, ArtifactRetriever]:
    registry = load_registry([pack], [pack_dir] if pack_dir else None, builtin_packs=[])
    bundle = resolve_bundle(registry)
    graph = MemoryGraphStore()
    await graph._upsert_nodes(
        [
            ((label, node_id), {"node_id": node_id}),
            *[
                (
                    ("Event", event_id),
                    {
                        "event_id": event_id,
                        "occurred_at": moment,
                        "session_id": "session-1",
                        "agent_id": "agent-1",
                        "trace_id": "trace-1",
                        "global_position": f"{index}-0",
                    },
                )
                for index, (event_id, moment) in enumerate(events)
            ],
        ]
    )
    await graph._upsert_edges(
        [(((label, node_id), "DERIVED_FROM", ("Event", event_id)), {}) for event_id, _m in events]
    )
    selected = ComposedReadView(graph, ReadScope.from_bundle(bundle))
    retriever = ArtifactRetriever(
        selected,
        bundle.registry,
        default_max_depth=1,
        seed_limit=10,
        neighbor_limit=NEIGHBOR_LIMIT,
        provenance_source="memory",
    )
    return graph, selected, retriever


@pytest.mark.parametrize(("pack", "pack_dir", "label", "node_id"), PACKS)
@pytest.mark.parametrize("count", [NEIGHBOR_LIMIT - 1, NEIGHBOR_LIMIT, NEIGHBOR_LIMIT + 1, 8, 40])
async def test_newest_event_is_cited_below_at_and_above_the_neighbour_limit(
    pack, pack_dir, label, node_id, count
):
    events = rising(count)
    _graph, _view, retriever = await record_with_events(pack, pack_dir, label, node_id, events)
    response = await retriever.retrieve(ArtifactQuery("", seed_node_ids=(node_id,)))
    assert response.nodes[node_id].provenance.event_id == newest_first_seen(events)
    assert response.nodes[node_id].provenance.event_id == f"event-{count - 1:04d}"
    assert response.meta.truncated is False


@pytest.mark.parametrize(("pack", "pack_dir", "label", "node_id"), PACKS)
async def test_newest_event_in_the_middle_of_key_order(pack, pack_dir, label, node_id):
    events = rising(9)
    events[4] = (events[4][0], "2026-12-31T23:59:59+00:00")
    _graph, _view, retriever = await record_with_events(pack, pack_dir, label, node_id, events)
    response = await retriever.retrieve(ArtifactQuery("", seed_node_ids=(node_id,)))
    assert response.nodes[node_id].provenance.event_id == "event-0004"
    assert response.meta.truncated is False


@pytest.mark.parametrize(("pack", "pack_dir", "label", "node_id"), PACKS)
async def test_tied_newest_events_resolve_to_the_smallest_event_id(pack, pack_dir, label, node_id):
    events = rising(8)
    tie = "2026-12-31T23:59:59+00:00"
    events[5], events[7] = (events[5][0], tie), (events[7][0], tie)
    _graph, _view, retriever = await record_with_events(pack, pack_dir, label, node_id, events)
    response = await retriever.retrieve(ArtifactQuery("", seed_node_ids=(node_id,)))
    assert newest_first_seen(events) == "event-0005"
    assert response.nodes[node_id].provenance.event_id == "event-0005"


@pytest.mark.parametrize(("pack", "pack_dir", "label", "node_id"), PACKS)
async def test_more_events_than_the_scan_limit_is_reported_incomplete(
    pack, pack_dir, label, node_id
):
    events = rising(12)
    _graph, selected, _retriever = await record_with_events(pack, pack_dir, label, node_id, events)
    registry = load_registry([pack], [pack_dir] if pack_dir else None, builtin_packs=[])
    retriever = ArtifactRetriever(
        selected,
        resolve_bundle(registry).registry,
        default_max_depth=1,
        seed_limit=10,
        neighbor_limit=NEIGHBOR_LIMIT,
        provenance_source="memory",
        scan_limit=10,
    )
    response = await retriever.retrieve(ArtifactQuery("", seed_node_ids=(node_id,)))
    # Only the first ten events (in key order) were looked at, and the answer says so.
    assert response.nodes[node_id].provenance.event_id == "event-0009"
    assert response.meta.truncated is True


async def test_another_record_with_the_same_name_keeps_its_own_newest_event():
    pack, pack_dir, label, node_id = PACKS[1]
    events = rising(8)
    graph, _view, retriever = await record_with_events(pack, pack_dir, label, node_id, events)
    twin = "Supplier:eu|ACME"
    await graph._upsert_nodes(
        [
            ((label, twin), {"node_id": twin}),
            (
                ("Event", "twin-event"),
                {
                    "event_id": "twin-event",
                    "occurred_at": "2027-01-01T00:00:00+00:00",
                    "session_id": "session-2",
                    "agent_id": "agent-2",
                    "trace_id": "trace-2",
                    "global_position": "99-0",
                },
            ),
        ]
    )
    await graph._upsert_edges([(((label, twin), "DERIVED_FROM", ("Event", "twin-event")), {})])
    response = await retriever.retrieve(ArtifactQuery("", seed_node_ids=(node_id, twin)))
    assert response.nodes[node_id].provenance.event_id == "event-0007"
    assert response.nodes[twin].provenance.event_id == "twin-event"


@pytest.mark.parametrize(("pack", "pack_dir", "label", "node_id"), PACKS)
async def test_a_record_over_the_scan_limit_with_no_usable_event_is_reported_incomplete(
    pack, pack_dir, label, node_id
):
    events = rising(6)
    graph, selected, _retriever = await record_with_events(pack, pack_dir, label, node_id, events)
    # The first four links in key order are rejected; newer, usable events lie beyond the limit.
    await graph._upsert_edges(
        [
            (((label, node_id), "DERIVED_FROM", ("Event", event_id)), {"link_status": "rejected"})
            for event_id, _moment in events[:4]
        ]
    )
    registry = load_registry([pack], [pack_dir] if pack_dir else None, builtin_packs=[])
    retriever = ArtifactRetriever(
        selected,
        resolve_bundle(registry).registry,
        default_max_depth=1,
        seed_limit=10,
        neighbor_limit=NEIGHBOR_LIMIT,
        provenance_source="memory",
        scan_limit=4,
    )
    response = await retriever.retrieve(ArtifactQuery("", seed_node_ids=(node_id,)))
    assert response.nodes[node_id].provenance is None
    assert response.meta.truncated is True
