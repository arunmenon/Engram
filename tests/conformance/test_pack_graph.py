"""PackGraph conformance (ADR-0018 decision 7): same writes in, same answers out.

Runs on every graph backend (memory always; Neo4j and the Spanner
emulator as ``integration``).
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING

import pytest

from context_graph.ports.pack_graph import EdgeWrite, NodeRef, NodeWrite, StateChange
from tests.fixtures.events import make_event

if TYPE_CHECKING:
    from context_graph.ports.graph_backend import GraphBackend

CHANGE = NodeRef("Change", "Change:acme/app|7")
ITEM = NodeRef("WorkItem", "WorkItem:jira|PAY-1")
OTHER_ITEM = NodeRef("WorkItem", "WorkItem:jira|PAY-2")


def _change(**props: object) -> NodeWrite:
    return NodeWrite(
        CHANGE,
        {"node_type": "Change", "repo": "acme/app", "number": 7, **props},
        defaults={"status": "open"},
    )


class TestNodes:
    async def test_upsert_sets_key_defaults_on_create_and_keeps_values(
        self, graph: GraphBackend
    ) -> None:
        await graph.upsert_nodes([_change(title="first", files=["a.py", "b.py"])])
        await graph.upsert_nodes([_change(title=None, merge_sha="abc")])
        await graph.upsert_nodes([NodeWrite(CHANGE, {}, defaults={"status": "ignored"})])

        node = (await graph.get_nodes([CHANGE]))[CHANGE]
        assert node["node_id"] == CHANGE.key
        assert node["status"] == "open"
        assert node["title"] == "first"  # None does not erase
        assert node["merge_sha"] == "abc"
        assert node["files"] == ["a.py", "b.py"]

    async def test_get_and_find(self, graph: GraphBackend) -> None:
        await graph.upsert_nodes(
            [
                NodeWrite(ITEM, {"tracker": "jira", "work_type": "story"}),
                NodeWrite(OTHER_ITEM, {"tracker": "jira", "work_type": "bug"}),
            ]
        )
        assert set(await graph.get_nodes([ITEM, CHANGE])) == {ITEM}
        bugs = await graph.find_nodes("WorkItem", {"tracker": "jira", "work_type": "bug"}, 10)
        assert [node["node_id"] for node in bugs] == [OTHER_ITEM.key]
        assert len(await graph.find_nodes("WorkItem", {}, 10)) == 2
        assert len(await graph.find_nodes("WorkItem", {}, 1)) == 1
        assert await graph.find_nodes("Incident", {}, 10) == []


class TestEdges:
    async def test_merge_once_and_skip_missing_endpoints(self, graph: GraphBackend) -> None:
        await graph.upsert_nodes([_change(), NodeWrite(ITEM, {})])
        implements = EdgeWrite(
            "IMPLEMENTS", CHANGE, ITEM, {"confidence": 1.0, "method": "declared"}
        )

        assert await graph.upsert_edges([implements]) == 1
        assert await graph.upsert_edges([implements]) == 1
        assert await graph.upsert_edges([EdgeWrite("IMPLEMENTS", CHANGE, OTHER_ITEM)]) == 0

        rows = await graph.neighbors([CHANGE], None, "out", 10)
        assert len(rows) == 1
        assert rows[0]["edge_type"] == "IMPLEMENTS"
        assert rows[0]["properties"] == {"confidence": 1.0, "method": "declared"}
        assert (rows[0]["target_label"], rows[0]["target_key"]) == ("WorkItem", ITEM.key)
        assert rows[0]["node"]["node_id"] == ITEM.key

    async def test_edges_reach_todays_types_by_their_own_key(self, graph: GraphBackend) -> None:
        event = make_event(global_position="1-0")
        await graph.merge_event_node(_event_node(event))
        event_ref = NodeRef("Event", str(event.event_id), "event_id")
        await graph.upsert_nodes([_change()])

        assert await graph.upsert_edges([EdgeWrite("DERIVED_FROM", CHANGE, event_ref)]) == 1
        (row,) = await graph.neighbors([event_ref], ["DERIVED_FROM"], "in", 10)
        assert (row["source_label"], row["source_key"]) == ("Change", CHANGE.key)
        assert (row["target_label"], row["target_key"]) == ("Event", str(event.event_id))
        assert row["node_label"] == "Change"

    async def test_neighbors_direction_types_order_and_limit(self, graph: GraphBackend) -> None:
        await graph.upsert_nodes([_change(), NodeWrite(ITEM, {}), NodeWrite(OTHER_ITEM, {})])
        await graph.upsert_edges(
            [
                EdgeWrite("IMPLEMENTS", CHANGE, OTHER_ITEM),
                EdgeWrite("IMPLEMENTS", CHANGE, ITEM),
                EdgeWrite("DEPENDS_ON", ITEM, OTHER_ITEM),
            ]
        )
        out = await graph.neighbors([CHANGE], None, "out", 10)
        assert [r["target_key"] for r in out] == [ITEM.key, OTHER_ITEM.key]
        both = await graph.neighbors([ITEM], None, "both", 10)
        assert [(r["edge_type"], r["node_label"]) for r in both] == [
            ("DEPENDS_ON", "WorkItem"),
            ("IMPLEMENTS", "Change"),
        ]
        assert await graph.neighbors([ITEM], ["REVIEWS"], "both", 10) == []
        assert len(await graph.neighbors([CHANGE], None, "out", 1)) == 1

    async def test_neighbors_cut_is_the_same_whatever_the_backend_reads(
        self, graph: GraphBackend
    ) -> None:
        """A hub with more edges than the limit, of wanted and unrelated types (#169)."""
        hub = NodeRef("WorkItem", "WorkItem:jira|HUB")
        second = NodeRef("WorkItem", "WorkItem:jira|HUB-2")
        changes = [NodeRef("Change", f"Change:acme/app|{n:03d}") for n in range(12)]
        await graph.upsert_nodes([NodeWrite(ref, {}) for ref in (hub, second, *changes)])
        await graph.upsert_edges(
            [EdgeWrite("IMPLEMENTS", change, hub) for change in reversed(changes)]
            + [EdgeWrite("REVIEWS", change, hub) for change in changes]
            + [EdgeWrite("IMPLEMENTS", change, second) for change in changes[:3]]
            + [EdgeWrite("DEPENDS_ON", hub, second)]
        )

        cut = await graph.neighbors([hub], ["IMPLEMENTS"], "in", 5)
        assert [r["source_key"] for r in cut] == [c.key for c in changes[:5]]
        assert {r["edge_type"] for r in cut} == {"IMPLEMENTS"}

        untyped = await graph.neighbors([hub], None, "in", 14)
        assert [r["edge_type"] for r in untyped] == ["IMPLEMENTS"] * 12 + ["REVIEWS"] * 2
        assert [r["source_key"] for r in untyped[12:]] == [c.key for c in changes[:2]]

        # Several starting nodes and types: ordered by type, then source, then target.
        fan = await graph.neighbors([second, hub], ["REVIEWS", "IMPLEMENTS"], "in", 4)
        assert [(r["edge_type"], r["source_key"], r["target_key"]) for r in fan] == [
            ("IMPLEMENTS", changes[0].key, hub.key),
            ("IMPLEMENTS", changes[0].key, second.key),
            ("IMPLEMENTS", changes[1].key, hub.key),
            ("IMPLEMENTS", changes[1].key, second.key),
        ]

        both = await graph.neighbors([hub], ["DEPENDS_ON", "IMPLEMENTS"], "both", 3)
        assert [(r["edge_type"], r["node"].get("node_id")) for r in both] == [
            ("DEPENDS_ON", second.key),
            ("IMPLEMENTS", changes[0].key),
            ("IMPLEMENTS", changes[1].key),
        ]
        assert await graph.neighbors([hub], ["IMPLEMENTS"], "in", 0) == []
        assert await graph.neighbors([hub], [], "in", 5) == []


class TestStates:
    async def test_transitions_respect_only_from_and_current_state(
        self, graph: GraphBackend
    ) -> None:
        await graph.upsert_nodes([_change()])
        reviewed = StateChange(CHANGE, "reviewed", "2026-10-04T10:00:00Z", only_from=("open",))
        merged = StateChange(CHANGE, "merged", "2026-10-04T11:00:00Z")

        assert await graph.change_states([reviewed, merged, reviewed]) == 2
        node = (await graph.get_nodes([CHANGE]))[CHANGE]
        assert node["status"] == "merged"
        assert node["status_changed_at"] == "2026-10-04T11:00:00Z"
        assert await graph.change_states([merged]) == 0  # already there
        assert await graph.change_states([StateChange(ITEM, "done", "x")]) == 0  # missing


def _event_node(event: object) -> object:
    from context_graph.domain.projection import event_to_node

    return event_to_node(event)  # type: ignore[arg-type]


class TestSearch:
    async def test_terms_in_text_and_list_fields(self, graph: GraphBackend) -> None:
        await graph.upsert_nodes(
            [
                _change(title="Fix refund retry", files=["refund/retry.py", "README.md"]),
                NodeWrite(
                    NodeRef("Change", "Change:acme/app|8"),
                    {"title": "Refund logs", "files": ["logs.py"], "number": 8},
                ),
                NodeWrite(NodeRef("Change", "Change:acme/app|9"), {"title": "Other", "number": 9}),
            ]
        )
        found = await graph.search_nodes("Change", ["title", "files"], ["refund", "retry.py"], 10)
        assert [(props["node_id"], hits) for props, hits in found] == [
            (CHANGE.key, 2),
            ("Change:acme/app|8", 1),
        ]
        assert len(await graph.search_nodes("Change", ["title"], ["refund"], 1)) == 1
        assert await graph.search_nodes("Change", ["title"], ["absent"], 10) == []
        assert await graph.search_nodes("Change", [], ["refund"], 10) == []

    async def test_case_substrings_numbers_ties_and_limit(self, graph: GraphBackend) -> None:
        """What a narrowed read must not change (#168)."""
        titles = [
            "REFUND Retry",
            "prerefunded",
            "Retry later",
            "refund",
            "Unrelated",
            "Refund retry",
        ]
        await graph.upsert_nodes(
            [
                NodeWrite(
                    NodeRef("Change", f"Change:acme/app|{n}"),
                    {"title": title, "files": ["Docs/REFUND.md"] if n == 4 else [], "number": n},
                )
                for n, title in enumerate(titles, start=1)
            ]
        )

        async def search(fields: list[str], terms: list[str], limit: int) -> list[tuple[str, int]]:
            found = await graph.search_nodes("Change", fields, terms, limit)
            return [(props["node_id"].rsplit("|", 1)[1], hits) for props, hits in found]

        # Most terms first, then key order; upper case and substrings match
        assert await search(["title"], ["refund", "retry"], 10) == [
            ("1", 2),
            ("6", 2),
            ("2", 1),
            ("3", 1),
            ("4", 1),
        ]
        assert await search(["title"], ["refund", "retry"], 3) == [("1", 2), ("6", 2), ("2", 1)]
        # A list item matches like a text; a number is not text
        assert await search(["files", "number"], ["refund", "4"], 10) == [("4", 1)]
        assert await search(["title", "files"], ["refund.md", "unrelated"], 10) == [
            ("4", 1),
            ("5", 1),
        ]
        assert await search(["number"], ["1"], 10) == []

    async def test_terms_are_plain_text_and_only_text_matches(self, graph: GraphBackend) -> None:
        titles = ["100% done", "snake_case name", "it's fine", "plain", "true"]
        await graph.upsert_nodes(
            [
                NodeWrite(
                    NodeRef("Change", f"Change:acme/app|{n}"),
                    {"title": title, "merged": n % 2 == 0, "number": n},
                )
                for n, title in enumerate(titles, start=1)
            ]
        )

        async def search(fields: list[str], terms: list[str]) -> list[str]:
            found = await graph.search_nodes("Change", fields, terms, 10)
            return [props["node_id"].rsplit("|", 1)[1] for props, _hits in found]

        # No wildcard, pattern or path meaning: each term is the characters it shows
        assert await search(["title"], ["%"]) == ["1"]
        assert await search(["title"], ["_"]) == ["2"]
        assert await search(["title"], ["'"]) == ["3"]
        assert await search(["title"], ["$.title"]) == []
        # A flag is not text, though a text may spell the same word
        assert await search(["title", "merged"], ["true"]) == ["5"]
        assert await search(["merged"], ["true", "false"]) == []


class TestReviewFindings:
    """Backend differences found in the phase 1 review (ADR-0018 notes)."""

    async def test_neighbors_reports_the_target_when_both_ends_are_asked(
        self, graph: GraphBackend
    ) -> None:
        await graph.upsert_nodes([_change(), NodeWrite(ITEM, {})])
        await graph.upsert_edges([EdgeWrite("IMPLEMENTS", CHANGE, ITEM)])
        for refs in ([ITEM, CHANGE], [CHANGE, ITEM]):
            (row,) = await graph.neighbors(refs, None, "both", 10)
            assert row["node_label"] == "WorkItem"

    async def test_nested_values_are_json_text_everywhere(self, graph: GraphBackend) -> None:
        await graph.upsert_nodes([_change(meta={"a": 1}, files=["x"])])
        node = (await graph.get_nodes([CHANGE]))[CHANGE]
        assert node["meta"] == '{"a":1}'
        assert node["files"] == ["x"]

    async def test_repeated_edge_writes_each_count(self, graph: GraphBackend) -> None:
        await graph.upsert_nodes([_change(), NodeWrite(ITEM, {})])
        edge = EdgeWrite("IMPLEMENTS", CHANGE, ITEM)
        assert await graph.upsert_edges([edge, edge]) == 2
        assert len(await graph.neighbors([CHANGE], None, "out", 10)) == 1

    async def test_find_nodes_is_ordered_by_key(self, graph: GraphBackend) -> None:
        refs = [NodeRef("Deployment", f"Deployment:{name}") for name in ("c", "a", "b")]
        await graph.upsert_nodes([NodeWrite(ref, {"environment": "prod"}) for ref in refs])
        found = await graph.find_nodes("Deployment", {"environment": "prod"}, 2)
        assert [n["node_id"] for n in found] == ["Deployment:a", "Deployment:b"]


class TestFindLatest:
    """to_latest is ordered in the backend, before any limit (review 3.2 and N2)."""

    async def _deployments(self, graph: GraphBackend) -> None:
        # Key order (z, a, m, b) differs from start order
        starts = {
            "z": "2026-10-01T10:00:00+00:00",
            "a": "2026-10-03T10:00:00+00:00",
            "m": "2026-10-02T10:00:00+00:00",
            "b": "2026-10-04T10:00:00+00:00",
        }
        writes = [
            NodeWrite(
                NodeRef("Deployment", f"Deployment:{name}"),
                {"environment": "prod", "artifact_id": "app:1", "started_at": started},
            )
            for name, started in starts.items()
        ]
        writes.append(
            NodeWrite(
                NodeRef("Deployment", "Deployment:staging"),
                {
                    "environment": "staging",
                    "artifact_id": "app:1",
                    "started_at": "2026-10-05T10:00:00+00:00",
                },
            )
        )
        writes.append(
            NodeWrite(
                NodeRef("Deployment", "Deployment:undated"),
                {"environment": "prod", "artifact_id": "app:1"},
            )
        )
        await graph.upsert_nodes(writes)

    async def test_the_latest_match(self, graph: GraphBackend) -> None:
        await self._deployments(graph)
        prod = {"environment": "prod", "artifact_id": "app:1"}
        latest = await graph.find_latest("Deployment", prod, "started_at", None)
        assert latest is not None
        assert latest["node_id"] == "Deployment:b"
        assert (
            await graph.find_latest("Deployment", {"environment": "dev"}, "started_at", None)
            is None
        )

    async def test_not_after_a_moment(self, graph: GraphBackend) -> None:
        await self._deployments(graph)
        prod = {"environment": "prod", "artifact_id": "app:1"}
        before = await graph.find_latest(
            "Deployment", prod, "started_at", "2026-10-03T12:00:00+00:00"
        )
        assert before is not None
        assert before["node_id"] == "Deployment:a"
        exactly = await graph.find_latest(
            "Deployment", prod, "started_at", "2026-10-02T10:00:00+00:00"
        )
        assert exactly is not None
        assert exactly["node_id"] == "Deployment:m"  # the bound is inclusive
        assert (
            await graph.find_latest("Deployment", prod, "started_at", "2026-09-30T00:00:00+00:00")
            is None
        )


class TestFindNodesMatching:
    """Many lookups of one type in one call, as a projection flush makes them (review 3.1)."""

    async def test_latest_tie_goes_to_the_greatest_key_within_one_scope(
        self, graph: GraphBackend
    ) -> None:
        moment = "2026-10-04T10:00:00+00:00"
        for key, scope in (("Run:b", "us"), ("Run:c", "eu"), ("Run:a", "us")):
            await graph.upsert_nodes(
                [NodeWrite(NodeRef("Run", key), {"scope": scope, "started_at": moment})]
            )
        latest = await graph.find_latest("Run", {"scope": "us"}, "started_at", moment)
        assert latest is not None and latest["node_id"] == "Run:b"
        assert await graph.find_latest("Run", {"scope": "us"}, "started_at", "2026-10-04") is None

    async def test_equality_is_exact_for_text_numbers_and_flags(self, graph: GraphBackend) -> None:
        """Text "7" is not the number 7; scopes repeat a business key (#167)."""
        orders = {
            "Order:us|7": {"scope": "us", "order_number": "7", "lines": 7, "open": True},
            "Order:eu|7": {"scope": "eu", "order_number": "7", "lines": 2, "open": False},
            "Order:us|8": {"scope": "us", "order_number": 7, "lines": 7, "note": 'it\'s "8"'},
        }
        await graph.upsert_nodes(
            [NodeWrite(NodeRef("Order", key), props) for key, props in orders.items()]
        )

        async def keys(equals: dict[str, object]) -> list[str]:
            return [row["node_id"] for row in await graph.find_nodes("Order", equals, 10)]

        assert await keys({"order_number": "7"}) == ["Order:eu|7", "Order:us|7"]
        assert await keys({"order_number": "7", "scope": "us"}) == ["Order:us|7"]
        assert await keys({"order_number": 7}) == ["Order:us|8"]
        assert await keys({"lines": 7}) == ["Order:us|7", "Order:us|8"]
        assert await keys({"open": True}) == ["Order:us|7"]
        assert await keys({"note": 'it\'s "8"'}) == ["Order:us|8"]
        assert await keys({"order_number": "9"}) == []
        answers = await graph.find_nodes_matching(
            "Order",
            [
                {"order_number": "7", "scope": "eu"},
                {"order_number": 7, "scope": "us"},
                {"order_number": "7", "scope": "uk"},
            ],
            10,
        )
        assert [[row["node_id"] for row in answer] for answer in answers] == [
            ["Order:eu|7"],
            ["Order:us|8"],
            [],
        ]

    async def test_each_condition_answers_like_find_nodes(self, graph: GraphBackend) -> None:
        refs = {
            name: NodeRef("Deployment", f"Deployment:{name}") for name in ("c", "a", "b", "other")
        }
        await graph.upsert_nodes(
            [
                NodeWrite(refs["c"], {"repo": "acme/app", "artifact_id": "s1"}),
                NodeWrite(refs["a"], {"repo": "acme/app", "artifact_id": "s1"}),
                NodeWrite(refs["b"], {"repo": "acme/app", "artifact_id": "s2"}),
                NodeWrite(refs["other"], {"repo": "acme/other", "artifact_id": "s1"}),
            ]
        )
        conditions = [
            {"repo": "acme/app", "artifact_id": "s1"},
            {"repo": "acme/app", "artifact_id": "none"},
            {"repo": "acme/app", "artifact_id": "s2"},
        ]
        answers = await graph.find_nodes_matching("Deployment", conditions, 10)
        assert [[n["node_id"] for n in answer] for answer in answers] == [
            ["Deployment:a", "Deployment:c"],
            [],
            ["Deployment:b"],
        ]
        for condition, answer in zip(conditions, answers, strict=True):
            assert answer == await graph.find_nodes("Deployment", condition, 10)
        limited = await graph.find_nodes_matching("Deployment", conditions[:1], 1)
        assert [n["node_id"] for n in limited[0]] == ["Deployment:a"]
        assert await graph.find_nodes_matching("Deployment", [], 10) == []


class TestCreateOnlyEdges:
    """Phase 3 review: a proposal never changes an existing link (ADR-0018 notes)."""

    async def test_existing_edge_is_left_as_it_is(self, graph: GraphBackend) -> None:
        await graph.upsert_nodes([_change(), NodeWrite(ITEM, {})])
        declared = {"link_status": "confirmed", "confidence": 1.0}
        await graph.upsert_edges([EdgeWrite("IMPLEMENTS", CHANGE, ITEM, declared)])
        proposed = {"link_status": "proposed", "confidence": 0.5}
        await graph.upsert_edges(
            [EdgeWrite("IMPLEMENTS", CHANGE, ITEM, proposed, create_only=True)]
        )
        (row,) = await graph.neighbors([CHANGE], ["IMPLEMENTS"], "out", 10)
        assert row["properties"]["link_status"] == "confirmed"
        assert row["properties"]["confidence"] == 1.0

    async def test_new_edge_is_created(self, graph: GraphBackend) -> None:
        await graph.upsert_nodes([_change(), NodeWrite(ITEM, {})])
        proposed = {"link_status": "proposed", "confidence": 0.5}
        written = await graph.upsert_edges(
            [EdgeWrite("IMPLEMENTS", CHANGE, ITEM, proposed, create_only=True)]
        )
        assert written == 1
        (row,) = await graph.neighbors([CHANGE], ["IMPLEMENTS"], "out", 10)
        assert row["properties"]["link_status"] == "proposed"


@pytest.mark.integration
async def test_spanner_grouped_search_preserves_tenant_results_and_order():
    from contextlib import AsyncExitStack
    from dataclasses import replace

    from context_graph.adapters.spanner.graph import SpannerGraphStore
    from context_graph.adapters.spanner.tenant_control import (
        TENANT_CONTROL_DDL,
        TenantFence,
        TenantFenceError,
    )
    from tests.conformance.conftest import _drop_spanner_database, _spanner_database_or_skip

    fields = {"Change": ["title"], "WorkItem": ["title"], "Incident": []}
    stores = {}
    async with AsyncExitStack() as cleanup:
        for tenant in ("east", "west"):
            database, _ = await _spanner_database_or_skip()
            cleanup.push_async_callback(_drop_spanner_database, database)
            database.update_ddl([TENANT_CONTROL_DDL]).result()
            fence = TenantFence(tenant, database.name, "active-pack", 1, "sha256:" + "a" * 64)
            fence.bootstrap(database)
            store = SpannerGraphStore(database, tenant_fence=fence)
            stores[tenant] = (database, fence, store)
            await store.upsert_nodes(
                [
                    NodeWrite(NodeRef(label, f"{label}:{n}"), {"title": "payment", "owner": tenant})
                    for label in ("Change", "ChangeComment", "WorkItem")
                    for n in (3, 2, 1)
                ]
            )
        for tenant, (database, fence, store) in stores.items():
            grouped = await store.search_node_labels(fields, ["payment"], 2)
            for label, names in fields.items():
                assert grouped[label] == await store.search_nodes(label, names, ["payment"], 2)
                if names:
                    assert [(row["node_id"], row["owner"]) for row, _ in grouped[label]] == [
                        (f"{label}:1", tenant),
                        (f"{label}:2", tenant),
                    ]
            assert await store.search_node_labels(fields, [], 2) == dict.fromkeys(fields, [])
            assert await store.search_node_labels({}, ["payment"], 2) == {}
            for limit in (0, -1):
                assert await store.search_nodes("Change", ["title"], ["payment"], limit) == []
                assert await store.search_node_labels(fields, ["payment"], limit) == dict.fromkeys(
                    fields, []
                )
            other = "west" if tenant == "east" else "east"
            wrong = SpannerGraphStore(database, tenant_fence=replace(fence, tenant_id=other))
            with pytest.raises(TenantFenceError):
                await wrong.search_node_labels(fields, ["payment"], 2)


class TestNewestNeighbors:
    """The linked node with the greatest value, wherever its key falls (#170)."""

    async def _events(self, graph: GraphBackend, hours: list[int]) -> list[NodeRef]:
        first = datetime(2026, 5, 1, tzinfo=UTC)
        refs = []
        for position, hour in enumerate(hours):
            event = make_event(
                occurred_at=first + timedelta(hours=hour), global_position=f"{position}-0"
            )
            await graph.merge_event_node(_event_node(event))
            refs.append(NodeRef("Event", str(event.event_id), "event_id"))
        return refs

    async def test_the_greatest_value_wins_not_the_first_key(self, graph: GraphBackend) -> None:
        events = await self._events(graph, [3, 9, 1, 7, 5, 2, 8])
        (lone,) = await self._events(graph, [4])
        await graph.upsert_nodes([_change(), NodeWrite(ITEM, {}), NodeWrite(OTHER_ITEM, {})])
        await graph.upsert_edges(
            [EdgeWrite("DERIVED_FROM", CHANGE, event) for event in events]
            + [EdgeWrite("DERIVED_FROM", ITEM, lone)]
        )

        rows = await graph.newest_neighbors(
            [ITEM, OTHER_ITEM, CHANGE, CHANGE], "DERIVED_FROM", "out", "Event", "occurred_at", 100
        )
        assert [(r["source_label"], r["source_key"]) for r in rows] == [
            ("Change", CHANGE.key),
            ("WorkItem", ITEM.key),
        ]
        assert [(r["target_label"], r["target_key"]) for r in rows] == [
            ("Event", events[1].key),
            ("Event", lone.key),
        ]
        newest = rows[0]
        assert newest["edge_type"] == "DERIVED_FROM" and newest["node_label"] == "Event"
        assert newest["node"]["occurred_at"].startswith("2026-05-01T09")
        assert [r["complete"] for r in rows] == [True, True]

    async def test_only_the_first_links_in_key_order_are_looked_at(
        self, graph: GraphBackend
    ) -> None:
        hours = [3, 9, 1, 7, 5, 2, 8]
        events = await self._events(graph, hours)
        await graph.upsert_nodes([_change()])
        await graph.upsert_edges([EdgeWrite("DERIVED_FROM", CHANGE, event) for event in events])
        by_key = sorted(zip(events, hours, strict=True), key=lambda pair: pair[0].key)

        async def newest(scan_limit: int) -> list[tuple[str, bool]]:
            rows = await graph.newest_neighbors(
                [CHANGE], "DERIVED_FROM", "out", "Event", "occurred_at", scan_limit
            )
            return [(r["target_key"], r["complete"]) for r in rows]

        for scan_limit in (1, 3, 6):
            looked_at = by_key[:scan_limit]
            expected = max(looked_at, key=lambda pair: pair[1])[0].key
            assert await newest(scan_limit) == [(expected, False)]
        assert await newest(7) == [(events[1].key, True)]
        assert await newest(0) == []

    async def test_equal_values_go_to_the_smallest_key(self, graph: GraphBackend) -> None:
        events = await self._events(graph, [6, 2, 6, 6])
        await graph.upsert_nodes([_change()])
        await graph.upsert_edges([EdgeWrite("DERIVED_FROM", CHANGE, event) for event in events])
        (row,) = await graph.newest_neighbors(
            [CHANGE], "DERIVED_FROM", "out", "Event", "occurred_at", 100
        )
        tied = [event.key for event, hour in zip(events, [6, 2, 6, 6], strict=True) if hour == 6]
        assert row["target_key"] == min(tied)

    async def test_incoming_links_rejected_links_and_missing_values(
        self, graph: GraphBackend
    ) -> None:
        changes = [NodeRef("Change", f"Change:acme/app|{n}") for n in range(5)]
        opened = ["2026-01-03", "2026-01-09", None, "2026-01-05", 20260131]
        await graph.upsert_nodes(
            [NodeWrite(ITEM, {}), NodeWrite(OTHER_ITEM, {})]
            + [
                NodeWrite(change, {} if value is None else {"opened": value})
                for change, value in zip(changes, opened, strict=True)
            ]
        )
        await graph.upsert_edges(
            [EdgeWrite("IMPLEMENTS", changes[0], ITEM)]
            + [EdgeWrite("IMPLEMENTS", changes[1], ITEM, {"link_status": "rejected"})]
            + [EdgeWrite("IMPLEMENTS", change, ITEM) for change in changes[2:]]
            + [EdgeWrite("REVIEWS", changes[1], ITEM)]
            + [EdgeWrite("IMPLEMENTS", changes[2], OTHER_ITEM)]
        )

        rows = await graph.newest_neighbors(
            [ITEM, OTHER_ITEM], "IMPLEMENTS", "in", "Change", "opened", 100
        )
        # The rejected link and the number are passed over; text values compare as text.
        assert [(r["source_key"], r["target_key"]) for r in rows] == [
            (changes[3].key, ITEM.key),
            (changes[2].key, OTHER_ITEM.key),
        ]
        assert rows[0]["node_label"] == "Change" and rows[0]["node"]["opened"] == "2026-01-05"
        assert (
            await graph.newest_neighbors([ITEM], "IMPLEMENTS", "out", "Change", "opened", 9) == []
        )
        assert (
            await graph.newest_neighbors([ITEM], "IMPLEMENTS", "in", "WorkItem", "opened", 9) == []
        )

    async def test_no_usable_neighbour_among_the_links_looked_at(self, graph: GraphBackend) -> None:
        changes = [NodeRef("Change", f"Change:acme/app|{n}") for n in range(4)]
        await graph.upsert_nodes(
            [NodeWrite(ITEM, {}), NodeWrite(OTHER_ITEM, {})]
            + [
                NodeWrite(change, {"opened": f"2026-01-0{n + 1}"})
                for n, change in enumerate(changes)
            ]
        )
        await graph.upsert_edges(
            [
                EdgeWrite("IMPLEMENTS", change, ITEM, {"link_status": "rejected"})
                for change in changes[:2]
            ]
            + [EdgeWrite("IMPLEMENTS", change, ITEM) for change in changes[2:]]
            + [EdgeWrite("IMPLEMENTS", changes[0], OTHER_ITEM, {"link_status": "rejected"})]
        )

        async def newest(scan_limit: int) -> list[tuple[object, object, bool]]:
            rows = await graph.newest_neighbors(
                [ITEM, OTHER_ITEM], "IMPLEMENTS", "in", "Change", "opened", scan_limit
            )
            return [(r["target_key"], r["source_key"], r["complete"]) for r in rows]

        # Only rejected links were looked at, and more exist: reported, with no neighbour.
        (row,) = await graph.newest_neighbors([ITEM], "IMPLEMENTS", "in", "Change", "opened", 2)
        assert row["node"] is None and row["node_label"] == "Change"
        assert await newest(2) == [(ITEM.key, None, False)]
        assert await newest(3) == [(ITEM.key, changes[2].key, False)]
        # Every link looked at: an answer for one, and no row where none is usable.
        assert await newest(4) == [(ITEM.key, changes[3].key, True)]

    async def test_values_that_are_not_text_all_count_as_empty(self, graph: GraphBackend) -> None:
        changes = [NodeRef("Change", f"Change:acme/app|{n}") for n in range(4)]
        values: list[object] = [9.5, True, None, 20261231]
        await graph.upsert_nodes(
            [NodeWrite(ITEM, {})]
            + [
                NodeWrite(change, {} if value is None else {"opened": value})
                for change, value in zip(changes, values, strict=True)
            ]
        )
        await graph.upsert_edges([EdgeWrite("IMPLEMENTS", change, ITEM) for change in changes])
        (row,) = await graph.newest_neighbors([ITEM], "IMPLEMENTS", "in", "Change", "opened", 10)
        assert (row["source_key"], row["complete"]) == (changes[0].key, True)
        await graph.upsert_nodes([NodeWrite(changes[3], {"opened": ""})])
        (row,) = await graph.newest_neighbors([ITEM], "IMPLEMENTS", "in", "Change", "opened", 10)
        assert row["source_key"] == changes[0].key
        await graph.upsert_nodes([NodeWrite(changes[2], {"opened": "2026"})])
        (row,) = await graph.newest_neighbors([ITEM], "IMPLEMENTS", "in", "Change", "opened", 10)
        assert row["source_key"] == changes[2].key
