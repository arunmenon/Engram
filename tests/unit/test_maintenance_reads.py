"""Maintenance reads count and filter where the data is stored (#253, #258)."""

from __future__ import annotations

from typing import Any

import pytest

from context_graph.adapters.memory.graph import MemoryGraphStore
from context_graph.adapters.spanner.graph import SpannerGraphStore

OLD, NEW = "2026-01-01T00:00:00+00:00", "2026-06-01T00:00:00+00:00"
CUTOFF = "2026-03-01T00:00:00+00:00"


def _event(event_id: str, session_id: str, occurred_at: str, **more: Any) -> tuple[Any, dict]:
    return ("Event", event_id), {
        "event_id": event_id,
        "session_id": session_id,
        "occurred_at": occurred_at,
        "content": "x" * 50,
        **more,
    }


async def _memory_store() -> MemoryGraphStore:
    store = MemoryGraphStore()
    await store._upsert_nodes(
        [
            _event("a", "s1", OLD, importance_score=2, access_count=0),
            _event("b", "s1", OLD, importance_score=9, access_count=0),
            _event("c", "s1", NEW),
            _event("d", "s2", OLD, access_count=7),
            (("Entity", "ent-1"), {"entity_id": "ent-1", "name": "Shared"}),
        ]
    )
    await store._upsert_edges(
        [
            ((("Event", "b"), "FOLLOWS", ("Event", "a")), {}),
            ((("Event", "c"), "FOLLOWS", ("Event", "b")), {}),
        ]
    )
    return store


@pytest.mark.asyncio
async def test_session_counts_are_largest_first():
    store = await _memory_store()
    assert list((await store.get_session_event_counts()).items()) == [("s1", 3), ("s2", 1)]


@pytest.mark.asyncio
async def test_graph_stats_count_every_listed_label_and_type():
    stats = await (await _memory_store()).get_graph_stats()
    assert stats["nodes"]["Event"] == 4
    assert stats["nodes"]["Entity"] == 1
    assert stats["nodes"]["Summary"] == 0
    assert stats["edges"]["FOLLOWS"] == 2
    assert stats["edges"]["SIMILAR_TO"] == 0
    assert (stats["total_nodes"], stats["total_edges"]) == (5, 2)


@pytest.mark.asyncio
async def test_archive_ids_are_the_events_before_the_cutoff(monkeypatch):
    store = await _memory_store()
    monkeypatch.setattr(store, "_cutoff_iso", lambda _hours: CUTOFF)
    assert sorted(await store.get_archive_event_ids(1)) == ["a", "b", "d"]


@pytest.mark.asyncio
async def test_cold_events_are_old_unimportant_and_unread(monkeypatch):
    store = await _memory_store()
    monkeypatch.setattr(store, "_cutoff_iso", lambda _hours: CUTOFF)
    assert await store.delete_cold_events(1, min_importance=5, min_access_count=3) == 1
    remaining = sorted(p["event_id"] for p in await store._find_nodes("Event"))
    assert remaining == ["b", "c", "d"]


class _Statements:
    """A Spanner store whose statements are recorded and answered from a table."""

    def __init__(self, answers: list[list[list[Any]]]):
        self.store = SpannerGraphStore(object())
        self.sent: list[tuple[str, dict[str, Any]]] = []
        answers = list(answers)

        async def query(
            sql: str, params: dict[str, Any], _types: dict[str, Any]
        ) -> list[list[Any]]:
            self.sent.append((sql, params))
            return answers.pop(0)

        async def read(*_arguments: Any, **_keywords: Any) -> list[list[Any]]:
            raise AssertionError("a whole-label read was made")

        self.store._query = query  # type: ignore[method-assign]
        self.store._read = read  # type: ignore[method-assign]


@pytest.mark.asyncio
async def test_spanner_counts_sessions_itself():
    spanner = _Statements([[["s1", 3], ["s2", 1]]])
    assert await spanner.store.get_session_event_counts() == {"s1": 3, "s2": 1}
    assert "GROUP BY" in spanner.sent[0][0]
    assert "SELECT props FROM" not in spanner.sent[0][0]


@pytest.mark.asyncio
async def test_spanner_counts_labels_and_types_itself():
    spanner = _Statements([[["Event", 4]], [["FOLLOWS", 2]]])
    stats = await spanner.store.get_graph_stats()
    assert stats["nodes"]["Event"] == 4
    assert stats["nodes"]["Entity"] == 0
    assert stats["edges"]["FOLLOWS"] == 2
    assert (stats["total_nodes"], stats["total_edges"]) == (4, 2)
    assert len(spanner.sent) == 2


@pytest.mark.asyncio
async def test_spanner_returns_only_the_fields_of_older_events():
    rows = [
        ["string", '"a"', f'"{OLD}"', "2", "0"],
        ["string", '"late"', f'"{NEW}"', None, None],  # Spanner would not send it; dropped anyway
        [None, '"no-time"', None, None, None],
        ["number", '"numeric-time"', "1700000000", None, None],
        ["null", '"null-time"', "null", None, None],
    ]
    spanner = _Statements([rows])
    events = await spanner.store._events_before(CUTOFF)
    # as the default decides: a missing time is "", a number is its text, null is "None"
    assert [event["event_id"] for event in events] == ["a", "no-time", "numeric-time"]
    assert events[0] == {
        "event_id": "a",
        "occurred_at": OLD,
        "importance_score": 2,
        "access_count": 0,
    }
    assert "occurred_at" not in events[1]
    sql, params = spanner.sent[0]
    assert params == {"cutoff": CUTOFF}
    assert ">= @cutoff" in sql


