"""The node search index is optional, checked when asked for, and added only on request (#168)."""

from unittest.mock import MagicMock

import pytest

from context_graph.adapters.spanner import schema
from context_graph.adapters.spanner.schema import (
    NODE_SEARCH_COLUMNS,
    NODE_SEARCH_INDEXES,
    NODE_SEARCH_STATEMENTS,
    add_node_search_index,
    expected_schema,
    node_search_differences,
    schema_statements,
)
from context_graph.settings import SpannerSettings


def _database(columns, indexes):
    database = MagicMock()
    snapshot = database.snapshot.return_value.__enter__.return_value

    def query(sql):
        if "INFORMATION_SCHEMA.COLUMNS" in sql:
            return [(name,) for name in ("label", "node_id", "props", *columns)]
        if "INFORMATION_SCHEMA.INDEXES" in sql:
            return [("PRIMARY_KEY", "READ_WRITE"), *indexes.items()]
        raise AssertionError(sql)

    snapshot.execute_sql.side_effect = query
    return database


def test_the_base_schema_and_default_settings_do_not_ask_for_it():
    assert SpannerSettings().node_search_index is False
    base = " ".join(schema_statements(384))
    assert "search_tokens" not in base and "GraphNodesSearch" not in base
    assert not expected_schema(384)["indexes"].intersection(NODE_SEARCH_INDEXES)


def test_a_ready_database_has_no_differences():
    ready = _database(NODE_SEARCH_COLUMNS, dict.fromkeys(NODE_SEARCH_INDEXES, "READ_WRITE"))
    assert node_search_differences(ready) == []
    assert add_node_search_index(ready) == []
    ready.update_ddl.assert_not_called()


def test_each_missing_or_unready_part_is_named():
    assert node_search_differences(_database((), {})) == [
        "table GraphNodes lacks column search_tokens",
        "table GraphNodes lacks column search_always",
        "index GraphNodesSearch is missing",
        "index GraphNodesSearchAlways is missing",
    ]
    building = _database(
        NODE_SEARCH_COLUMNS,
        {"GraphNodesSearch": "WRITE_ONLY", "GraphNodesSearchAlways": "READ_WRITE"},
    )
    assert node_search_differences(building) == [
        "index GraphNodesSearch is not READ_WRITE (state WRITE_ONLY)"
    ]


def test_adding_runs_only_what_is_missing_in_order():
    empty = _database((), {})
    assert add_node_search_index(empty) == NODE_SEARCH_STATEMENTS
    assert [call.args[0] for call in empty.update_ddl.call_args_list] == [
        [statement] for statement in NODE_SEARCH_STATEMENTS
    ]
    partial = _database(NODE_SEARCH_COLUMNS, {"GraphNodesSearch": "READ_WRITE"})
    assert add_node_search_index(partial) == [NODE_SEARCH_STATEMENTS[3]]


def test_event_nodes_stay_out_and_text_beyond_ascii_is_marked():
    tokens, always, search_index, always_index = NODE_SEARCH_STATEMENTS
    assert "IF(label = 'Event', NULL, TO_JSON_STRING(props))" in tokens
    assert r"r'[^\x00-\x7F]|\\u'" in always and "IF(label = 'Event', NULL, " in always
    assert search_index.startswith("CREATE SEARCH INDEX GraphNodesSearch ")
    assert always_index.startswith("CREATE NULL_FILTERED INDEX GraphNodesSearchAlways ")


def test_a_database_with_the_index_still_passes_the_base_schema_check():
    """The check reads the stored table definition; it must be able to read these columns."""
    from context_graph.adapters.spanner.entity_index import (
        _tokens,
        membership_valid,
        table_columns,
    )

    assert all(_tokens(statement) for statement in NODE_SEARCH_STATEMENTS)
    created = next(s for s in schema_statements(384) if "CREATE TABLE GraphNodes" in s)
    head, tail = created.rsplit(") PRIMARY KEY", 1)
    added = ", ".join(s.split("ADD COLUMN ", 1)[1] for s in NODE_SEARCH_STATEMENTS[:2])
    stored = f"{head.rstrip()}, {added}, ) PRIMARY KEY{tail}"
    columns = table_columns([stored])
    assert {"search_tokens", "search_always"} <= set(columns)
    assert membership_valid(columns)
    # What was merged first used ``!=``, which the check cannot read
    assert not _tokens("x BOOL AS (IF(label != 'Event', TRUE, NULL)) STORED")


def _client(monkeypatch, database):
    client = MagicMock()
    client.instance.return_value.database.return_value = database
    client.instance.return_value.exists.return_value = True
    monkeypatch.setattr("google.cloud.spanner.Client", lambda **_kwargs: client)
    return client


@pytest.mark.parametrize("asked", [False, True])
def test_a_new_database_gets_the_index_after_creation_only_when_asked(monkeypatch, asked):
    database = _database((), {})
    database.exists.return_value = False
    client = _client(monkeypatch, database)
    settings = SpannerSettings(
        emulator_host="localhost:9010", create_if_missing=True, node_search_index=asked
    )
    assert schema.open_database(settings) is database
    created_with = client.instance.return_value.database.call_args.kwargs["ddl_statements"]
    assert created_with == schema_statements(settings.embedding_dimensions)
    ran = [call.args[0] for call in database.update_ddl.call_args_list]
    assert ran == ([[statement] for statement in NODE_SEARCH_STATEMENTS] if asked else [])


@pytest.mark.parametrize("asked", [False, True])
def test_an_existing_database_without_the_index_is_refused_only_when_asked(monkeypatch, asked):
    monkeypatch.setattr(schema, "schema_differences", lambda *_args: [])
    database = _database((), {})
    database.exists.return_value = True
    _client(monkeypatch, database)
    settings = SpannerSettings(emulator_host="localhost:9010", node_search_index=asked)
    if asked:
        with pytest.raises(schema.SchemaMismatchError, match="index GraphNodesSearch is missing"):
            schema.open_database(settings)
    else:
        assert schema.open_database(settings) is database
    database.update_ddl.assert_not_called()
