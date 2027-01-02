"""The key lookup index is optional and bounds lookups on a record type's last key field (#167)."""

from __future__ import annotations

from contextlib import contextmanager
from unittest.mock import MagicMock

import pytest

from context_graph.adapters.registry import _spanner_key_fields
from context_graph.adapters.spanner import schema
from context_graph.adapters.spanner.graph import PUSHED_VALUES_LIMIT, SpannerGraphStore
from context_graph.adapters.spanner.schema import (
    NODE_KEY_COLUMN,
    NODE_KEY_INDEX,
    NODE_KEY_STATEMENTS,
    add_node_key_index,
    expected_schema,
    node_key_differences,
    schema_statements,
)
from context_graph.domain.pack_projection import make_node_id, node_id_segment
from context_graph.settings import SpannerSettings

# -- schema ---------------------------------------------------------------------------


def _schema_database(columns, indexes):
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
    assert SpannerSettings().node_key_index is False
    base = " ".join(schema_statements(384))
    assert NODE_KEY_COLUMN not in base and NODE_KEY_INDEX not in base
    assert NODE_KEY_INDEX not in expected_schema(384)["indexes"]


def test_a_ready_database_has_no_differences_and_nothing_to_add():
    ready = _schema_database((NODE_KEY_COLUMN,), {NODE_KEY_INDEX: "READ_WRITE"})
    assert node_key_differences(ready) == []
    assert add_node_key_index(ready) == []
    ready.update_ddl.assert_not_called()


def test_each_missing_or_unready_part_is_named():
    assert node_key_differences(_schema_database((), {})) == [
        "table GraphNodes lacks column key_last_value",
        "index GraphNodesByKeyLastValue is missing",
    ]
    building = _schema_database((NODE_KEY_COLUMN,), {NODE_KEY_INDEX: "WRITE_ONLY"})
    assert node_key_differences(building) == [
        "index GraphNodesByKeyLastValue is not READ_WRITE (state WRITE_ONLY)"
    ]


def test_adding_runs_only_what_is_missing_in_order():
    empty = _schema_database((), {})
    assert add_node_key_index(empty) == NODE_KEY_STATEMENTS
    assert [call.args[0] for call in empty.update_ddl.call_args_list] == [
        [statement] for statement in NODE_KEY_STATEMENTS
    ]
    partial = _schema_database((NODE_KEY_COLUMN,), {})
    assert add_node_key_index(partial) == [NODE_KEY_STATEMENTS[1]]


def test_the_column_is_derived_from_the_id_and_leaves_event_nodes_out():
    column, index = NODE_KEY_STATEMENTS
    assert "IF(label = 'Event', NULL, " in column
    assert "REGEXP_EXTRACT(SUBSTR(node_id, LENGTH(CONCAT(label, '::'))), r'[^|]*$')" in column
    assert column.endswith("STORED")
    assert index.startswith(f"CREATE NULL_FILTERED INDEX {NODE_KEY_INDEX} ")


def test_a_database_with_the_index_still_passes_the_base_schema_check():
    """The check reads the stored table definition; it must be able to read this column."""
    from context_graph.adapters.spanner.entity_index import (
        _tokens,
        membership_valid,
        table_columns,
    )

    assert all(_tokens(statement) for statement in NODE_KEY_STATEMENTS)
    created = next(s for s in schema_statements(384) if "CREATE TABLE GraphNodes" in s)
    head, tail = created.rsplit(") PRIMARY KEY", 1)
    added = NODE_KEY_STATEMENTS[0].split("ADD COLUMN ", 1)[1]
    columns = table_columns([f"{head.rstrip()}, {added}, ) PRIMARY KEY{tail}"])
    assert NODE_KEY_COLUMN in columns
    assert membership_valid(columns)


def _client(monkeypatch, database):
    client = MagicMock()
    client.instance.return_value.database.return_value = database
    client.instance.return_value.exists.return_value = True
    monkeypatch.setattr("google.cloud.spanner.Client", lambda **_kwargs: client)
    return client


@pytest.mark.parametrize("asked", [False, True])
def test_a_new_database_gets_the_index_after_creation_only_when_asked(monkeypatch, asked):
    database = _schema_database((), {})
    database.exists.return_value = False
    _client(monkeypatch, database)
    settings = SpannerSettings(
        emulator_host="localhost:9010", create_if_missing=True, node_key_index=asked
    )
    assert schema.open_database(settings) is database
    ran = [call.args[0] for call in database.update_ddl.call_args_list]
    assert ran == ([[statement] for statement in NODE_KEY_STATEMENTS] if asked else [])


@pytest.mark.parametrize("asked", [False, True])
def test_an_existing_database_without_the_index_is_refused_only_when_asked(monkeypatch, asked):
    monkeypatch.setattr(schema, "schema_differences", lambda *_args: [])
    database = _schema_database((), {})
    database.exists.return_value = True
    _client(monkeypatch, database)
    settings = SpannerSettings(emulator_host="localhost:9010", node_key_index=asked)
    if asked:
        with pytest.raises(schema.SchemaMismatchError, match=f"index {NODE_KEY_INDEX} is missing"):
            schema.open_database(settings)
    else:
        assert schema.open_database(settings) is database
    database.update_ddl.assert_not_called()


