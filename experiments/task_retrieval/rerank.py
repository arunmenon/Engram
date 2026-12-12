"""Compare ways of ordering the unrouted search's evidence: ``out/rerank.json``.

Every strategy orders the same items: the records ``candidates.py`` fetched
(as their source events) followed by the session's event-search results.

  engine           the order Engram returned (the baseline)
  capability:<p>   records that match provider p's capabilities first, weighted
                   by the capability's score (no extra request)
  path:<p>         records reached from the starting record over the links of
                   p's capabilities first (no extra request)
  model:<p>        provider p grades every item against the question (one extra
                   request per question)
  hybrid:<p>       capability match plus the model's grade
  ideal            best possible order of the same items (needs the answer key)

Run: ``python experiments/task_retrieval/rerank.py --max-new-requests N``
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from statistics import mean, median

from decision_payloads import decision_input
from grade_retrieval_evidence import grade_question, summarize

from pipeline import HERE, load_events
from route import Receipts, load_credential_file

PROVIDERS = ("jev", "openai")
EVENTS_GRADED = 10
ASK = "Would a correct, complete answer to the request cite this item? "


def bare(name: str) -> str:
    return name.split(":")[-1]


def describe(kind: str, fields: dict) -> str:
    shown = {
        k: v
        for k, v in fields.items()
        if k not in ("source_event_id", "head_sha", "merge_sha", "files", "body")
    }
    return f"{ASK}{kind}: {json.dumps(shown, ensure_ascii=False, separators=(', ', ': '))[:400]}"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--max-new-requests", type=int, default=0)
    parser.add_argument("--credential-file", type=Path)
    args = parser.parse_args()
    if args.credential_file:
        load_credential_file(args.credential_file)
    questions = json.loads((HERE / "inputs" / "questions.json").read_text())
    key = json.loads((HERE / "inputs" / "answer-key.json").read_text())
    candidates = json.loads((HERE / "out" / "candidates.json").read_text())["questions"]
    retrieval = json.loads((HERE / "out" / "retrieval.json").read_text())["questions"]
    decisions = {
        (d["id"], d["provider"]): d
        for d in json.loads((HERE / "out" / "decisions.json").read_text())
    }
    catalogue = json.loads((HERE / "out" / "catalogue.json").read_text())["capabilities"]
    bindings = {name: entry for entries in catalogue.values() for name, entry in entries.items()}
    events = {e["payload"]["source_event_id"]: e for e in load_events()}
    receipts = Receipts(HERE / "cache" / "provider-receipts.jsonl", args.max_new_requests)

    graded: dict[str, dict[str, dict]] = {}
    cost: dict[str, list[dict]] = {}
    for question in questions:
        qid = question["id"]
        entry = candidates[qid]
        records = [r for r in entry["records"] if r["source_event"]]
        event_answer = retrieval[qid]["baseline"]["events"]
        event_ids = event_answer["ranked"] if event_answer and event_answer["status"] == 200 else []
        items = [{"evidence": r["source_event"], "record": r} for r in records]
        seen = {item["evidence"] for item in items}
        items += [{"evidence": e, "record": None} for e in event_ids if e not in seen]
        seeds = set(entry["seeds"])
        neighbours: dict[str, set[tuple[str, str]]] = {}
        for source, edge_type, target in entry["edges"]:
            neighbours.setdefault(source, set()).add((edge_type, target))
            neighbours.setdefault(target, set()).add((edge_type, source))

        def order(scores: list[float]) -> list[str]:
            ranked = sorted(range(len(items)), key=lambda i: (-scores[i], i))
            return list(dict.fromkeys(items[i]["evidence"] for i in ranked))

        orders = {"engine": order([0.0] * len(items))}
        relevance = key[qid]["relevance"]
        orders["ideal"] = order([relevance.get(item["evidence"], 0) for item in items])
        for provider in PROVIDERS:
            decision = decisions.get((qid, provider))
            scored = (
                decision["ranked_capabilities"]
                if decision and decision["state"] == "scored"
                else []
            )
            chosen = [
                (score, bindings[name])
                for score, name in scored
                if score >= 0.3 and name in bindings
            ]

            def capability_score(record: dict | None) -> float:
                if record is None:
                    return 0.0
                best = 0.0
                for score, binding in chosen:
                    links = set(binding["links"])
                    over_link = any(
                        edge in links for edge, _other in neighbours.get(record["id"], ())
                    )
                    if over_link and record["id"] not in seeds:
                        best = max(best, score)
                    elif record["type"] in {bare(t) for t in binding["start_types"]}:
                        best = max(best, 0.6 * score)
                return best

            by_capability = [capability_score(item["record"]) for item in items]
            orders[f"capability:{provider}"] = order(by_capability)
            links = {link for score, binding in chosen if score >= 0.5 for link in binding["links"]}
            reached, frontier = set(), set(seeds)
            for _step in range(2):
                frontier = (
                    {
                        other
                        for node in frontier
                        for edge, other in neighbours.get(node, ())
                        if edge in links
                    }
                    - reached
                    - seeds
                )
                reached |= frontier
            orders[f"path:{provider}"] = order(
                [
                    0.0
                    if item["record"] is None
                    else 2.0
                    if item["record"]["id"] in reached
                    else 1.0
                    if item["record"]["id"] in seeds
                    else 0.5
                    for item in items
                ]
            )
            # The provider grades each item: all records, and the first events
            graded_items = [i for i, item in enumerate(items) if item["record"] is not None][:20]
            graded_items += [i for i, item in enumerate(items) if item["record"] is None][
                :EVENTS_GRADED
            ]
            if graded_items:
                predicates = {}
                for position, index in enumerate(graded_items):
                    record = items[index]["record"]
                    if record is not None:
                        predicates[f"item_{position:02d}"] = describe(
                            record["type"], record["attributes"]
                        )
                    else:
                        event = events[items[index]["evidence"]]
                        predicates[f"item_{position:02d}"] = describe(
                            event["event_type"], event["payload"]
                        )
                text = decision_input(
                    question["question"], question.get("prior_turns", []), include_history=True
                )
                receipt = receipts.score(provider, text, predicates, "rerank", qid)
                if "scores" in receipt:
                    scores = [-1.0] * len(items)
                    for position, index in enumerate(graded_items):
                        scores[index] = receipt["scores"][f"item_{position:02d}"]
                    orders[f"model:{provider}"] = order(scores)
                    # Both signals: the capability match and the model's grade of the item
                    orders[f"hybrid:{provider}"] = order(
                        [by_capability[i] + max(scores[i], 0.0) for i in range(len(items))]
                    )
                    cost.setdefault(f"model:{provider}", []).append(
                        {
                            "elapsed_ms": receipt.get("elapsed_ms"),
                            "items": len(graded_items),
                            **(receipt.get("usage") or {}),
                        }
                    )
            orders.setdefault(f"model:{provider}", orders["engine"])
            orders.setdefault(f"hybrid:{provider}", orders[f"capability:{provider}"])
        for name, ranked in orders.items():
            response = {"ranked_evidence_ids": ranked, "citation_ids": ranked[:5], "unauthorized_evidence_ids": [],
                        "outcome": "answer" if ranked else "abstain"}  # fmt: skip
            graded.setdefault(name, {})[qid] = grade_question(key[qid], response)

    report: dict = {"new_requests": receipts.new_requests, "strategies": {}, "cost": {}}
    for name, per_question in graded.items():
        block = {}
        for split in ("development", "held_out"):
            ids = [q["id"] for q in questions if q["split"] == split]
            summary = summarize([per_question[i] for i in ids])
            block[split] = {
                k: summary[k]
                for k in (
                    "ndcg_at_5",
                    "required_evidence_recall_at_5",
                    "all_required_evidence_at_5",
                )
            }
            for group in sorted({q["group"] for q in questions}):
                members = [
                    q["id"] for q in questions if q["split"] == split and q["group"] == group
                ]
                if members:
                    block[f"{split}/{group}"] = {
                        "ndcg_at_5": summarize([per_question[i] for i in members])["ndcg_at_5"]
                    }
            # Single ontology or several: answerable questions, by how many ontologies the key needs
            for scope, wanted in (("single_ontology", False), ("cross_ontology", True)):
                members = [
                    q["id"] for q in questions
                    if q["split"] == split and key[q["id"]]["expected_outcome"] == "answer"
                    and (len(key[q["id"]]["ontologies"]) > 1) == wanted
                ]  # fmt: skip
                if members:
                    summary = summarize([per_question[i] for i in members])
                    block[f"{split}/{scope}"] = {
                        "questions": len(members),
                        "ndcg_at_5": summary["ndcg_at_5"],
                        "required_evidence_recall_at_5": summary["required_evidence_recall_at_5"],
                    }
        report["strategies"][name] = block
    for name, calls in cost.items():
        times = [c["elapsed_ms"] for c in calls if c.get("elapsed_ms")]
        report["cost"][name] = {
            "requests": len(calls),
            "median_ms": round(median(times)) if times else None,
            "max_ms": round(max(times)) if times else None,
            "mean_items": round(mean(c["items"] for c in calls), 1),
            "mean_input_tokens": round(mean(c.get("input_tokens", 0) for c in calls)),
        }
    (HERE / "out" / "rerank.json").write_text(json.dumps(report, indent=1) + "\n")
    for name, block in report["strategies"].items():
        d, h = block["development"], block["held_out"]
        print(f"{name:20} dev {d['ndcg_at_5']:.3f} | held {h['ndcg_at_5']:.3f} recall {h['required_evidence_recall_at_5']:.3f} | "
              + " ".join(f"{g} {block[f'held_out/{g}']['ndcg_at_5']:.3f}" for g in ("narrow", "hops", "link", "lookup") if f"held_out/{g}" in block and block[f"held_out/{g}"]["ndcg_at_5"] is not None))  # fmt: skip
    for name, block in report["strategies"].items():
        print(f"{name:20} " + " | ".join(
            f"{split[:4]} {scope[:6]} n={block[f'{split}/{scope}']['questions']} ndcg {block[f'{split}/{scope}']['ndcg_at_5']:.3f} recall {block[f'{split}/{scope}']['required_evidence_recall_at_5']:.3f}"
            for split in ("development", "held_out") for scope in ("single_ontology", "cross_ontology") if f"{split}/{scope}" in block
        ))  # fmt: skip
    print(json.dumps(report["cost"]))


if __name__ == "__main__":
    main()
