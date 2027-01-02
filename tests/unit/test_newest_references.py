"""The newest links that reference an entity, cut where the data is stored (#257)."""

from __future__ import annotations

from contextlib import contextmanager

import pytest

from context_graph.adapters.composed_reads import ComposedReadView, ReadScope
from context_graph.adapters.memory.graph import MemoryGraphStore
from context_graph.adapters.spanner.graph import PUSHED_VALUES_LIMIT, SpannerGraphStore

ENTITY = ("Entity", "ent-1")
OTHER_ENTITY = ("Entity", "ent-2")
SCOPE = ReadScope(
    "newest-references-test",
    frozenset({"Event", "Entity"}),
    frozenset({("Event", "REFERENCES", "Entity")}),
    (("Event", "event_id"), ("Entity", "entity_id")),
)


def _event(event_id: str, session_id: str, minute: int) -> tuple[tuple[str, str], dict]:
    return ("Event", event_id), {
        "event_id": event_id,
        "session_id": session_id,
        "occurred_at": f"2026-01-01T00:{minute:02d}:00+00:00",
    }


async def _memory_store() -> MemoryGraphStore:
    """Home session s1 (h1) and three events of other sessions, all referencing ent-1."""
    store = MemoryGraphStore()
    await store._upsert_nodes(
        [
            (ENTITY, {"entity_id": "ent-1", "name": "Shared"}),
            (OTHER_ENTITY, {"entity_id": "ent-2", "name": "Other"}),
            _event("h1", "s1", 50),
            _event("old", "s2", 10),
            _event("mid", "s3", 20),
            _event("new", "s2", 30),
            _event("rejected", "s3", 40),
            _event("elsewhere", "s4", 45),
        ]
    )
    await store._upsert_edges(
        [
            ((("Event", "h1"), "REFERENCES", ENTITY), {}),
            ((("Event", "old"), "REFERENCES", ENTITY), {"role": "subject"}),
            ((("Event", "mid"), "REFERENCES", ENTITY), {}),
            ((("Event", "new"), "REFERENCES", ENTITY), {}),
            ((("Event", "rejected"), "REFERENCES", ENTITY), {"link_status": "rejected"}),
            ((("Event", "elsewhere"), "REFERENCES", OTHER_ENTITY), {}),
        ]
    )
    # A link whose event no longer exists; the store refuses to write one.
    store.edges[(("Event", "zz-missing"), "REFERENCES", ENTITY)] = {}
    return store


def _sources(rows) -> list[str]:
    return [key[0][1] for key, _props, _source in rows]


# -- the shared default ---------------------------------------------------------------


@pytest.mark.asyncio
async def test_newest_first_cut_to_the_limit_without_missing_sources():
    store = await _memory_store()
    rows = await store._newest_references([ENTITY], 3)
    assert _sources(rows) == ["h1", "rejected", "new"]
    assert rows[0][2]["session_id"] == "s1"
    assert _sources(await store._newest_references([ENTITY], 100)) == [
        "h1",
        "rejected",
        "new",
        "mid",
        "old",
    ]


@pytest.mark.asyncio
async def test_other_sessions_only_and_rejected_links_left_out_when_asked():
    store = await _memory_store()
    rows = await store._newest_references(
        [ENTITY], 10, events_outside_session="s1", skip_rejected=True
    )
    assert _sources(rows) == ["new", "mid", "old"]
    assert rows[2][1] == {"role": "subject"}


@pytest.mark.asyncio
async def test_entity_detail_and_cross_session_reads_keep_their_answers():
    store = await _memory_store()
    detail = await store.get_entity("ent-1")
    assert detail is not None
    assert [event["event_id"] for event in detail["connected_events"]] == [
        "h1",
        "rejected",
        "new",
        "mid",
        "old",
    ]
    assert detail["connected_events"][-1]["ref_props"] == {"role": "subject"}
    cross = await store.reads.cross_session_entity_events("s1", 2)
    assert [event["event_id"] for event in cross] == ["rejected", "new"]
    assert "ref_props" not in cross[0]


# -- the selection view ---------------------------------------------------------------


@pytest.mark.asyncio
async def test_the_view_gives_the_same_answer_as_its_full_scoped_read():
    store = await _memory_store()
    view = ComposedReadView(store, SCOPE)
    pushed = await view._newest_references([ENTITY], 10, events_outside_session="s1")
    assert _sources(pushed) == ["new", "mid", "old"]
    cross = await view.reads.cross_session_entity_events("s1", 10)
    assert [event["event_id"] for event in cross] == ["new", "mid", "old"]