# -- lookup ---------------------------------------------------------------------------


class _Snapshot:
    def __init__(self, log, rows):
        self.log, self.rows = log, rows

    def execute_sql(self, sql, params=None, param_types=None):
        self.log.append(("sql", sql, params))
        return [[row, None] for row in self.rows]

    def read(self, table, columns, keyset, index=""):
        self.log.append(("read", table, None))
        return [[row, None] for row in self.rows]


class _Database:
    def __init__(self, rows):
        self.log, self.rows = [], rows

    @contextmanager
    def snapshot(self, **_kwargs):
        yield _Snapshot(self.log, self.rows)


ROWS = [
    {"node_id": "Order:us|7", "order_number": "7", "scope": "us"},
    {"node_id": "Order:eu|7", "order_number": "7", "scope": "eu"},
    {"node_id": "Order:us|8", "order_number": "8", "scope": "us"},
]


def _store(database, **key_fields):
    return SpannerGraphStore(database, node_key_fields=key_fields)


@pytest.mark.asyncio
async def test_a_key_field_lookup_reads_through_the_index_and_filters_exactly():
    database = _Database(ROWS)
    found = await _store(database, Order="order_number").find_nodes(
        "Order", {"order_number": "7", "scope": "us"}, 5
    )
    assert [row["node_id"] for row in found] == ["Order:us|7"]
    ((kind, sql, params),) = database.log
    assert kind == "sql"
    assert f"@{{FORCE_INDEX={NODE_KEY_INDEX}}}" in sql
    assert f"{NODE_KEY_COLUMN} IS NOT NULL AND {NODE_KEY_COLUMN} IN UNNEST(@key_values)" in sql
    # The other text conditions stay in the statement, so records that share
    # the last key value under another company are not fetched.
    assert "JSON_VALUE(props, '$.scope')" in sql
    assert params["label"] == "Order"
    assert params["key_values"] == ["7"]
    assert len(params["wanted"]) == 1
    assert "7" in params["wanted"][0] and "us" in params["wanted"][0]


@pytest.mark.asyncio
async def test_a_batch_sends_each_key_value_once_as_the_id_spells_it():
    database = _Database(ROWS)
    conditions = [{"order_number": "a|b"}, {"order_number": "50%"}, {"order_number": "a|b"}]
    await _store(database, Order="order_number").find_nodes_matching("Order", conditions, 5)
    ((_kind, _sql, params),) = database.log
    assert params["key_values"] == sorted(["a%7Cb", "50%25"])
    # The same spelling the writers put in the id
    assert make_node_id("Order", ["us", "a|b"]).endswith("|" + node_id_segment("a|b"))


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("label", "equals"),
    [
        ("Order", {"scope": "us"}),  # not the key field
        ("Order", {"order_number": 7}),  # not text: its id spelling is not assumed
        ("Order", {"order_number": ["7"]}),  # a list: no match, and no error
        ("Invoice", {"order_number": "7"}),  # a record type without a listed key field
    ],
)
async def test_other_lookups_do_not_use_the_index(label, equals):
    database = _Database(ROWS)
    await _store(database, Order="order_number").find_nodes(label, equals, 5)
    assert all(NODE_KEY_INDEX not in str(entry[1]) for entry in database.log)


@pytest.mark.asyncio
async def test_a_batch_over_the_value_limit_does_not_use_the_index():
    database = _Database(ROWS)
    conditions = [{"order_number": str(number)} for number in range(PUSHED_VALUES_LIMIT + 1)]
    await _store(database, Order="order_number").find_nodes_matching("Order", conditions, 5)
    assert all(NODE_KEY_INDEX not in str(entry[1]) for entry in database.log)


@pytest.mark.asyncio
async def test_without_listed_key_fields_nothing_changes():
    database = _Database(ROWS)
    await SpannerGraphStore(database).find_nodes("Order", {"order_number": "7"}, 5)
    assert all(NODE_KEY_INDEX not in str(entry[1]) for entry in database.log)


# -- which record types qualify -------------------------------------------------------


def _node_type(key, properties, id_property=None):
    node_type = MagicMock()
    node_type.key = key
    node_type.properties = properties
    node_type.definition.id_property = id_property
    return node_type


def test_only_types_whose_id_ends_in_a_text_key_qualify():
    bundle = MagicMock()
    bundle.registry.node_types = {
        "Order": _node_type(
            ["scope", "order_number"], {"scope": "string", "order_number": "string"}
        ),
        "Line": _node_type(["order_number", "position"], {"position": "int"}),
        "Session": _node_type(["session_id"], {"session_id": "string"}, id_property="session_id"),
        "Note": _node_type([], {}),
    }
    assert _spanner_key_fields(bundle) == {"Order": "order_number"}
