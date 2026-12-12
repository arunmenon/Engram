"""Score every arm against the frozen answer key: ``out/scores.json`` and ``out/results.md``.

For each question and arm, ranked evidence is assembled from the raw answers of
``retrieve.py``: the source events of the records the record search returned,
and the events the event search returned. Three orders are scored
(``events_only``, ``records_first``, ``events_first``); pick one on the
development questions and read the held-out numbers for it.

Grades come from ``grade_retrieval_evidence.py`` (nDCG@5, required evidence in
the top 5, and whether answering or abstaining was right). Routing accuracy of
each decision model is scored against the key's ontology, task and intent labels.

Run: ``python experiments/task_retrieval/score.py``
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from statistics import mean, median
from typing import Any

from grade_retrieval_evidence import grade_question, summarize
from pipeline import HERE, ROOT

PROVIDERS = ("jev", "openai")
ORDERS = ("events_only", "records_first", "events_first")
FIXED_INTENTS = ("why", "when", "what", "related", "general", "who_is", "how_does")
SETTINGS = ("ontology", "task", "task-top", "capability", "capability-top", "task+intent")
FIELD = {
    "task": "records_task",
    "task-top": "records_task_top",
    "capability": "records_capability",
    "capability-top": "records_capability_top",
    "task+intent": "records_task",
}
ARMS = [
    "baseline",
    *[f"{provider}:{setting}" for provider in PROVIDERS for setting in SETTINGS],
    "label:task",
    "label:capability",
    *[f"fixed:{intent}" for intent in FIXED_INTENTS],
]


def _ok(result: dict[str, Any] | None) -> bool:
    return bool(result) and result["status"] == 200


def choose(entry: dict[str, Any], arm: str) -> tuple[list[dict[str, Any]], dict[str, Any] | None]:
    """The record answers (in order) and the event answer an arm uses."""
    base = entry["baseline"]
    records, events = [base["records"]], base["events"]
    kind, _, setting = arm.partition(":")
    if kind == "fixed":
        events = entry["fixed"][setting]
    elif kind == "label":
        field = "records_capability" if setting == "capability" else "records_task"
        if entry["label"].get(field):
            records = entry["label"][field]
    elif kind in PROVIDERS and entry[kind].get("state") == "scored":
        chosen = entry[kind]
        if chosen["records_ontology"] is not None:
            records = [chosen["records_ontology"]]
        if setting in FIELD and chosen.get(FIELD[setting]):
            records = chosen[FIELD[setting]]
        if setting.endswith("intent") and chosen["events_intent"] is not None:
            events = chosen["events_intent"]
    return records, events


def assemble(entry: dict[str, Any], arm: str, order: str) -> tuple[dict[str, Any], dict[str, Any]]:
    records, events = choose(entry, arm)
    from_events = list(events["ranked"]) if _ok(events) else []
    from_records = [
        source
        for result in records
        if _ok(result)
        for record in result["ranked"]
        if (source := result["source_events"].get(record))
    ]
    ranked = {
        "events_only": from_events,
        "records_first": from_records + from_events,
        "events_first": from_events + from_records,
    }[order]
    ranked = list(dict.fromkeys(ranked))
    calls = [*records, *([events] if events else [])]
    response = {
        "ranked_evidence_ids": ranked,
        "citation_ids": ranked[:5],
        "unauthorized_evidence_ids": [],
        "outcome": "answer" if ranked else "abstain",
    }
    return response, {
        "latency_ms": round(sum(call["elapsed_ms"] for call in calls), 1),
        "failed_calls": sum(call["status"] != 200 for call in calls),
        "records_returned": sum(len(result["ranked"]) for result in records if _ok(result)),
        "links_followed": sum(len(result["edges"]) for result in records if _ok(result)),
    }


def capability_routing(scored: list, key: dict, capability_of: dict, known: set) -> dict:
    """L3: how often the best-scored capability is one the key's labels sit under."""

    def labelled(question_id: str) -> list[str]:
        names = [capability_of.get(t, t) for t in key[question_id]["tasks"]]
        return [name for name in dict.fromkeys(names) if name in known]

    has = [d for d in scored if labelled(d["id"])]
    none = [d for d in scored if not labelled(d["id"])]
    top = {d["id"]: (d.get("ranked_capabilities") or [[0.0, None]])[0] for d in scored}
    return {
        "top_capability_is_labelled": f"{sum(top[d['id']][1] in labelled(d['id']) for d in has)}/{len(has)}",
        "top_capability_labelled_and_selected": f"{sum(top[d['id']][1] in labelled(d['id']) and top[d['id']][0] >= 0.70 for d in has)}/{len(has)}",
        "selected_a_capability_when_none_fits": f"{sum(top[d['id']][0] >= 0.70 for d in none)}/{len(none)}",
    }