@pytest.mark.asyncio
async def test_the_view_asks_the_backend_for_the_cut_and_for_no_rejected_links():
    store = await _memory_store()
    asked = []
    plain = store.read_newest_references

    async def recording(targets, limit, **options):
        asked.append((targets, limit, options))
        return await plain(targets, limit, **options)

    store.read_newest_references = recording  # type: ignore[method-assign]
    view = ComposedReadView(store, SCOPE)
    await view._newest_references([ENTITY, ("Hidden", "x")], 2, events_outside_session="s1")
    assert asked == [([ENTITY], 2, {"events_outside_session": "s1", "skip_rejected": True})]


@pytest.mark.asyncio
async def test_an_event_the_view_hides_does_not_use_up_the_limit():
    store = await _memory_store()
    # The newest event of another session is stored under an id that is not its event_id
    store.nodes[("Event", "stored-id")] = {
        "event_id": "another-id",
        "session_id": "s9",
        "occurred_at": "2026-01-01T00:59:00+00:00",
    }
    store.edges[(("Event", "stored-id"), "REFERENCES", ENTITY)] = {}
    view = ComposedReadView(store, SCOPE)
    rows = await view._newest_references([ENTITY], 1, events_outside_session="s1")
    assert _sources(rows) == ["new"]


@pytest.mark.asyncio
async def test_a_link_type_outside_the_selection_returns_nothing():
    store = await _memory_store()
    scope = ReadScope("no-links", SCOPE.node_types, frozenset(), SCOPE.key_fields)
    view = ComposedReadView(store, scope)
    assert await view._newest_references([ENTITY], 10, events_outside_session="s1") == []


# -- Spanner --------------------------------------------------------------------------


class _Snapshot:
    def __init__(self, log, rows):
        self.log, self.rows = log, rows

    def execute_sql(self, sql, params=None, param_types=None, **_options):
        self.log.append(("sql", sql, params))
        return list(self.rows)

    def read(self, table, columns, keyset, index=""):
        self.log.append(("read", table, index))
        return []


class _Database:
    def __init__(self, rows=()):
        self.log, self.rows = [], rows

    @contextmanager
    def snapshot(self, **_options):
        yield _Snapshot(self.log, self.rows)


@pytest.mark.asyncio
async def test_spanner_sorts_and_cuts_in_one_statement():
    database = _Database(
        [["Event", "new", "Entity", "ent-1", {"role": "subject"}, {"event_id": "new"}, None]]
    )
    rows = await SpannerGraphStore(database)._newest_references(
        [ENTITY, ENTITY], 7, events_outside_session="s1", skip_rejected=True
    )
    assert rows == [
        ((("Event", "new"), "REFERENCES", ENTITY), {"role": "subject"}, {"event_id": "new"})
    ]
    ((kind, sql, params),) = database.log
    assert kind == "sql"
    assert "GraphEdges@{FORCE_INDEX=GraphEdgesByTarget}" in sql
    assert "JOIN@{JOIN_METHOD=APPLY_JOIN} GraphNodes" in sql
    assert "ORDER BY IFNULL(JSON_VALUE(source.props, '$.occurred_at'), '') DESC" in sql
    assert sql.endswith("LIMIT @row_limit")
    assert "link.src_label = 'Event'" in sql
    assert "source.session_id != @session_id" in sql
    assert "'$.link_status'" in sql
    assert params == {
        "target_label": "Entity",
        "target_ids": ["ent-1"],
        "row_limit": 7,
        "session_id": "s1",
    }


@pytest.mark.asyncio
async def test_spanner_entity_detail_asks_for_any_source_and_keeps_rejected_links():
    database = _Database()
    await SpannerGraphStore(database)._newest_references([ENTITY], 100)
    ((_kind, sql, params),) = database.log
    assert "link.src_label = 'Event'" not in sql
    assert "session_id" not in sql
    assert "link_status" not in sql
    assert params == {"target_label": "Entity", "target_ids": ["ent-1"], "row_limit": 100}


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "targets",
    [
        [ENTITY, ("Summary", "sum-1")],
        [("Entity", f"ent-{number}") for number in range(PUSHED_VALUES_LIMIT + 1)],
    ],
)
async def test_spanner_takes_the_full_read_for_mixed_types_or_too_many_targets(targets):
    database = _Database()
    assert await SpannerGraphStore(database)._newest_references(targets, 5) == []
    assert [entry[0] for entry in database.log] == ["read"]


@pytest.mark.asyncio
async def test_spanner_sends_nothing_for_no_targets_or_no_limit():
    database = _Database()
    store = SpannerGraphStore(database)
    assert await store._newest_references([], 5) == []
    assert await store._newest_references([ENTITY], 0) == []
    assert database.log == []


@pytest.mark.asyncio
async def test_spanner_takes_the_full_read_for_a_negative_limit():
    database = _Database()
    await SpannerGraphStore(database)._newest_references([ENTITY], -1)
    assert [entry[0] for entry in database.log] == ["read"]
