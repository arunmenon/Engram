"""Ask a decision model which ontologies each ingested session is about.

This is the ingestion-side use of the decision model: a session's trace is
scored against the eight ontology descriptions before extraction, so that
extraction could run for the best-scoring packs only.

Each session is scored in three forms, because tool names and the ``kind``
argument of lookups name the business system and so reveal the ontology:

- ``full``: the trace as ingested
- ``tools_hidden``: tool names replaced by ``tool`` and ``kind=`` arguments removed
- ``messages``: staff, assistant and notification text only

The truth for a session is the set of packs whose record types it wrote in the
simulator's ledger. Sessions that wrote nothing have no truth and are reported
by score distribution only.

Run: ``EXPERIMENT_DATASET=simulation_company python label_sessions.py
--credential-file ~/.config/engram/jev-test/env --max-new-requests 20000``
"""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from pipeline import HERE, ROOT
from route import SELECT, Receipts, load_credential_file

PACK_OF_KIND = {
    "VendorInvoice": "finance",
    "Employee": "hr",
    "Incident": "incops",
    "Change": "pdlc",
    "Review": "pdlc",
    "Deployment": "pdlc",
    "Release": "pdlc",
    "PurchaseOrder": "procure",
    "Approval": "procure",
    "Deal": "sales",
    "Handoff": "sales",
    "SalesCommitment": "sales",
    "AccessGrant": "security",
    "SupportTicket": "support",
}
FORMS = ("full", "tools_hidden", "messages")
SPEAKER = {
    "user_message": "staff",
    "assistant_message": "assistant",
    "notification": "notification",
    "tool_call": "assistant tool call",
    "tool_result": "tool result",
}
TOOL_NAME = re.compile(r"^\s*[a-z_]+\.[a-z_]+\(")
KIND_ARGUMENT = re.compile(r',?\s*kind="[A-Za-z]+"')
MAX_TEXT_CHARS = 6000


def session_text(events: list[dict], form: str) -> str:
    lines = []
    for event in events:
        payload = event["payload"]
        kind = payload["kind"]
        if form == "messages" and kind in ("tool_call", "tool_result"):
            continue
        text = payload["output"] if kind == "tool_result" else payload["text"]
        if not isinstance(text, str):
            text = json.dumps(text, ensure_ascii=False)
        if form == "tools_hidden" and kind == "tool_call":
            text = KIND_ARGUMENT.sub("", TOOL_NAME.sub("tool(", text))
        lines.append(f"{SPEAKER[kind]}: {text}")
    return "\n".join(lines)[:MAX_TEXT_CHARS]


def session_predicates(catalogue: dict) -> dict[str, str]:
    predicates = {}
    for name, question in catalogue["flat_questions"].items():
        if name.startswith("domain_"):
            description = question.split("domain? ", 1)[1]
            predicates[name] = (
                "Is the work in this assistant session about the following domain? " + description
            )
    return predicates


def packs_written(dataset: Path, session_of_event: dict[str, str]) -> dict[str, set[str]]:
    records = json.loads((dataset / "inputs" / "ledger.json").read_text())["records"]
    records = records if isinstance(records, list) else list(records.values())
    written: dict[str, set[str]] = defaultdict(set)
    for record in records:
        for change in record["history"]:
            session = session_of_event.get(change["event"] or "")
            if session:
                written[session].add(PACK_OF_KIND[record["kind"]])
    return written


def summarise(labels: list[dict], form: str) -> dict:
    scored = [label for label in labels if form in label["scores"]]
    with_truth = [label for label in scored if label["truth"]]
    totals: Counter[str] = Counter()
    for label in with_truth:
        scores, truth = label["scores"][form], set(label["truth"])
        ranked = sorted(scores, key=lambda name: -scores[name])
        selected = {name for name in ranked if scores[name] >= SELECT}
        group = "one_pack" if len(truth) == 1 else "several_packs"
        totals[f"{group}:sessions"] += 1
        totals[f"{group}:top_ranked_is_true"] += ranked[0] in truth
        totals[f"{group}:truth_in_top_2"] += truth <= set(ranked[:2])
        totals[f"{group}:truth_in_top_3"] += truth <= set(ranked[:3])
        totals[f"{group}:truth_selected_at_threshold"] += truth <= selected
        totals[f"{group}:packs_selected"] += len(selected)
    without_truth = [label for label in scored if not label["truth"]]
    selected_counts = Counter(
        sum(value >= SELECT for value in label["scores"][form].values()) for label in without_truth
    )
    return {
        "sessions_scored": len(scored),
        "sessions_with_ledger_writes": dict(sorted(totals.items())),
        "sessions_without_writes_by_packs_selected": dict(sorted(selected_counts.items())),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--provider", default="jev")
    parser.add_argument("--credential-file", type=Path)
    parser.add_argument("--max-new-requests", type=int, default=0)
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--limit", type=int, help="score only the first N sessions")
    parser.add_argument("--forms", nargs="*", default=list(FORMS))
    args = parser.parse_args()
    if args.credential_file:
        load_credential_file(args.credential_file)

    events_by_session: dict[str, list[dict]] = defaultdict(list)
    for line in (HERE / "inputs" / "events.jsonl").read_text().splitlines():
        event = json.loads(line)
        events_by_session[event["session_id"]].append(event)
    session_of_event = {
        event["payload"]["source_event_id"]: session
        for session, events in events_by_session.items()
        for event in events
    }
    truth = packs_written(HERE, session_of_event)
    catalogue = json.loads((ROOT / "out" / "catalogue.json").read_text())
    predicates = session_predicates(catalogue)
    receipts = Receipts(
        HERE / "cache" / f"session-label-receipts-{args.provider}.jsonl", args.max_new_requests
    )
    sessions = sorted(events_by_session)[: args.limit]

    def label(session: str) -> dict:
        scores, failures = {}, {}
        for form in args.forms:
            text = session_text(events_by_session[session], form)
            if not text.strip():
                continue
            try:
                receipt = receipts.score(args.provider, text, predicates, form, session)
            except RuntimeError as error:
                failures[form] = str(error)
                continue
            if "scores" in receipt:
                scores[form] = {
                    name.removeprefix("domain_"): value for name, value in receipt["scores"].items()
                }
            else:
                failures[form] = str(receipt.get("error") or receipt.get("http_status"))
        return {
            "session": session,
            "truth": sorted(truth.get(session, ())),
            "scores": scores,
            "failures": failures,
        }

    with ThreadPoolExecutor(args.workers) as pool:
        labels = list(pool.map(label, sessions))
    out = HERE / "out"
    out.mkdir(exist_ok=True)
    (out / f"session-labels-{args.provider}.json").write_text(
        json.dumps(labels, ensure_ascii=False) + "\n"
    )
    summary = {
        "provider": args.provider,
        "sessions": len(sessions),
        "new_requests": receipts.new_requests,
        "failures": sum(len(entry["failures"]) for entry in labels),
        "select_threshold": SELECT,
        "forms": {form: summarise(labels, form) for form in args.forms},
    }
    (out / f"session-labels-{args.provider}-summary.json").write_text(
        json.dumps(summary, indent=1) + "\n"
    )
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