def routing_accuracy(decisions: list[dict[str, Any]], key: dict[str, Any], ids: list[str]) -> dict:
    bindings = json.loads((ROOT / "inputs" / "taxonomy" / "ontology-bindings-v2.json").read_text())
    capability_of = {entry["task"]: entry["tree"][2] for entry in bindings["tasks"]}
    catalogue = json.loads((HERE / "out" / "catalogue.json").read_text())
    known_capabilities = {c for entries in catalogue["capabilities"].values() for c in entries}
    report = {}
    for provider in PROVIDERS:
        rows = {d["id"]: d for d in decisions if d["provider"] == provider and d["id"] in ids}
        scored = [d for d in rows.values() if d["state"] == "scored"]
        with_ontology = [
            d
            for d in scored
            if key[d["id"]]["ontologies"] and key[d["id"]]["ontology_scope"] != "none"
        ]
        with_task = [d for d in scored if key[d["id"]]["tasks"]]
        without_task = [d for d in scored if not key[d["id"]]["tasks"]]
        with_intent = [d for d in scored if key[d["id"]]["shared_intents"]]
        report[provider] = {
            "questions": len(ids),
            "scored": len(scored),
            "top_ontology_correct": f"{sum(bool(d['domains']) and d['domains'][0] in key[d['id']]['ontologies'] for d in with_ontology)}/{len(with_ontology)}",
            "ontology_set_exact": f"{sum(set(d['domains']) == set(key[d['id']]['ontologies']) for d in with_ontology)}/{len(with_ontology)}",
            "chose_a_task": f"{sum(bool(d['chosen_tasks']) for d in with_task)}/{len(with_task)}",
            "top_task_is_a_labelled_task": f"{sum(bool(d['chosen_tasks']) and d['chosen_tasks'][0] in key[d['id']]['tasks'] for d in with_task)}/{len(with_task)}",
            "top_task_is_the_first_label": f"{sum(bool(d['chosen_tasks']) and d['chosen_tasks'][0] == key[d['id']]['tasks'][0] for d in with_task)}/{len(with_task)}",
            "chose_a_task_when_none_fits": f"{sum(bool(d['chosen_tasks']) for d in without_task)}/{len(without_task)}",
            **capability_routing(scored, key, capability_of, known_capabilities),
            "shared_intent_is_a_label": f"{sum(d['shared_intent'] in key[d['id']]['shared_intents'] for d in with_intent)}/{len(with_intent)}",
        }
    return report


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--retrieval", type=Path, default=HERE / "out" / "retrieval.json")
    parser.add_argument("--out", type=Path, default=HERE / "out")
    args = parser.parse_args()
    questions = json.loads((HERE / "inputs" / "questions.json").read_text())
    key = json.loads((HERE / "inputs" / "answer-key.json").read_text())
    decisions = json.loads((HERE / "out" / "decisions.json").read_text())
    stored = json.loads(args.retrieval.read_text())
    raw = stored["questions"]
    slices: dict[str, list[str]] = {}
    for question in questions:
        for name in (
            question["split"],
            f"{question['split']}/{question['group']}",
            f"{question['split']}/{question['scope']}",
        ):
            slices.setdefault(name, []).append(question["id"])
        # Answerable questions by how many ontologies the key says the answer needs
        if key[question["id"]]["expected_outcome"] == "answer":
            several = len(key[question["id"]]["ontologies"]) > 1
            scope = "cross_ontology" if several else "single_ontology"
            slices.setdefault(f"{question['split']}/{scope}", []).append(question["id"])
    scores: dict[str, Any] = {"run": stored["run"], "routing": {}, "retrieval": {}}
    for split in ("development", "held_out"):
        scores["routing"][split] = routing_accuracy(decisions, key, slices[split])
    for order in ORDERS:
        for arm in ARMS:
            graded, calls = {}, {}
            for question in questions:
                response, extra = assemble(raw[question["id"]], arm, order)
                graded[question["id"]] = grade_question(key[question["id"]], response)
                calls[question["id"]] = extra
            block = {}
            for name, ids in slices.items():
                summary = summarize([graded[i] for i in ids])
                latencies = [calls[i]["latency_ms"] for i in ids]
                summary.update(
                    {
                        "median_latency_ms": round(median(latencies), 1),
                        "mean_latency_ms": round(mean(latencies), 1),
                        "max_latency_ms": max(latencies),
                        "failed_calls": sum(calls[i]["failed_calls"] for i in ids),
                        "questions_with_records": sum(
                            calls[i]["records_returned"] > 0 for i in ids
                        ),
                        "questions_with_links": sum(calls[i]["links_followed"] > 0 for i in ids),
                    }
                )
                block[name] = summary
            scores["retrieval"][f"{order}|{arm}"] = block
    args.out.mkdir(exist_ok=True)
    (args.out / "scores.json").write_text(json.dumps(scores, indent=1) + "\n")

    def cell(value: float | None) -> str:
        return "n/a" if value is None else f"{value:.3f}"

    lines = [
        f"Backend: {stored['run'].get('backend')}. Ontology version: {stored['run'].get('ontology_version')}.",
        "",
    ]
    for split in ("development", "held_out"):
        for order in ORDERS:
            lines += [
                f"### {split}, {order}",
                "",
                "| Arm | nDCG@5 | Required evidence in top 5 | All required in top 5 | Right to answer or abstain | Median ms | Failed calls |",
                "|---|---|---|---|---|---|---|",
            ]
            for arm in ARMS:
                s = scores["retrieval"][f"{order}|{arm}"][split]
                lines.append(
                    f"| {arm} | {cell(s['ndcg_at_5'])} | {cell(s['required_evidence_recall_at_5'])} | {cell(s['all_required_evidence_at_5'])} | {cell(s['outcome_matches'])} | {s['median_latency_ms']} | {s['failed_calls']} |"
                )
            lines.append("")
    for split in ("development", "held_out"):
        counts = {
            scope: len(slices.get(f"{split}/{scope}", []))
            for scope in ("single_ontology", "cross_ontology")
        }
        lines += [
            f"### {split}, records_first, by how many ontologies the answer needs",
            "",
            f"| Arm | nDCG@5 single ({counts['single_ontology']}) | Required in top 5 single | nDCG@5 cross ({counts['cross_ontology']}) | Required in top 5 cross |",
            "|---|---|---|---|---|",
        ]  # fmt: skip
        for arm in ARMS:
            block = scores["retrieval"][f"records_first|{arm}"]
            one, many = (
                block.get(f"{split}/single_ontology", {}),
                block.get(f"{split}/cross_ontology", {}),
            )
            lines.append(
                f"| {arm} | {cell(one.get('ndcg_at_5'))} | {cell(one.get('required_evidence_recall_at_5'))} | {cell(many.get('ndcg_at_5'))} | {cell(many.get('required_evidence_recall_at_5'))} |"
            )
        lines.append("")
    (args.out / "results.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines[: 2 + 3 * (len(ARMS) + 4)]))


if __name__ == "__main__":
    main()
