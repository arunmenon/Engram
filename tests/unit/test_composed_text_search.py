"""Text search through the pack selection view reads matches, and answers as before (#168)."""

from __future__ import annotations

from context_graph.adapters.composed_reads import ComposedReadView, ReadScope
from context_graph.adapters.graph_ops import score_node_matches
from context_graph.adapters.memory.graph import MemoryGraphStore
from context_graph.ports.pack_graph import GroupedLabelSearch

SCOPE = ReadScope(
    "text-search-test",
    frozenset({"Supplier", "Receipt"}),
    frozenset(),
    (("Supplier", "node_id"), ("Invoice", "node_id"), ("Receipt", "node_id")),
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


async def _graph() -> MemoryGraphStore:
    graph = MemoryGraphStore()
    await graph._upsert_nodes(
        [
            *_suppliers(),
            (("Invoice", "Invoice:1"), {"node_id": "Invoice:1", "name": "kestrel"}),
            (("Receipt", "Receipt:1"), {"node_id": "Receipt:1", "name": "Kestrel delivery"}),
        ]
    )
    return graph


async def test_answers_equal_a_full_read_of_what_the_view_can_see():
    view = ComposedReadView(await _graph(), SCOPE)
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
            expected = score_node_matches("Supplier", visible, FIELDS, terms, limit)
            assert await view.search_nodes("Supplier", FIELDS, terms, limit) == expected
            grouped = await view.search_node_labels(
                {"Supplier": FIELDS, "Invoice": ["name"], "Receipt": ["name"], "Order": []},
                terms,
                limit,
            )
            assert grouped["Supplier"] == expected
            assert grouped["Invoice"] == [] and grouped["Order"] == []
            assert [props["node_id"] for props, _hits in grouped["Receipt"]] == (
                ["Receipt:1"] if "kestrel" in terms else []
            )
    assert await view.search_nodes("Invoice", ["name"], ["kestrel"], 5) == []


async def test_the_view_is_a_grouped_search_so_types_share_a_read():
    assert isinstance(ComposedReadView(await _graph(), SCOPE), GroupedLabelSearch)


async def test_the_graph_is_asked_for_these_fields_and_terms_and_only_its_candidates_are_reread():
    graph = await _graph()
    asked: list[tuple[dict, list[str]]] = []
    reread: list[list[tuple[str, str]]] = []
    original = graph.read_keyed_nodes

    async def counted(keys):
        reread.append(list(keys))
        return await original(keys)

    async def candidates(fields, terms):
        asked.append((fields, terms))
        by_id = {key[1]: props for key, props in _suppliers()}
        return [
            ("Supplier", by_id["Supplier:us|S-002"]),
            ("Supplier", by_id["Supplier:us|S-900"]),  # stale: must not be shown
            ("Supplier", by_id["Supplier:us|S-002"]),  # the same row twice
            ("Invoice", {"node_id": "Invoice:1", "name": "optics"}),  # outside the selection
            ("Supplier", {"name": "optics, no key"}),
        ]

    graph.read_keyed_nodes = counted  # type: ignore[method-assign]
    graph.read_search_rows = candidates  # type: ignore[method-assign]
    view = ComposedReadView(graph, SCOPE)
    grouped = await view.search_node_labels(
        {"Supplier": FIELDS, "Invoice": ["name"], "Receipt": []}, ["optics", "kestrel"], 1
    )
    assert asked == [({"Supplier": FIELDS}, ["optics", "kestrel"])]
    assert reread == [[("Supplier", "Supplier:us|S-002"), ("Supplier", "elsewhere")]]
    assert [props["name"] for props, _hits in grouped["Supplier"]] == ["Lumen Optics"]
    assert grouped["Invoice"] == [] and grouped["Receipt"] == []


async def test_no_candidates_means_no_second_read():
    graph = await _graph()
    reread: list[int] = []

    async def counted(keys):
        reread.append(len(keys))
        return {}

    async def none(fields, terms):
        return []

    graph.read_keyed_nodes = counted  # type: ignore[method-assign]
    graph.read_search_rows = none  # type: ignore[method-assign]
    view = ComposedReadView(graph, SCOPE)
    assert await view.search_nodes("Supplier", FIELDS, ["absent"], 5) == []
    assert await view.search_nodes("Supplier", FIELDS, [], 5) == []
    assert await view.search_nodes("Supplier", [], ["kestrel"], 5) == []
    assert reread == []
