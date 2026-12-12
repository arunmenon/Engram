"""Split an author's raw answer into questions and a frozen answer key.

Checks structure only and prints counts, so the person running the experiment
does not read the key. ``--check RAW`` applies a second pass's amendments.

Run: ``EXPERIMENT_DATASET=scenario python freeze_key.py AUTHOR_RAW [--check CHECK_RAW]``
"""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

from pipeline import HERE, load_events

QUESTION_FIELDS = ("id", "split", "group", "scope", "question", "session_id")
KEY_FIELDS = ("ontology_scope", "ontologies", "capabilities", "shared_intents", "expected_outcome",
              "relevance", "required_evidence_groups", "forbidden_evidence_ids", "answer")  # fmt: skip


def parse(path: Path) -> dict:
    raw = path.read_text()
    return json.loads(raw[raw.index("{") : raw.rindex("}") + 1])


def problems(
    entry: dict, event_ids: set[str], sessions: set[str], capabilities: set[str]
) -> list[str]:
    found = [f"missing {f}" for f in (*QUESTION_FIELDS, *KEY_FIELDS) if f not in entry]
    if found:
        return found
    if set(entry["relevance"]) - event_ids:
        found.append("unknown evidence id")
    if entry["session_id"] is not None and entry["session_id"] not in sessions:
        found.append("unknown session")
    if set(entry["capabilities"]) - capabilities:
        found.append("unknown capability")
    groups = entry["required_evidence_groups"]
    if entry["expected_outcome"] == "abstain" and groups:
        found.append("abstain with required evidence")
    if entry["expected_outcome"] == "answer" and not groups:
        found.append("answer without required evidence")
    if any(entry["relevance"].get(e) != 2 for group in groups for e in group):
        found.append("required evidence not graded 2")
    return found


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("author", type=Path)
    parser.add_argument("--check", type=Path)
    args = parser.parse_args()
    events = load_events()
    event_ids = {e["payload"]["source_event_id"] for e in events}
    sessions = {e["session_id"] for e in events}
    catalogue = json.loads((HERE / "out" / "catalogue.json").read_text())
    capabilities = {c for entries in catalogue["capabilities"].values() for c in entries}
    entries = {q["id"]: q for q in parse(args.author)["questions"]}
    report: dict = {"authored": len(entries)}
    if args.check:
        verdicts = Counter()
        for verdict in parse(args.check)["verdicts"]:
            amended = verdict.get("amended")
            if verdict["verdict"] == "amend" and amended and verdict["id"] in entries:
                candidate = {**entries[verdict["id"]], **amended}
                if not problems(candidate, event_ids, sessions, capabilities):
                    entries[verdict["id"]] = candidate
                    verdicts["amended"] += 1
                    continue
                verdicts["amendment rejected as malformed"] += 1
            else:
                verdicts[verdict["verdict"]] += 1
                if verdict["verdict"] == "reject":
                    # The checker found the question or its key wrong and offered no repair
                    entries.pop(verdict["id"], None)
        report["check"] = dict(verdicts)
    dropped = Counter()
    kept = {}
    for identifier, entry in sorted(entries.items()):
        found = problems(entry, event_ids, sessions, capabilities)
        if found:
            dropped[found[0]] += 1
        else:
            kept[identifier] = entry
    questions = [{**{f: e[f] for f in QUESTION_FIELDS}, "prior_turns": []} for e in kept.values()]
    key = {
        i: {**{f: e[f] for f in KEY_FIELDS}, "tasks": e["capabilities"]} for i, e in kept.items()
    }
    text = json.dumps(key, indent=1, ensure_ascii=False) + "\n"
    inputs = HERE / "inputs"
    (inputs / "questions.json").write_text(
        json.dumps(questions, indent=1, ensure_ascii=False) + "\n"
    )
    (inputs / "answer-key.json").write_text(text)
    (inputs / "answer-key.sha256").write_text(
        hashlib.sha256(text.encode()).hexdigest() + "  answer-key.json\n"
    )
    (inputs / "task-labels.json").write_text(
        json.dumps({i: k["capabilities"] for i, k in key.items()}, indent=1) + "\n"
    )
    report.update({
        "kept": len(kept), "dropped": dict(dropped),
        "by_split": dict(Counter(q["split"] for q in questions)),
        "by_group": dict(Counter(q["group"] for q in questions)),
        "by_scope": dict(Counter(q["scope"] for q in questions)),
        "with_capability_label": sum(bool(k["capabilities"]) for k in key.values()),
        "key_sha256": hashlib.sha256(text.encode()).hexdigest()[:16],
    })  # fmt: skip
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
