"""Build the prompt that asks an independent model to judge how realistic the simulated traces are.

The prompt holds measured facts about the run, a few members of the cast, the storylines and
a random sample of whole sessions. It asks for a verdict and for defects ranked by how much
they would distort a comparison of retrieval methods.

Run: ``python experiments/task_retrieval/review_simulation.py --dataset simulation --out prompt.txt``
"""

from __future__ import annotations

import argparse
import collections
import json
import random
import re
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parent
IDENTIFIER = re.compile(r"\b(PO|INV|APR|GRT|INC|SUP|DEAL|COM|HND|EMP|RV)-\d+|build-\d+|#\d+")
ASK = """Do not call any tools. Answer from this message alone.

You are reviewing a synthetic dataset for realism. It will be used to compare ways of retrieving
business context for AI agents (plain search against search that first narrows to a business area
and follows links between records). The dataset is a simulation of a 600-person software company:
a larger language model designed the staff and the matters that run through the company (chains of
steps across people, days and departments) and each day's other work; a cheap model played both the
member of staff and their AI work assistant in each session. A script only executed the assistant's tool calls
against a ledger of records. The output is agent traces: staff message, tool call, tool result,
assistant message, and notifications that arrived from outside.

The traces are ingested with no business-area label. A separate step will decide which of eight
business areas each trace belongs to (finance, HR, incidents, software delivery, procurement, sales,
security, support) and extract records from it.

Judge whether these traces look like what a real company's assistant logs would contain. Be hard on
it. Things that matter most are the ones that would make retrieval look easier or harder than it
would be on real data, or would favour one retrieval method unfairly. Consider at least:
- how staff write (variety between people, tidiness, how they refer to things)
- whether the work is plausible for each role and whether stories carry across days and departments
- the tool results (their form, how much they give away)
- repetition of phrasing, names, structure or session shape
- anything that reads as model-written
- proportions: how much is lookup, how much crosses departments, which parts of the company are quiet
- timing

Return JSON only:
{"verdict": "realistic enough to scale up" | "needs changes first",
 "defects": [{"what": str, "evidence": a short quote or number from the material, "distorts_retrieval_comparison": "high" | "medium" | "low", "why": str, "fix": str}],
 "strengths": [str],
 "missing_from_a_real_company": [str]}
List defects most damaging first.
"""


def measured(events: list[dict], ledger: dict) -> dict:
    sessions: dict[str, list[dict]] = collections.defaultdict(list)
    for event in events:
        sessions[event["session_id"]].append(event)
    results = [e for e in events if e["payload"]["kind"] == "tool_result"]
    lookups = [e for e in results if e["tool_name"].startswith("lookup")]
    said = [e["payload"]["text"] for e in events if e["payload"]["kind"] == "user_message"]

    def systems(session: str) -> set[str]:
        return {
            e["tool_name"].split(".")[0]
            for e in sessions[session]
            if e.get("tool_name") and not e["tool_name"].startswith("lookup") and not str(e["payload"]["output"]).startswith("error")
        }

    records = collections.Counter(r["kind"] for r in ledger.values() if r["kind"] != "Employee" or len(r["history"]) > 1)
    return {
        "trace_events": len(events),
        "sessions": len(sessions),
        "working_days": len({e["occurred_at"][:10] for e in events}),
        "events_per_session": {"median": statistics.median(len(v) for v in sessions.values()), "max": max(len(v) for v in sessions.values())},
        "sessions_ending_without_an_assistant_reply": sum(v[-1]["payload"]["kind"] != "assistant_message" for v in sessions.values()),
        "sessions_with_no_tool_call": sum(all(e["payload"]["kind"] != "tool_call" for e in v) for v in sessions.values()),
        "sessions_per_day": dict(sorted(collections.Counter(v[0]["occurred_at"][:10] for v in sessions.values()).items())),
        "sessions_starting_with_a_notification": sum(v[0]["payload"]["kind"] == "notification" for v in sessions.values()),
        "tool_calls": len(results),
        "tool_calls_that_are_lookups": len(lookups),
        "lookups_finding_nothing": sum(e["payload"]["output"] == "no matches" for e in lookups),
        "tool_calls_refused": sum(str(e["payload"]["output"]).startswith("error") for e in results),
        "staff_messages": len(said),
        "staff_messages_naming_a_record_number": sum(bool(IDENTIFIER.search(text)) for text in said),
        "staff_message_words": {"median": statistics.median(len(t.split()) for t in said), "shortest": min(len(t.split()) for t in said), "longest": max(len(t.split()) for t in said)},
        "sessions_by_number_of_systems_written_to": dict(sorted(collections.Counter(len(systems(s)) for s in sessions).items())),
        "records_written_by_kind": dict(records.most_common()),
        "links_by_type": dict(collections.Counter(link["type"] for r in ledger.values() for link in r["links"]).most_common()),
        "session_start_hours_utc": dict(sorted(collections.Counter(v[0]["occurred_at"][11:13] for v in sessions.values()).items())),
    }


def shown(session: list[dict], limit: int) -> str:
    lines = []
    for event in session:
        payload = event["payload"]
        text = str(payload.get("text") or payload.get("output") or "")
        lines.append(f"[{event['occurred_at'][5:16]}] {payload['kind']}: {text[:limit]}")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", default="simulation")
    parser.add_argument("--out", required=True)
    parser.add_argument("--sessions", type=int, default=45)
    parser.add_argument("--budget", type=int, default=140_000, help="largest prompt in bytes")
    args = parser.parse_args()
    here = ROOT / args.dataset / "inputs"
    events = [json.loads(line) for line in (here / "events.jsonl").read_text().splitlines()]
    ledger = json.loads((here / "ledger.json").read_text())["records"]
    setup = json.loads((here / "setup.json").read_text())
    source = random.Random(177)
    sessions: dict[str, list[dict]] = collections.defaultdict(list)
    for event in events:
        sessions[event["session_id"]].append(event)
    cast = source.sample(setup["cast"], min(10, len(setup["cast"])))
    parts = [
        ASK,
        "MEASURED FACTS ABOUT THE RUN\n" + json.dumps(measured(events, ledger), indent=1),
        "TEN OF THE " + str(len(setup["cast"])) + " STAFF (as the model invented them)\n"
        + "\n".join(f"- {p['name']}, {p['title']}, {p['department']}. Typing style: {p.get('typing_style', '')}" for p in cast),
        "MATTERS PLANNED BY THE LARGER MODEL (title, kind, steps)\n" + "\n".join(f"- {line['title']} ({line.get('theme', 'storyline')}, {len(line.get('steps', line.get('beats', [])))} steps)" for line in setup.get("cases") or setup.get("storylines", [])),
        "ALL STAFF MESSAGES FROM ONE DAY (first 220 characters each)\n"
        + "\n".join("- " + e["payload"]["text"][:220].replace("\n", " / ") for e in events if e["payload"]["kind"] == "user_message" and e["session_id"].startswith("sim-d04")),
    ]
    picked = source.sample(sorted(sessions), min(args.sessions, len(sessions)))
    body = []
    for name in sorted(picked):
        block = f"--- session {name}\n{shown(sessions[name], 700)}"
        if sum(len(part.encode()) for part in parts + body) + len(block.encode()) > args.budget:
            break
        body.append(block)
    parts.append(f"{len(body)} WHOLE SESSIONS CHOSEN AT RANDOM (long fields cut at 700 characters)\n" + "\n\n".join(body))
    prompt = "\n\n".join(parts) + "\n"
    Path(args.out).write_text(prompt)
    print(json.dumps({"bytes": len(prompt.encode()), "sessions_shown": len(body)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
