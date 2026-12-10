"""Text search through the pack selection view reads matches, and answers as before (#168)."""

from __future__ import annotations

from context_graph.adapters.composed_reads import ComposedReadView, ReadScope
from context_graph.adapters.graph_ops import score_node_matches
from context_graph.adapters.memory.graph import MemoryGraphStore

SCOPE = ReadScope(
    "text-search-test",
    frozenset({"Supplier"}),
    frozenset(),
    (("Supplier", "node_id"), ("Invoice", "node_id")),
)
FIELDS = ["name", "tags", "node_id"]


def _suppliers() -> list[tuple[tuple[str, str], dict]]:
    names = [
        "Kestrel Fasteners",
        "KESTREL fasteners and fixings",
        "Lumen Optics",
        "kestrel",
        "Fasteners Direct",
        "Northwind",
        "Kestrel Fasteners",  # a tie on name and hits, ordered by key
        "İstanbul Demir",
    ]
    rows = []
    for index, name in enumerate(names):
        node_id = f"Supplier:us|S-{index:03d}"
        tags = ["Preferred", "fasteners"] if index % 3 == 0 else [index, "bulk"]
        rows.append((("Supplier", node_id), {"node_id": node_id, "name": name, "tags": tags}))
    # A stale row: stored under one key, naming another. The view never shows it.
    rows.append((("Supplier", "Supplier:us|S-900"), {"node_id": "elsewhere", "name": "Kestrel"}))
    return rows


async def test_answers_equal_a_full_read_of_what_the_view_can_see():
    graph = MemoryGraphStore()
    await graph._upsert_nodes(
        [*_suppliers(), (("Invoice", "Invoice:1"), {"node_id": "Invoice:1", "name": "kestrel"})]
    )
    view = ComposedReadView(graph, SCOPE)
    visible = await view._find_nodes("Supplier", {})
    assert len(visible) == 8
    for terms in (
        ["kestrel"],
        ["kestrel", "fasteners"],
        ["fasteners", "bulk", "optics"],
        ["s-00"],
        ["preferred"],
        ["İstanbul".lower()],
        ["absent"],
    ):
        for limit in (1, 2, 3, 100):
            assert await view.search_nodes("Supplier", FIELDS, terms, limit) == score_node_matches(
                "Supplier", visible, FIELDS, terms, limit
            )
    assert await view.search_nodes("Invoice", ["name"], ["kestrel"], 5) == []


async def test_only_candidate_rows_are_read_again_by_key():
    graph = MemoryGraphStore()
    await graph._upsert_nodes(_suppliers())
    read_keys: list[int] = []
    original = graph.read_keyed_nodes

    async def counted(keys):
        read_keys.append(len(keys))
        return await original(keys)

    async def candidates(label, fields, terms):
        return [props for (_label, _id), props in _suppliers() if "Lumen" in props["name"]]

    graph.read_keyed_nodes = counted  # type: ignore[method-assign]
    graph.read_search_rows = candidates  # type: ignore[method-assign]
    rows = await ComposedReadView(graph, SCOPE).search_nodes("Supplier", FIELDS, ["optics"], 5)
    assert [props["name"] for props, _hits in rows] == ["Lumen Optics"]
    assert read_keys == [1]
