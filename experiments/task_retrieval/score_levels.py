"""Score the stored answers at three levels of strictness, for every arm.

``score.py`` credits an answer only when it returns the exact event the key
names. In agent traces the same fact is repeated by neighbouring events of one
session (request, tool call, tool result, reply), and a graph record points to
whichever of those events it was extracted from. This script keeps the frozen
key and reports, for the first five results of each arm:

- ``exact``: every required evidence group has its exact event (as score.py);
- ``session``: every required group has an event from the same session;
- ``record``: every record the key gives as the answer is among the first five
  records returned (matched by the ledger's identifier).

It also reports each measure for the questions whose answer records exist in
the extracted graph, so extraction gaps are not counted against retrieval.

Prints and writes aggregate counts only.
"""

from __future__ import annotations

import json
from math import sqrt
from typing import Any

from compare_ledger import ledger_identifier
from pipeline import HERE
from score import ARMS, assemble, choose

TOP = 5


def session_of_events() -> dict[str, str]:
    sessions: dict[str, str] = {}
    with (HERE / "inputs" / "events.jsonl").open() as lines:
        for line in lines:
            event = json.loads(line)
            source = event.get("payload", {}).get("source_event_id")
            if source:
                sessions[source] = event["session_id"]
    return sessions


def identifiers_in_graph() -> set[str]:
    graph = json.loads((HERE / "out" / "graph.json").read_text())
    return {
        ledger_identifier(label, node_id)
        for label, node_id, _ in graph["nodes"]
        if label != "Event"
    }


def record_identifiers(entry: dict[str, Any], arm: str) -> list[str]:
    records, _ = choose(entry, arm)
    found: list[str] = []
    for result in records:
        if not result or result["status"] != 200:
            continue
        for node_id in result["ranked"]:
            identifier = ledger_identifier(node_id.split(":", 1)[0], node_id)
            if identifier not in found:
                found.append(identifier)
    return found


def interval(hits: int, total: int) -> float | None:
    """Half-width of the 95% interval for a share (normal approximation)."""
    if not total:
        return None
    share = hits / total
    return round(1.96 * sqrt(share * (1 - share) / total), 3)


def main() -> None:
    questions = json.loads((HERE / "inputs" / "questions.json").read_text())
    key = json.loads((HERE / "inputs" / "answer-key.json").read_text())
    raw = json.loads((HERE / "out" / "retrieval.json").read_text())["questions"]
    sessions = session_of_events()
    in_graph = identifiers_in_graph()

    slices: dict[str, list[str]] = {}
    answer_ids: dict[str, list[str]] = {}
    for question in questions:
        question_id = question["id"]
        entry = key[question_id]
        answer_ids[question_id] = [part.strip().lower() for part in entry["answer"].split(", ")]
        present = all(identifier in in_graph for identifier in answer_ids[question_id])
        style, _, _ = question["group"].partition("/")
        reach = "cross_ontology" if len(entry["ontologies"]) > 1 else "single_ontology"
        split = question["split"]
        names = [split, f"{split}/{reach}", f"{split}/{question['scope']}", f"{split}/{style}"]
        names += [f"{split}/{reach}/{question['scope']}"]
        if present:
            names += [f"{name}/answer_in_graph" for name in names]
        for name in names:
            slices.setdefault(name, []).append(question_id)

    report: dict[str, Any] = {
        "top": TOP,
        "slices": {n: len(i) for n, i in slices.items()},
        "arms": {},
    }
    for arm in ARMS:
        hits: dict[str, dict[str, bool]] = {}
        for question in questions:
            question_id = question["id"]
            entry = key[question_id]
            groups = [set(group) for group in entry["required_evidence_groups"]]
            measures = {}
            for order in ("events_only", "records_first", "events_first"):
                response, _ = assemble(raw[question_id], arm, order)
                top = response["ranked_evidence_ids"][:TOP]
                top_sessions = {sessions.get(evidence) for evidence in top}
                measures[f"exact|{order}"] = all(group & set(top) for group in groups)
                measures[f"session|{order}"] = all(
                    {sessions.get(evidence) for evidence in group} & top_sessions
                    for group in groups
                )
            returned = record_identifiers(raw[question_id], arm)
            measures["record"] = all(i in returned[:TOP] for i in answer_ids[question_id])
            measures["record_any_rank"] = all(i in returned for i in answer_ids[question_id])
            hits[question_id] = measures
        block = {}
        for name, ids in slices.items():
            block[name] = {
                measure: {
                    "hits": (count := sum(hits[i][measure] for i in ids)),
                    "share": round(count / len(ids), 3),
                    "plus_minus": interval(count, len(ids)),
                }
                for measure in hits[ids[0]]
            }
        report["arms"][arm] = block
    (HERE / "out" / "score-levels.json").write_text(json.dumps(report, indent=1) + "\n")

    columns = [
        "exact|events_only",
        "session|events_only",
        "exact|records_first",
        "session|records_first",
        "record",
        "record_any_rank",
    ]
    lines = []
    for name in sorted(slices):
        lines += [
            f"### {name} (n={len(slices[name])})",
            "",
            "| Arm | " + " | ".join(columns) + " |",
            "|---|" + "---|" * len(columns),
        ]
        for arm in ARMS:
            cells = [f"{report['arms'][arm][name][c]['share']:.3f}" for c in columns]
            lines.append(f"| {arm} | " + " | ".join(cells) + " |")
        lines.append("")
    (HERE / "out" / "score-levels.md").write_text("\n".join(lines))
    print(json.dumps(report["slices"], indent=1))


if __name__ == "__main__":
    main()
