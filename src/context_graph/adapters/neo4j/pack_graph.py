"""Neo4j implementation of the PackGraph operations (ADR-0018 decision 7).

Labels, relationship types and property keys are interpolated into Cypher
(Neo4j cannot parameterise them). They come from the ontology registry,
whose names have a fixed shape, and are checked again here, so nothing
else can reach the query text. Values are always parameters.

Source: ADR-0018
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import asdict
from typing import TYPE_CHECKING, Any, Literal

import orjson

from context_graph.adapters.graph_ops import LABEL_KEYS
from context_graph.adapters.neo4j.ontology_schema import schema_statements
from context_graph.domain.ontology import EDGE_TYPE_NAME, NODE_TYPE_NAME, PROPERTY_NAME
from context_graph.domain.pack_removals import validate_edge_removals, validate_node_removals
from context_graph.domain.relationship_recovery import (
    existing_relationship_patch,
    merge_relationship_intent,
)
from context_graph.ports.errors import InvalidRequestError, RuntimeFencedError

if TYPE_CHECKING:
    from neo4j import AsyncDriver

    from context_graph.domain.ontology import OntologyRegistry
    from context_graph.ports.pack_graph import (
        Direction,
        EdgeWrite,
        NodeRef,
        NodeWrite,
        StateChange,
    )

# Edges read per neighbors() call before sorting and cutting to the limit
NEIGHBOR_SCAN_CAP = 10_000


def _label(name: str) -> str:
    if not NODE_TYPE_NAME.match(name):
        msg = f"invalid node label {name!r}"
        raise InvalidRequestError(msg)
    return name


def _edge_type(name: str) -> str:
    if not EDGE_TYPE_NAME.match(name):
        msg = f"invalid edge type {name!r}"
        raise InvalidRequestError(msg)
    return name


def _property(name: str) -> str:
    if not PROPERTY_NAME.match(name):
        msg = f"invalid property name {name!r}"
        raise InvalidRequestError(msg)
    return name


def _value(value: Any) -> Any:
    """Neo4j stores primitives and lists of them; nested maps become JSON text."""
    if isinstance(value, dict):
        return orjson.dumps(value).decode()
    if isinstance(value, list) and any(isinstance(item, dict | list) for item in value):
        return orjson.dumps(value).decode()
    return value


def _props(values: dict[str, Any]) -> dict[str, Any]:
    return {_property(k): _value(v) for k, v in values.items() if v is not None}


def _key_of(label: str, props: dict[str, Any]) -> Any:
    return props.get(LABEL_KEYS.get(label, "node_id"))


class Neo4jPackGraph:
    """PackGraph over a Neo4j driver; mixed into ``Neo4jGraphStore``."""

    _driver: AsyncDriver
    _database: str

    async def _pack_write(self, statements: list[tuple[str, dict[str, Any]]]) -> list[int]:
        """Run statements in one write transaction; each returns one count."""

        async def work(tx: Any) -> list[int]:
            counts: list[int] = []
            for query, params in statements:
                record = await (await tx.run(query, params)).single()
                counts.append(int(record[0]) if record else 0)
            return counts

        async with self._driver.session(database=self._database) as session:
            result: list[int] = await session.execute_write(work)
            return result

    async def _pack_read(self, query: str, params: dict[str, Any]) -> list[dict[str, Any]]:
        async with self._driver.session(database=self._database) as session:
            result = await session.run(query, params)
            return [record.data() async for record in result]

    async def ensure_pack_schema(
        self, registry: OntologyRegistry, embedding_dimensions: int
    ) -> None:
        statements = schema_statements(registry, embedding_dimensions)
        statements += [
            f"CREATE CONSTRAINT {label.lower()}_pk IF NOT EXISTS FOR (n:{label}) "
            "REQUIRE n.node_id IS UNIQUE"
            for label in ("ProjectionRecovery", "ProjectionRecoveryCursor", "ProjectionOrder")
        ]
        async with self._driver.session(database=self._database) as session:
            for statement in statements:
                await session.run(statement)

    async def apply_ordered_mutations(
        self,
        nodes: list[NodeWrite],
        states: list[StateChange],
        edges: list[EdgeWrite],
        *,
        reinterpret: bool = False,
    ) -> dict[str, int]:
        async def work(tx: Any) -> dict[str, int]:
            return await self._ordered_tx(tx, nodes, states, edges, reinterpret=reinterpret)

        async with self._driver.session(database=self._database) as session:
            report: dict[str, int] = await session.execute_write(work)
            return report

    async def _ordered_tx(
        self,
        tx: Any,
        nodes: list[NodeWrite],
        states: list[StateChange],
        edges: list[EdgeWrite],
        *,
        reinterpret: bool = False,
        newly_created: set[Any] | None = None,
    ) -> dict[str, int]:
        from context_graph.domain.write_order import ORDER_LABEL, decide, snapshot_keys

        validate_node_removals(nodes)
        validate_edge_removals(edges)
        node_keys, edge_keys = snapshot_keys(nodes, states, edges)
        refs = {
            (ref.label, ref.key): ref
            for ref in [
                *(write.ref for write in nodes),
                *(state.ref for state in states),
                *(ref for edge in edges for ref in (edge.source, edge.target)),
            ]
        }

        current_nodes: dict[tuple[str, str], dict[str, Any]] = {}
        current_edges: dict[tuple[tuple[str, str], str, tuple[str, str]], dict[str, Any]] = {}
        # Clock rows serialize competing writers before any domain read.
        for label, key in sorted(node_keys):
            if label != ORDER_LABEL:
                continue
            row = await (
                await tx.run(
                    "MERGE (c:ProjectionOrder {node_id: $key}) "
                    "SET c._write_lock = coalesce(c._write_lock, 0) + 1 "
                    "RETURN c.record AS record",
                    {"key": key},
                )
            ).single()
            if row and row["record"]:
                current_nodes[(label, key)] = orjson.loads(row["record"])
        for label, key in sorted(node_keys):
            if label == ORDER_LABEL:
                continue
            ref = refs[(label, key)]
            row = await (
                await tx.run(
                    f"MATCH (n:{_label(label)} {{{_property(ref.key_property)}: $key}}) "
                    "RETURN properties(n) AS props",
                    {"key": key},
                )
            ).single()
            if row:
                current_nodes[(label, key)] = dict(row["props"])
        for ekey in sorted(edge_keys):
            source, edge_type, target = ekey
            row = await (
                await tx.run(
                    f"MATCH (a:{_label(source[0])} "
                    f"{{{_property(refs[source].key_property)}: $source}}) "
                    f"MATCH (b:{_label(target[0])} "
                    f"{{{_property(refs[target].key_property)}: $target}}) "
                    f"MATCH (a)-[r:{_edge_type(edge_type)}]->(b) RETURN properties(r) AS props",
                    {"source": source[1], "target": target[1]},
                )
            ).single()
            if row:
                current_edges[ekey] = dict(row["props"])
        for ekey in newly_created or set():
            current_edges.pop(ekey, None)
        node_updates, edge_updates, report = decide(
            nodes, states, edges, current_nodes, current_edges, reinterpret=reinterpret
        )
        for (label, key), props in node_updates.items():
            if label == ORDER_LABEL:
                await tx.run(
                    "MATCH (c:ProjectionOrder {node_id: $key}) "
                    "SET c.record = $record REMOVE c._write_lock",
                    {"key": key, "record": orjson.dumps(props).decode()},
                )
            else:
                ref = refs[(label, key)]
                before = current_nodes.get((label, key), {})
                patch = _props(
                    {
                        name: value
                        for name, value in props.items()
                        if name not in before or before[name] != value
                    }
                )
                patch.update(dict.fromkeys(set(before) - set(props)))
                await tx.run(
                    f"MERGE (n:{_label(label)} "
                    f"{{{_property(ref.key_property)}: $key}}) SET n += $props",
                    {"key": key, "props": patch},
                )
        for ekey, props in edge_updates.items():
            source, edge_type, target = ekey
            before = current_edges.get(ekey, {})
            patch = _props(
                {
                    name: value
                    for name, value in props.items()
                    if name not in before or before[name] != value
                }
            )
            patch.update(dict.fromkeys(set(before) - set(props)))
            await tx.run(
                f"MATCH (a:{_label(source[0])} "
                f"{{{_property(refs[source].key_property)}: $source}}) "
                f"MATCH (b:{_label(target[0])} "
                f"{{{_property(refs[target].key_property)}: $target}}) "
                f"MERGE (a)-[r:{_edge_type(edge_type)}]->(b) SET r += $props",
                {"source": source[1], "target": target[1], "props": patch},
            )
        for label, key in sorted(node_keys):
            if label == ORDER_LABEL and (label, key) not in node_updates:
                if (label, key) in current_nodes:
                    await tx.run(
                        "MATCH (c:ProjectionOrder {node_id: $key}) REMOVE c._write_lock",
                        {"key": key},
                    )
                else:
                    await tx.run(
                        "MATCH (c:ProjectionOrder {node_id: $key}) WHERE c.record IS NULL DELETE c",
                        {"key": key},
                    )
        return report

    async def upsert_nodes(self, writes: list[NodeWrite]) -> None:
        validate_node_removals(writes)
        groups: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
        for write in writes:
            label, key_property = _label(write.ref.label), _property(write.ref.key_property)
            props = {**_props(write.properties), **dict.fromkeys(write.remove_properties)}
            defaults = _props(write.defaults)
            if write.placeholder:
                defaults.update(props)
                props = {write.ref.key_property: write.ref.key}
            groups[(label, key_property)].append(
                {
                    "key": write.ref.key,
                    "props": props,
                    "defaults": defaults,
                }
            )
        statements = [
            (
                f"UNWIND $rows AS row MERGE (n:{label} {{{key_property}: row.key}}) "
                "ON CREATE SET n += row.defaults SET n += row.props RETURN count(n)",
                {"rows": rows},
            )
            for (label, key_property), rows in groups.items()
        ]
        if statements:
            await self._pack_write(statements)

    async def upsert_edges(self, writes: list[EdgeWrite]) -> int:
        validate_edge_removals(writes)
        groups: dict[tuple[str, str, str, str, str, bool], list[dict[str, Any]]] = defaultdict(list)
        for write in writes:
            group = (
                _label(write.source.label),
                _property(write.source.key_property),
                _edge_type(write.edge_type),
                _label(write.target.label),
                _property(write.target.key_property),
                write.create_only,
            )
            groups[group].append(
                {
                    "source": write.source.key,
                    "target": write.target.key,
                    "props": {**_props(write.properties), **dict.fromkeys(write.remove_properties)},
                }
            )
        statements = [
            (
                f"UNWIND $rows AS row MATCH (a:{source} {{{source_key}: row.source}}) "
                f"MATCH (b:{target} {{{target_key}: row.target}}) "
                f"MERGE (a)-[r:{edge_type}]->(b) {'ON CREATE SET' if create_only else 'SET'} "
                "r += row.props RETURN count(r)",
                {"rows": rows},
            )
            for (source, source_key, edge_type, target, target_key, create_only), rows in (
                groups.items()
            )
        ]
        return sum(await self._pack_write(statements)) if statements else 0

    async def change_states(self, changes: list[StateChange]) -> int:
        # One statement per change, in order, so later changes see earlier ones
        statements = [
            (
                f"MATCH (n:{_label(c.ref.label)} {{{_property(c.ref.key_property)}: $key}}) "
                "WHERE coalesce(n.status, '') <> $to "
                "AND (size($only_from) = 0 OR n.status IN $only_from) "
                "SET n.status = $to, n.status_changed_at = $changed_at RETURN count(n)",
                {
                    "key": c.ref.key,
                    "to": c.to_state,
                    "only_from": list(c.only_from),
                    "changed_at": c.changed_at,
                },
            )
            for c in changes
        ]
        return sum(await self._pack_write(statements)) if statements else 0

    async def get_nodes(self, refs: list[NodeRef]) -> dict[NodeRef, dict[str, Any]]:
        groups: dict[tuple[str, str], list[NodeRef]] = defaultdict(list)
        for ref in refs:
            groups[(_label(ref.label), _property(ref.key_property))].append(ref)
        found: dict[NodeRef, dict[str, Any]] = {}
        for (label, key_property), group in groups.items():
            by_key = {ref.key: ref for ref in group}
            rows = await self._pack_read(
                f"UNWIND $keys AS key MATCH (n:{label} {{{key_property}: key}}) "
                "RETURN key, properties(n) AS props",
                {"keys": list(by_key)},
            )
            for row in rows:
                found[by_key[row["key"]]] = row["props"]
        return found

    async def find_nodes(
        self, label: str, equals: dict[str, Any], limit: int
    ) -> list[dict[str, Any]]:
        conditions = " AND ".join(f"n.{_property(k)} = $equals.{k}" for k in equals) or "true"
        key = _property(LABEL_KEYS.get(label, "node_id"))
        rows = await self._pack_read(
            f"MATCH (n:{_label(label)}) WHERE {conditions} RETURN properties(n) AS props "
            f"ORDER BY toString(n.{key}) LIMIT $limit",
            {"equals": {k: _value(v) for k, v in equals.items()}, "limit": limit},
        )
        return [row["props"] for row in rows]

    async def find_nodes_matching(
        self, label: str, conditions: list[dict[str, Any]], limit: int
    ) -> list[list[dict[str, Any]]]:
        if not conditions:
            return []
        fields = sorted(conditions[0])
        where = " AND ".join(f"n.{_property(k)} = c.values.{k}" for k in fields) or "true"
        key = _property(LABEL_KEYS.get(label, "node_id"))
        rows = await self._pack_read(
            f"UNWIND $conditions AS c MATCH (n:{_label(label)}) WHERE {where} "
            f"WITH c, n ORDER BY toString(n.{key}) "
            "WITH c.index AS index, collect(properties(n))[..$limit] AS props "
            "RETURN index, props",
            {
                "conditions": [
                    {"index": i, "values": {k: _value(v) for k, v in condition.items()}}
                    for i, condition in enumerate(conditions)
                ],
                "limit": limit,
            },
        )
        answers: list[list[dict[str, Any]]] = [[] for _ in conditions]
        for row in rows:
            answers[row["index"]] = list(row["props"])
        return answers

    async def find_latest(
        self, label: str, equals: dict[str, Any], order_by: str, not_after: str | None
    ) -> dict[str, Any] | None:
        conditions = [f"n.{_property(k)} = $equals.{k}" for k in equals]
        order = _property(order_by)
        conditions.append(f"n.{order} IS NOT NULL")
        if not_after is not None:
            conditions.append(f"toString(n.{order}) <= $not_after")
        key = _property(LABEL_KEYS.get(label, "node_id"))
        rows = await self._pack_read(
            f"MATCH (n:{_label(label)}) WHERE {' AND '.join(conditions)} "
            f"RETURN properties(n) AS props "
            f"ORDER BY toString(n.{order}) DESC, toString(n.{key}) DESC LIMIT 1",
            {"equals": {k: _value(v) for k, v in equals.items()}, "not_after": not_after},
        )
        return rows[0]["props"] if rows else None

    async def search_nodes(
        self, label: str, fields: list[str], terms: list[str], limit: int
    ) -> list[tuple[dict[str, Any], int]]:
        if not terms or not fields:
            return []
        key = LABEL_KEYS.get(label, "node_id")
        rows = await self._pack_read(
            f"MATCH (n:{_label(label)}) "
            "WITH n, [t IN $terms WHERE any(f IN $fields WHERE "
            "(n[f] IS :: STRING AND toLower(n[f]) CONTAINS t) OR "
            "(n[f] IS :: LIST<STRING> AND any(x IN n[f] WHERE toLower(x) CONTAINS t)))] AS hits "
            f"WHERE size(hits) > 0 RETURN properties(n) AS props, size(hits) AS hits "
            f"ORDER BY hits DESC, n.{_property(key)} LIMIT $limit",
            {"terms": terms, "fields": [_property(f) for f in fields], "limit": limit},
        )
        return [(row["props"], int(row["hits"])) for row in rows]

    async def neighbors(
        self,
        refs: list[NodeRef],
        edge_types: list[str] | None,
        direction: Direction,
        limit: int,
        *,
        readable_labels: frozenset[str] | None = None,
        readable_events: frozenset[str] = frozenset(),
    ) -> list[dict[str, Any]]:
        types = [_edge_type(t) for t in edge_types] if edge_types is not None else None
        patterns = {"out": ["(n)-[r]->(m)"], "in": ["(n)<-[r]-(m)"]}
        wanted = patterns.get(direction, patterns["out"] + patterns["in"])
        groups: dict[tuple[str, str], list[str]] = defaultdict(list)
        for ref in refs:
            groups[(_label(ref.label), _property(ref.key_property))].append(ref.key)
        wanted_nodes = {(ref.label, ref.key) for ref in refs}
        rows: dict[tuple[Any, ...], dict[str, Any]] = {}
        for (label, key_property), keys in groups.items():
            for pattern in wanted:
                outgoing = pattern.endswith("->(m)")
                visibility = ""
                params = {"keys": keys, "types": types, "cap": NEIGHBOR_SCAN_CAP}
                if readable_labels is not None:
                    source, target = ("n", "m") if outgoing else ("m", "n")
                    visibility = (
                        f"AND labels({source})[0] IN $labels AND (labels({target})[0] IN $labels "
                        f"OR (type(r) = 'DERIVED_FROM' AND {target}:Event "
                        f"AND {target}.event_type IN $events)) "
                    )
                    params.update(labels=list(readable_labels), events=list(readable_events))
                found = await self._pack_read(
                    f"UNWIND $keys AS key MATCH (n:{label} {{{key_property}: key}}) "
                    f"MATCH {pattern} WHERE ($types IS NULL OR type(r) IN $types) {visibility}"
                    "RETURN type(r) AS edge_type, properties(r) AS properties, "
                    "labels(n)[0] AS n_label, properties(n) AS n_props, "
                    "labels(m)[0] AS m_label, properties(m) AS m_props LIMIT $cap",
                    params,
                )
                for row in found:
                    near = (row["n_label"], _key_of(row["n_label"], row["n_props"]))
                    far = (row["m_label"], _key_of(row["m_label"], row["m_props"]))
                    source, target = (near, far) if outgoing else (far, near)
                    props = {near: row["n_props"], far: row["m_props"]}
                    # The other end, as graph_ops reports it when both ends were asked for
                    other = (
                        target
                        if (source[0], str(source[1])) in wanted_nodes and direction != "in"
                        else source
                    )
                    edge_key = (source, row["edge_type"], target)
                    rows.setdefault(
                        edge_key,
                        {
                            "edge_type": row["edge_type"],
                            "properties": row["properties"],
                            "source_label": source[0],
                            "source_key": source[1],
                            "target_label": target[0],
                            "target_key": target[1],
                            "node_label": other[0],
                            "node": props[other],
                        },
                    )
        ordered = sorted(
            rows.values(),
            key=lambda r: (
                r["edge_type"],
                (r["source_label"], str(r["source_key"])),
                (r["target_label"], str(r["target_key"])),
            ),
        )
        return ordered[:limit]

    async def newest_neighbors(
        self,
        refs: list[NodeRef],
        edge_type: str,
        direction: Literal["out", "in"],
        neighbor_label: str,
        order_by: str,
        scan_limit: int,
    ) -> list[dict[str, Any]]:
        """Reads each node's first ``scan_limit`` links and chooses here."""
        if scan_limit <= 0:
            return []
        relationship, far_label = _edge_type(edge_type), _label(neighbor_label)
        far_key = _property(LABEL_KEYS.get(neighbor_label, "node_id"))
        pattern = (
            f"(n)-[r:{relationship}]->(m:{far_label})"
            if direction == "out"
            else f"(n)<-[r:{relationship}]-(m:{far_label})"
        )
        groups: dict[tuple[str, str], list[str]] = defaultdict(list)
        for ref in refs:
            groups[(_label(ref.label), _property(ref.key_property))].append(ref.key)
        newest: dict[tuple[str, str], dict[str, Any]] = {}
        for (label, key_property), keys in groups.items():
            found = await self._pack_read(
                f"UNWIND $keys AS key MATCH (n:{label} {{{key_property}: key}}) "
                f"CALL {{ WITH n MATCH {pattern} "
                f"WITH r, m ORDER BY toString(m.{far_key}) LIMIT $one_more "
                "RETURN collect([properties(r), properties(m)]) AS links } "
                "RETURN key, links",
                {"keys": sorted(set(keys)), "one_more": scan_limit + 1},
            )
            for row in found:
                best: tuple[str, dict[str, Any], dict[str, Any]] | None = None
                for properties, neighbor in row["links"][:scan_limit]:
                    if properties.get("link_status", "confirmed") == "rejected":
                        continue
                    value = neighbor.get(order_by)
                    text = value if isinstance(value, str) else ""
                    if best is None or text > best[0]:
                        best = (text, properties, neighbor)
                near = (label, str(row["key"]))
                complete = len(row["links"]) <= scan_limit
                if best is None:
                    if not complete:
                        newest[near] = {
                            "edge_type": edge_type,
                            "properties": {},
                            "source_label": label if direction == "out" else neighbor_label,
                            "source_key": near[1] if direction == "out" else None,
                            "target_label": neighbor_label if direction == "out" else label,
                            "target_key": None if direction == "out" else near[1],
                            "node_label": neighbor_label,
                            "node": None,
                            "complete": False,
                        }
                    continue
                far = (neighbor_label, str(_key_of(neighbor_label, best[2])))
                source, target = (near, far) if direction == "out" else (far, near)
                newest[near] = {
                    "edge_type": edge_type,
                    "properties": best[1],
                    "source_label": source[0],
                    "source_key": source[1],
                    "target_label": target[0],
                    "target_key": target[1],
                    "node_label": neighbor_label,
                    "node": best[2],
                    "complete": complete,
                }
        return [newest[near] for near in sorted(newest)]

    async def get_relationship_intents(self, keys: list[str]) -> dict[str, dict[str, Any]]:
        rows = await self._pack_read(
            "UNWIND $keys AS key MATCH (n:ProjectionRecovery {node_id: key}) "
            "RETURN key, n.record AS record",
            {"keys": keys},
        )
        return {row["key"]: orjson.loads(row["record"]) for row in rows}

    async def relationship_intents(self, after: str | None, limit: int) -> list[dict[str, Any]]:
        if not 0 < limit <= 1000:
            raise ValueError("Recovery page limit outside 1..1000")
        rows = await self._pack_read(
            "MATCH (n:ProjectionRecovery) WHERE n.node_id > $after "
            "RETURN n.record AS record ORDER BY n.node_id LIMIT $limit",
            {"after": after or "", "limit": limit},
        )
        return [orjson.loads(row["record"]) for row in rows]

    async def put_relationship_intent(
        self, record: dict[str, Any], *, reinterpret: bool = False
    ) -> None:
        async def work(tx: Any) -> None:
            result = await tx.run(
                "MERGE (n:ProjectionRecovery {node_id: $key}) "
                "SET n._recovery_lock = coalesce(n._recovery_lock, 0) + 1 "
                "RETURN n.record AS record",
                {"key": record["node_id"]},
            )
            row = await result.single()
            before = orjson.loads(row["record"]) if row and row["record"] else None
            merged = merge_relationship_intent(before, record, reinterpret=reinterpret)
            if merged is None:
                return
            await tx.run(
                "MATCH (n:ProjectionRecovery {node_id: $key}) SET n.record = $record",
                {"key": record["node_id"], "record": orjson.dumps(merged).decode()},
            )

        async with self._driver.session(database=self._database) as session:
            await session.execute_write(work)

    async def settle_relationship_intent(
        self, key: str, generation: str, status: str, edge: EdgeWrite | None = None
    ) -> str:
        async def work(tx: Any) -> str:
            answer = await (
                await tx.run(
                    "MATCH (n:ProjectionRecovery {node_id: $key}) "
                    "SET n._recovery_lock = coalesce(n._recovery_lock, 0) + 1 "
                    "RETURN n.record AS record",
                    {"key": key},
                )
            ).single()
            if not answer:
                return "superseded"
            record = orjson.loads(answer["record"])
            if record["generation"] != generation:
                return "superseded"
            if record["status"] in {
                "recovered",
                "existing_relationship_kept",
                "superseded_by_replay",
            }:
                return str(record["status"])
            result = status
            if edge is not None:
                if [edge.edge_type, asdict(edge.source), asdict(edge.target)] != [
                    record["edge_type"],
                    record["source"],
                    record["target"],
                ]:
                    raise RuntimeFencedError("Recovery endpoint identity changed")
                # The temporary marker is created and removed inside this transaction.
                # It distinguishes atomic creation from keeping a concurrent existing link.
                query = (
                    f"MATCH (a:{_label(edge.source.label)} "
                    f"{{{_property(edge.source.key_property)}: $source}}) "
                    f"MATCH (b:{_label(edge.target.label)} "
                    f"{{{_property(edge.target.key_property)}: $target}}) "
                    f"MERGE (a)-[r:{_edge_type(edge.edge_type)}]->(b) "
                    "ON CREATE SET r += $props, r._engram_recovery_token = $generation "
                    "WITH r, coalesce(r._engram_recovery_token = $generation, false) AS created "
                    "FOREACH (_ IN CASE WHEN created THEN [1] ELSE [] END | "
                    "REMOVE r._engram_recovery_token) "
                    "RETURN created"
                )
                written = await (
                    await tx.run(
                        query,
                        {
                            "source": edge.source.key,
                            "target": edge.target.key,
                            "props": _props(edge.properties),
                            "generation": generation,
                        },
                    )
                ).single()
                if written and written["created"] and edge.order is not None:
                    from dataclasses import replace

                    from context_graph.domain.write_order import edge_key

                    await self._ordered_tx(
                        tx,
                        [],
                        [],
                        [replace(edge, create_only=False)],
                        newly_created={edge_key(edge)},
                        reinterpret=bool(record.get("reinterpreting")),
                    )
                if written and not written["created"] and record.get("patch_existing"):
                    match = (
                        f"MATCH (a:{_label(edge.source.label)} "
                        f"{{{_property(edge.source.key_property)}: $source}}) "
                        f"MATCH (b:{_label(edge.target.label)} "
                        f"{{{_property(edge.target.key_property)}: $target}}) "
                        f"MATCH (a)-[r:{_edge_type(edge.edge_type)}]->(b) "
                    )
                    parameters = {"source": edge.source.key, "target": edge.target.key}
                    locked = await (
                        await tx.run(
                            match + "SET r._engram_recovery_lock = "
                            "coalesce(r._engram_recovery_lock, 0) + 1 "
                            "RETURN properties(r) AS props",
                            parameters,
                        )
                    ).single()
                    props = locked["props"]
                    updates, clears = existing_relationship_patch(
                        record, edge.properties, edge.remove_properties, props
                    )
                    if edge.order is not None:
                        from dataclasses import replace

                        await self._ordered_tx(
                            tx,
                            [],
                            [],
                            [
                                replace(
                                    edge,
                                    properties=updates,
                                    remove_properties=clears,
                                )
                            ],
                            reinterpret=bool(record.get("reinterpreting")),
                        )
                        await tx.run(match + "REMOVE r._engram_recovery_lock", parameters)
                    else:
                        await tx.run(
                            match + "SET r += $props REMOVE r._engram_recovery_lock",
                            {**parameters, "props": {**_props(updates), **dict.fromkeys(clears)}},
                        )
                result = (
                    ("recovered" if written["created"] else "existing_relationship_kept")
                    if written
                    else "endpoint_missing"
                )
            record["status"] = result
            await tx.run(
                "MATCH (n:ProjectionRecovery {node_id: $key}) SET n.record = $record",
                {"key": key, "record": orjson.dumps(record).decode()},
            )
            return result

        async with self._driver.session(database=self._database) as session:
            return await session.execute_write(work)