@pytest.mark.asyncio
async def test_spanner_decodes_stored_floats_and_keeps_a_missing_id_missing(monkeypatch):
    rows = [
        ["string", '"a"', f'"{OLD}"', '{"$float": "2.5"}', "0"],
        ["string", '"exact"', f'"{CUTOFF}"', None, None],
        ["string", None, f'"{OLD}"', None, None],
    ]
    spanner = _Statements([rows, rows])
    events = await spanner.store._events_before(CUTOFF)
    assert events[0]["importance_score"] == 2.5
    assert [event.get("event_id") for event in events] == ["a", None]  # the cutoff itself is kept
    assert "event_id" not in events[1]
    monkeypatch.setattr(spanner.store, "_cutoff_iso", lambda _hours: CUTOFF)
    with pytest.raises(KeyError):  # as the default: an Event without an id is not passed over
        await spanner.store.get_archive_event_ids(1)


async def _linked_store() -> MemoryGraphStore:
    """Events 0..4 with 12, 6, 3, 1 and 1 incoming links; event 3 has a score of 7."""
    store = MemoryGraphStore()
    events = [f"e{n:02d}" for n in range(20)]
    await store._upsert_nodes(
        [
            (("Event", event), {"event_id": event, **({"importance_score": 7} if n == 3 else {})})
            for n, event in enumerate(events)
        ]
    )
    links = [(source, 0) for source in range(5, 17)] + [(source, 1) for source in range(5, 11)]
    links += [(5, 2), (6, 2), (7, 2), (5, 3), (5, 4)]
    await store._upsert_edges(
        [((("Event", events[s]), "CAUSED_BY", ("Event", events[t])), {}) for s, t in links]
    )
    return store


@pytest.mark.asyncio
async def test_centrality_scores_follow_the_number_of_incoming_links():
    store = await _linked_store()
    assert await store.update_importance_from_centrality() == 5
    nodes = await store._get_nodes([("Event", f"e{n:02d}") for n in range(6)])
    scores = [nodes[("Event", f"e{n:02d}")].get("importance_score") for n in range(6)]
    assert scores == [10, 8, 6, 7, 5, None]


@pytest.mark.asyncio
async def test_centrality_does_not_write_an_event_that_already_holds_its_value():
    store = await _linked_store()
    written: list[list[Any]] = []
    upsert = store._upsert_nodes

    async def recorded(items: list[Any]) -> None:
        written.append(items)
        await upsert(items)

    store._upsert_nodes = recorded  # type: ignore[method-assign]
    assert await store.update_importance_from_centrality() == 5
    assert sorted(key[1] for key, _updates in written[0]) == ["e00", "e01", "e02", "e04"]
    # The count is still the events with incoming links; nothing is left to write.
    assert await store.update_importance_from_centrality() == 5
    assert len(written) == 1


@pytest.mark.asyncio
async def test_a_score_of_another_type_is_still_written():
    store = await _linked_store()
    await store._upsert_nodes([(("Event", "e02"), {"importance_score": 6.0})])
    written: list[list[Any]] = []
    upsert = store._upsert_nodes

    async def recorded(items: list[Any]) -> None:
        written.append(items)
        await upsert(items)

    store._upsert_nodes = recorded  # type: ignore[method-assign]
    await store.update_importance_from_centrality()
    assert ("Event", "e02") in [key for key, _updates in written[0]]


@pytest.mark.asyncio
async def test_orphan_cleanup_deletes_only_nodes_with_no_link_either_way():
    store = MemoryGraphStore()
    await store._upsert_nodes(
        [(("Entity", name), {"entity_id": name}) for name in ("alone", "source", "target", "self")]
        + [(("Event", "e1"), {"event_id": "e1"})]
    )
    await store._upsert_edges(
        [
            ((("Entity", "source"), "RELATED_TO", ("Entity", "target")), {}),
            ((("Entity", "self"), "RELATED_TO", ("Entity", "self")), {}),
        ]
    )
    assert await store._unlinked_nodes("Entity") == [("Entity", "alone")]
    counts, deleted = await store.delete_orphan_nodes()
    assert counts["Entity"] == 1
    assert deleted == ["alone"]
    assert sorted(await store._get_nodes([("Entity", n) for n in ("alone", "source", "self")])) == [
        ("Entity", "self"),
        ("Entity", "source"),
    ]


@pytest.mark.asyncio
async def test_spanner_counts_incoming_links_itself():
    spanner = _Statements([[["e00", 12, None], ["e03", 1, "7"], ["e05", 2, '{"$float": "6.5"}']]])
    assert await spanner.store._linked_event_scores() == [
        ("e00", 12, None),
        ("e03", 1, 7),
        ("e05", 2, 6.5),
    ]
    sql, _params = spanner.sent[0]
    assert "COUNT(*)" in sql and "GROUP BY dst_id" in sql
    assert "FORCE_INDEX=GraphEdgesByTarget" in sql
    assert "SELECT props" not in sql and "node.props.importance_score" in sql


@pytest.mark.asyncio
async def test_spanner_finds_unlinked_nodes_itself():
    spanner = _Statements([[["alone"], ["other"]]])
    assert await spanner.store._unlinked_nodes("Entity") == [
        ("Entity", "alone"),
        ("Entity", "other"),
    ]
    sql, params = spanner.sent[0]
    assert params == {"label": "Entity"}
    assert sql.count("NOT EXISTS") == 2
    assert "outgoing.src_id = node.node_id" in sql and "incoming.dst_id = node.node_id" in sql
    assert "props" not in sql
