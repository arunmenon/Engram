"""The node search index is optional, checked when asked for, and added only on request (#168)."""

from unittest.mock import MagicMock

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
    assert "IF(label != 'Event', TO_JSON_STRING(props), NULL)" in tokens
    assert r"r'[^\x00-\x7F]|\\u'" in always and "label != 'Event'" in always
    assert search_index.startswith("CREATE SEARCH INDEX GraphNodesSearch ")
    assert always_index.startswith("CREATE NULL_FILTERED INDEX GraphNodesSearchAlways ")
