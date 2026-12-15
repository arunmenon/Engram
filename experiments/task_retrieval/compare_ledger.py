"""Compare the records and links Engram extracted with the simulator's ledger.

The ledger is what the simulated business systems hold after the run: every
record a tool call wrote and every link between two records. The graph is what
Engram built from the traces alone. This reports, per record kind and per link
type, how many ledger entries the graph holds, how many it misses and how many
graph entries have no ledger counterpart.

Ledger records that no trace wrote (the staff directory the run starts with)
are counted apart: the traces only mention them.

Run after ``ingest.py``: ``EXPERIMENT_DATASET=simulation_company python compare_ledger.py``
"""

from __future__ import annotations

import json
from collections import Counter, defaultdict
from typing import TYPE_CHECKING

from pipeline import HERE

if TYPE_CHECKING:
    from pathlib import Path

GRAPH_LABEL = {"Incident": "R01Incident", "Deal": "R01Deal", "Handoff": "R01Handoff"}
LEDGER_KIND = {label: kind for kind, label in GRAPH_LABEL.items()}


def ledger_identifier(label: str, node_id: str) -> str:
    """The ledger's identifier for a graph record, from the record's key."""
    key = node_id.split(":", 1)[1] if ":" in node_id else node_id
    parts = key.split("|")
    if label == "Change" and len(parts) == 2:
        key = f"{parts[0]}#{parts[1]}"
    elif label == "Release" and len(parts) == 2:
        key = f"{parts[0]}@{parts[1]}"
    elif label == "Deployment" and len(parts) >= 2:
        key = parts[1]
    elif label in ("R01Deal", "R01Handoff", "R01Incident", "Review"):
        key = parts[-1]
    return key.lower()


def share(part: int, whole: int) -> float | None:
    return round(part / whole, 4) if whole else None


def main(graph_path: Path | None = None, report_path: Path | None = None) -> None:
    ledger = json.loads((HERE / "inputs" / "ledger.json").read_text())["records"]
    ledger = ledger if isinstance(ledger, list) else list(ledger.values())
    graph = json.loads((graph_path or HERE / "out" / "graph.json").read_text())

    ledger_ids: dict[str, set[str]] = defaultdict(set)
    written_in_traces: dict[str, set[str]] = defaultdict(set)
    ledger_links: dict[str, set[tuple[str, str]]] = defaultdict(set)
    for record in ledger:
        identifier = record["id"].lower()
        ledger_ids[record["kind"]].add(identifier)
        if any(change["event"] for change in record["history"]):
            written_in_traces[record["kind"]].add(identifier)
        for link in record["links"]:
            ledger_links[link["type"]].add((identifier, link["to"].lower()))

    graph_ids: dict[str, set[str]] = defaultdict(set)
    for label, node_id, _properties in graph["nodes"]:
        kind = LEDGER_KIND.get(label, label)
        graph_ids[kind].add(ledger_identifier(label, node_id))
    graph_links: dict[str, set[tuple[str, str]]] = defaultdict(set)
    other_graph_links: Counter[str] = Counter()
    for source_label, source_id, link_type, target_label, target_id in graph["edges"]:
        if source_label == "Event" or target_label == "Event":
            continue
        pair = (
            ledger_identifier(source_label, source_id),
            ledger_identifier(target_label, target_id),
        )
        if link_type in ledger_links:
            graph_links[link_type].add(pair)
        else:
            other_graph_links[f"{source_label} -{link_type}-> {target_label}"] += 1

    records = {}
    for kind in sorted(ledger_ids):
        written, found = written_in_traces[kind], graph_ids.get(kind, set())
        records[kind] = {
            "ledger": len(ledger_ids[kind]),
            "ledger_written_in_traces": len(written),
            "graph": len(found),
            "written_and_in_graph": len(written & found),
            "written_and_missing": len(written - found),
            "share_of_written_found": share(len(written & found), len(written)),
            "in_graph_but_only_mentioned": len((ledger_ids[kind] - written) & found),
            "in_graph_not_in_ledger": len(found - ledger_ids[kind]),
        }
    links = {}
    for link_type in sorted(ledger_links):
        expected, found = ledger_links[link_type], graph_links.get(link_type, set())
        links[link_type] = {
            "ledger": len(expected),
            "graph": len(found),
            "in_both": len(expected & found),
            "missing": len(expected - found),
            "share_found": share(len(expected & found), len(expected)),
            "in_graph_not_in_ledger": len(found - expected),
        }
    graph_only_kinds = {
        kind: len(found)
        for kind, found in sorted(graph_ids.items())
        if kind not in ledger_ids and kind not in ("Event", "OntologyState")
    }
    totals = {
        "records_written": sum(entry["ledger_written_in_traces"] for entry in records.values()),
        "records_found": sum(entry["written_and_in_graph"] for entry in records.values()),
        "records_not_in_ledger": sum(entry["in_graph_not_in_ledger"] for entry in records.values()),
        "links_in_ledger": sum(entry["ledger"] for entry in links.values()),
        "links_found": sum(entry["in_both"] for entry in links.values()),
        "links_not_in_ledger": sum(entry["in_graph_not_in_ledger"] for entry in links.values()),
    }
    report = {
        "totals": totals,
        "records": records,
        "links": links,
        "graph_record_kinds_the_ledger_does_not_have": graph_only_kinds,
        "graph_link_types_the_ledger_does_not_have": dict(sorted(other_graph_links.items())),
    }
    report_path = report_path or HERE / "out" / "ledger-comparison.json"
    report_path.write_text(json.dumps(report, indent=1) + "\n")
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
