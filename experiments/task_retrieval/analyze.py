"""Where does the task arm lose? ``out/analysis.json``.

Three layers, counted separately:
  data    - can the graph serve the curated tasks at all (start records, links)?
  routing - did the decision model score the labelled task, and how high?
  query   - for each required piece of evidence: is there a record made from
            it, did the search return that record, does the record point back
            to it, did it reach the top 5?

Reads the answer key; prints counts only, plus per-question rows for the
development split when ``--development-rows`` is given.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

import yaml

from pipeline import HERE
from score import assemble

PROVIDERS = ("jev", "openai")
THRESHOLD = 0.70
STAGES = [
    "1 in the top 5",
    "2 returned, ranked below 5",
    "3 record returned, but it points to another source event",
    "4 record exists, record search failed (ambiguous identifier)",
    "5 record exists, search did not return it",
    "6 no record made from it, event search missed it",
    "7 no record made from it, events out of reach (new session)",
]


def load(name: str):
    return json.loads((HERE / name).read_text())


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--development-rows", action="store_true")
    args = parser.parse_args()
    questions = load("inputs/questions.json")
    key = load("inputs/answer-key.json")
    graph = load("out/graph.json")
    raw = load("out/retrieval.json")["questions"]
    decisions = {(d["id"], d["provider"]): d for d in load("out/decisions.json")}
    events = [json.loads(line) for line in (HERE / "inputs/events.jsonl").read_text().splitlines()]
    source_of = {e["event_id"]: e["payload"].get("source_event_id") for e in events}

    tasks = {}
    for path in sorted((HERE / "packs").glob("*.pack.yaml")):
        pack = yaml.safe_load(path.read_text())
        for task_id, task in ((pack.get("retrieval") or {}).get("tasks") or {}).items():
            if task.get("status", "active") == "active":
                tasks[task_id] = {**task, "pack": path.name.split(".")[0]}

    nodes_by_type = Counter(node[0] for node in graph["nodes"])
    edges_by_type = Counter(edge[2] for edge in graph["edges"])
    records_from: dict[str, set[str]] = defaultdict(set)  # source event -> records made from it
    for label, node_id, edge_type, _target_label, target in graph["edges"]:
        if edge_type == "DERIVED_FROM" and source_of.get(target):
            records_from[source_of[target]].add(node_id)

    # ---- data: what the graph offers each active task
    data = Counter()
    per_task = {}
    for task_id, task in tasks.items():
        starts = task.get("start_types") or []
        links = task.get("links") or []
        starts_present = [t for t in starts if nodes_by_type[t]]
        links_present = [link for link in links if edges_by_type[link]]
        state = (
            "no start records"
            if not starts_present
            else "no links declared"
            if not links
            else "start records, no link instances"
            if not links_present
            else "start records and link instances"
        )
        data[state] += 1
        per_task[task_id] = {
            "pack": task["pack"],
            "state": state,
            "start_types": starts,
            "links": links,
            "links_present": links_present,
        }

    report = {
        "data": {
            "active_tasks": len(tasks),
            "by_state": dict(data),
            "record_links_in_graph": {
                k: v
                for k, v in edges_by_type.items()
                if k not in ("DERIVED_FROM", "FOLLOWS", "CAUSED_BY")
            },
        },
        "tasks": per_task,
        "splits": {},
    }

    for split in ("development", "held_out"):
        ids = [q["id"] for q in questions if q["split"] == split]
        scope = {q["id"]: q["scope"] for q in questions}
        block: dict = {}

        labelled = [i for i in ids if key[i]["tasks"]]
        block["labelled_task_state"] = dict(
            Counter(
                per_task[t]["state"] if t in per_task else "not an active task"
                for i in labelled
                for t in key[i]["tasks"][:1]
            )
        )
        # ---- routing
        routing = {}
        for provider in PROVIDERS:
            buckets = Counter()
            for i in labelled:
                decision = decisions.get((i, provider))
                if not decision or decision["state"] != "scored":
                    buckets["provider gave no answer"] += 1
                    continue
                scores = {}
                for step in decision["tasks"]:
                    scores.update(step["task_scores"])
                wanted = [scores[t] for t in key[i]["tasks"] if t in scores]
                if not wanted:
                    buckets["labelled task never offered (its ontology not selected)"] += 1
                    continue
                best = max(wanted)
                top_overall = max(scores.values())
                if best >= THRESHOLD:
                    buckets["labelled task selected (score >= 0.70)"] += 1
                elif best == top_overall:
                    buckets["labelled task ranked first but under 0.70"] += 1
                elif best >= 0.5:
                    buckets["labelled task scored 0.50-0.69, another ranked higher"] += 1
                else:
                    buckets["labelled task scored under 0.50"] += 1
            routing[provider] = dict(buckets)
        block["routing_of_labelled_tasks"] = routing

        # ---- query: did naming a task change what the record search did?
        changed = {}
        for arm in ("label", *PROVIDERS):
            tally = Counter()
            for i in ids:
                entry = raw[i]
                base = entry["baseline"]["records"]
                results = entry[arm].get("records_task") or []
                if not results:
                    tally["no task to send"] += 1
                    continue
                reference = base if arm == "label" else (entry[arm].get("records_ontology") or base)
                first = results[0]
                if first["status"] != 200 or reference["status"] != 200:
                    tally[f"search failed ({first['status']}/{reference['status']})"] += 1
                elif first["seed_nodes"] != reference["seed_nodes"]:
                    tally["different starting records"] += 1
                elif set(first["ranked"]) != set(reference["ranked"]):
                    tally["same start, different records returned"] += 1
                elif first["ranked"] != reference["ranked"]:
                    tally["same records, different order"] += 1
                else:
                    tally["identical answer"] += 1
            changed[arm] = dict(tally)
        block["effect_of_naming_a_task_on_record_search"] = changed

        # ---- query: funnel for each required piece of evidence
        funnels = {}
        rows = []
        for arm in ("baseline", "label:task"):
            funnel = Counter()
            for i in ids:
                entry = raw[i]
                if not key[i]["required_evidence_groups"]:
                    continue
                response, _ = assemble(entry, arm, "records_first")
                top5 = response["ranked_evidence_ids"][:5]
                results = (
                    [entry["baseline"]["records"]]
                    if arm == "baseline"
                    else (entry["label"]["records_task"] or [entry["baseline"]["records"]])
                )
                returned = {
                    r for result in results if result["status"] == 200 for r in result["ranked"]
                }
                pointed = {
                    s
                    for result in results
                    if result["status"] == 200
                    for s in result["source_events"].values()
                }
                failed = any(result["status"] != 200 for result in results)
                for group in key[i]["required_evidence_groups"]:
                    # A group is met by any one of its events: keep the furthest any got
                    reached = []
                    for evidence in group:
                        made = records_from.get(evidence, set())
                        if evidence in top5:
                            reached.append(0)
                        elif evidence in response["ranked_evidence_ids"]:
                            reached.append(1)
                        elif made and made & returned and evidence not in pointed:
                            reached.append(2)
                        elif made and failed:
                            reached.append(3)
                        elif made:
                            reached.append(4)
                        elif scope[i] == "new_session":
                            reached.append(6)
                        else:
                            reached.append(5)
                    stage = STAGES[min(reached)]
                    funnel["required evidence groups"] += 1
                    funnel[stage] += 1
                    if split == "development" and arm == "label:task":
                        rows.append({"id": i, "scope": scope[i], "stage": stage})
            funnels[arm] = dict(funnel)
        block["evidence_funnel_records_first"] = funnels
        if split == "development" and args.development_rows:
            block["rows"] = rows
        report["splits"][split] = block

    (HERE / "out" / "analysis.json").write_text(json.dumps(report, indent=1) + "\n")
    print(json.dumps({k: v for k, v in report.items() if k != "tasks"}, indent=1))


if __name__ == "__main__":
    main()
