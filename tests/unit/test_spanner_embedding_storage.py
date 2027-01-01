"""Spanner keeps a node's embedding in the vector column only, and reads give it back (#274)."""

from __future__ import annotations

from unittest.mock import MagicMock

import orjson

from context_graph.adapters.spanner.graph import SpannerGraphStore, _node_props
from context_graph.adapters.spanner.log import json_param

VECTOR = [0.25, -1.5, 3.0]


def _stored(row):
    return orjson.loads(row[2].serialize())


def _store():
    return SpannerGraphStore(MagicMock(), embedding_dimensions=3)


def test_an_embedding_the_column_holds_is_left_out_of_the_stored_properties():
    props = {"event_id": "e1", "session_id": "s1", "embedding": VECTOR}
    row = _store()._node_row(("Event", "e1"), props)
    assert row[:2] == ["Event", "e1"]
    assert _stored(row) == {"event_id": "e1", "session_id": "s1"}
    assert row[3] == VECTOR
    # The caller's properties are not changed.
    assert props["embedding"] == VECTOR


def test_an_embedding_the_column_cannot_hold_stays_in_the_properties():
    store = _store()
    wrong_length = store._node_row(("Event", "e1"), {"event_id": "e1", "embedding": [1.0, 2.0]})
    assert wrong_length[3] is None
    assert "embedding" in _stored(wrong_length)
    other_label = store._node_row(("Summary", "s1"), {"summary_id": "s1", "embedding": VECTOR})
    assert other_label[3] is None
    assert "embedding" in _stored(other_label)


def test_a_node_without_an_embedding_is_stored_as_it_is():
    row = _store()._node_row(("Event", "e1"), {"event_id": "e1"})
    assert _stored(row) == {"event_id": "e1"}
    assert row[3] is None


def test_a_read_gives_the_embedding_back_from_the_column():
    row = _store()._node_row(("Event", "e1"), {"event_id": "e1", "embedding": VECTOR})
    assert _node_props(row[2].serialize(), row[3]) == {"event_id": "e1", "embedding": VECTOR}


def test_a_row_written_before_the_change_is_returned_as_stored():
    old_props = json_param({"event_id": "e1", "embedding": VECTOR}).serialize()
    assert _node_props(old_props, VECTOR) == {"event_id": "e1", "embedding": VECTOR}
    assert _node_props(old_props, None) == {"event_id": "e1", "embedding": VECTOR}


def test_no_column_value_adds_nothing():
    assert _node_props(json_param({"event_id": "e1"}).serialize(), None) == {"event_id": "e1"}


def test_an_update_keeps_the_column_when_the_embedding_is_unchanged():
    """A read-modify-write sees the embedding through the read, so the write keeps it."""
    store = _store()
    first = store._node_row(("Event", "e1"), {"event_id": "e1", "embedding": VECTOR})
    current = _node_props(first[2].serialize(), first[3])
    current["access_count"] = 4
    (second,) = store._node_rows({("Event", "e1"): current}, [("Event", "e1")], False)
    assert second[3] == VECTOR
    assert _stored(second) == {"event_id": "e1", "access_count": 4}
