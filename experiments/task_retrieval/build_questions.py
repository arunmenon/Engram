"""Build the questions and the answer key for a simulated dataset from its ledger.

The ledger says which records exist, how they are linked and which trace event
wrote each one, so the answer key is computed, not written by a model. A model
only words the questions.

Three steps, each a sub-command:

``briefs``    pick what to ask. A brief is a starting record, the records that
              answer the question, the links between them and the trace events
              that hold the evidence. Written to a private directory.
``prompts``   write the prompts that ask an author model to word each brief as
              a question in a given style, and the prompts for a second model
              that checks every wording against its brief.
``assemble``  join the author's wording (and the checker's verdicts) with the
              briefs into ``inputs/questions.json`` and a frozen
              ``inputs/answer-key.json``.

Styles: ``named`` (the question gives a record identifier), ``described`` (no
identifier, the record is described in words) and ``vague`` (how a busy person
asks, with one distinguishing detail). Each style is asked for questions whose
answer lies in one ontology (``single``) and in several (``cross``).

Every step prints counts only, so the person running the experiment does not
read the key.

Run: ``EXPERIMENT_DATASET=simulation_company python build_questions.py briefs``
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

from compare_ledger import GRAPH_LABEL
from label_sessions import PACK_OF_KIND
from pipeline import HERE, ROOT

PRIVATE = Path.home() / ".local/state/engram/issue-177/simulation-keys"
STYLES = ("named", "described", "vague")
PER_GROUP = 36
BRIEFS_PER_PROMPT = 24
MAX_ANSWERS = 4
# Shapes per style and reach. A list question has no starting record to name.
SHAPES = {
    ("named", "single"): {"lookup": 20, "link": 16},
    ("described", "single"): {"lookup": 14, "link": 10, "list": 12},
    ("vague", "single"): {"lookup": 14, "link": 10, "list": 12},
    ("named", "cross"): {"link": 14, "hops": 10, "matter": 12},
    ("described", "cross"): {"link": 14, "hops": 10, "matter": 12},
    ("vague", "cross"): {"link": 14, "hops": 10, "matter": 12},
}
LIST_FIELD = {
    "VendorInvoice": "supplier",
    "PurchaseOrder": "supplier",
    "SupportTicket": "account",
    "Deal": "account",
    "Incident": "service",
}

AUTHOR_INSTRUCTIONS = """Do not call any tools. Answer with one JSON object only, no prose and no code fence.

You are wording questions for an evaluation of a retrieval system. The system holds records built from the work-assistant traces of one company (purchase orders, approvals, vendor invoices, employees, access grants, support tickets, incidents, deals, sales commitments, handoffs, code changes, reviews, deployments, releases). Someone at the company asks the system a question and it must find the records that answer it.

Below are BRIEFS. Each brief gives the record the question starts from ("start"), the records that are the correct answer ("answers"), how they are connected ("path"), and other records that look similar to the start ("look_alikes"). A "matter" brief also gives the story the records belong to. Write ONE question per brief, in the brief's "style":

- "named": the question gives the start record's identifier exactly as a user would type it. Give no other identifier.
- "described": the question gives NO identifier of any kind. Describe the start record in the words a colleague would use (who, which supplier or customer, what it was about, roughly when), with enough detail that it cannot be mistaken for any of the look_alikes.
- "vague": NO identifier. Short, the way a busy person asks a colleague, at most 18 words, with one or two distinguishing details and no more. It must still fit the start record better than every look_alike.

For a "list" brief there is no start record: the question asks for the records that share the given field value (for example the invoices from one supplier). Name the value the way a person would, not necessarily in full.

Rules for every question:
- It asks for the answers. It must not contain any fact that only the answer records hold, and must not give an answer record's identifier.
- Do not use the system's own words for links (do not write "billed against", "escalated to", "granted to", "approved by", "deploys", "includes", "linked change", "fulfilled by release", "associated deployment").
- Do not copy a record's text word for word. Reword, shorten names the way people do, and vary how questions open.
- Do not mention briefs, records, ledgers, ontologies or this evaluation.

Also give "shared_intents": which of why, who_is, when, what, related, how_does fit the question, best first (at least one).

Output: {"questions": [{"id": "<brief id>", "question": "...", "shared_intents": ["..."]}, ...]} with one entry per brief, in order.
"""

CHECK_INSTRUCTIONS = """Do not call any tools. Answer with one JSON object only, no prose and no code fence.

You are checking questions written for an evaluation of a retrieval system. Each ITEM has a brief (the record the question starts from, the records that are the correct answer, how they are connected, and similar-looking records) and the question another model wrote for it in the brief's style.

Styles: "named" gives the start record's identifier and no other; "described" gives no identifier and describes the start record in words; "vague" gives no identifier, is at most 18 words and has one or two distinguishing details. A "list" brief has no start record and asks for the records sharing a field value.

For each item decide:
- "accept": a person who knew the company's records would give exactly the brief's answers, and the question follows its style.
- "amend": it can be repaired by rewording. Give the repaired question in "question".
- "reject": the brief itself cannot produce a fair question (for example the start cannot be told apart from a look_alike by any wording in that style, or the answers do not follow from the path).

Reasons to amend: the question gives an answer away or names an answer's identifier; a described or vague question contains an identifier; it fits a look_alike as well as the start; it asks for something other than the answers; it copies a record's text word for word; it uses the system's link words ("billed against", "escalated to", "granted to", "approved by", "deploys", "includes").

Output: {"verdicts": [{"id": "...", "verdict": "accept|amend|reject", "question": "<only when amend>", "reason": "<short>"}, ...]} with one entry per item, in order.
"""


def trimmed(fields: dict, limit: int = 420) -> dict:
    text = json.dumps(fields, ensure_ascii=False)
    if len(text) <= limit:
        return fields
    kept: dict = {}
    for name, value in fields.items():
        value_text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
        kept[name] = value_text[:160]
    return kept


class Ledger:
    def __init__(self) -> None:
        inputs = HERE / "inputs"
        records = json.loads((inputs / "ledger.json").read_text())["records"]
        records = records if isinstance(records, list) else list(records.values())
        self.records = {record["id"]: record for record in records}
        self.session_of_event: dict[str, str] = {}
        self.day_of_event: dict[str, str] = {}
        for line in (inputs / "events.jsonl").read_text().splitlines():
            event = json.loads(line)
            source = event["payload"]["source_event_id"]
            self.session_of_event[source] = event["session_id"]
            self.day_of_event[source] = event["occurred_at"][:10]
        self.case_of_session = {
            entry["session"]: entry["case"]
            for entry in json.loads((inputs / "sessions.json").read_text())
            if entry.get("case")
        }
        self.cases = {
            case["id"]: case
            for case in json.loads((inputs / "setup.json").read_text())["cases"]
        }
        # (record, link type, direction) -> [(other record, link event)]
        self.neighbours: dict[tuple[str, str, str], list[tuple[str, str]]] = defaultdict(list)
        for record in records:
            for link in record["links"]:
                if link["to"] in self.records and link.get("event"):
                    self.neighbours[(record["id"], link["type"], "out")].append(
                        (link["to"], link["event"])
                    )
                    self.neighbours[(link["to"], link["type"], "in")].append(
                        (record["id"], link["event"])
                    )
        self.steps_from: dict[str, list[tuple[str, str]]] = defaultdict(list)
        for record_id, link_type, direction in self.neighbours:
            self.steps_from[record_id].append((link_type, direction))
        self.unreliable = self._unreliable_records()

    def events_of(self, record_id: str) -> list[str]:
        return [
            change["event"]
            for change in self.records[record_id]["history"]
            if change["event"] in self.session_of_event
        ]

    def pack(self, record_id: str) -> str:
        return PACK_OF_KIND[self.records[record_id]["kind"]]

    def cases_of(self, record_id: str) -> set[str]:
        sessions = {self.session_of_event[event] for event in self.events_of(record_id)}
        return {self.case_of_session[s] for s in sessions if s in self.case_of_session}

    def _unreliable_records(self) -> set[str]:
        """Employees that more than one joiner or leaver matter wrote to.

        The reviews found people who join or leave several times. Their records,
        and anything asked through them, would have an uncertain right answer.
        """
        found = set()
        for record_id, record in self.records.items():
            if record["kind"] != "Employee":
                continue
            staffing = {
                case
                for case in self.cases_of(record_id)
                if "joiner" in (self.cases[case].get("theme") or "")
            }
            if len(staffing) > 1:
                found.add(record_id)
        return found

    def usable(self, record_id: str) -> bool:
        return record_id not in self.unreliable and bool(self.events_of(record_id))

    def describe(self, record_id: str) -> dict:
        record = self.records[record_id]
        events = self.events_of(record_id)
        return {
            "id": record_id,
            "kind": record["kind"],
            "fields": trimmed(record["fields"]),
            "first_recorded_on": self.day_of_event[events[0]] if events else None,
        }

    def look_alikes(self, record_id: str) -> list[dict]:
        record = self.records[record_id]
        fields = record["fields"]
        shared = [
            fields.get(name)
            for name in ("supplier", "account", "service", "repo", "resource", "department")
            if fields.get(name)
        ]
        found = [
            other["id"]
            for other in self.records.values()
            if other["kind"] == record["kind"]
            and other["id"] != record_id
            and any(value in other["fields"].values() for value in shared)
        ]
        return [self.describe(other) for other in found[:4]]


def link_briefs(ledger: Ledger, hops: int) -> list[dict]:
    """Every start record with the records one or two links away, per link pattern."""
    briefs = []
    for start in sorted(ledger.records):
        if not ledger.usable(start):
            continue
        for first_type, first_direction in sorted(set(ledger.steps_from[start])):
            first = ledger.neighbours[(start, first_type, first_direction)]
            if hops == 1:
                patterns = {(): [([], other, [event]) for other, event in first]}
            else:
                patterns = defaultdict(list)
                for middle, first_event in first:
                    for second_type, second_direction in set(ledger.steps_from[middle]):
                        for end, second_event in ledger.neighbours[
                            (middle, second_type, second_direction)
                        ]:
                            if end != start:
                                patterns[(second_type, second_direction)].append(
                                    ([middle], end, [first_event, second_event])
                                )
            for second, reached in sorted(patterns.items()):
                answers = sorted({end for _middle, end, _events in reached})
                middles = sorted({m for middle, _end, _events in reached for m in middle})
                everything = [start, *middles, *answers]
                if len(answers) > MAX_ANSWERS or not all(ledger.usable(r) for r in everything):
                    continue
                steps = [(first_type, first_direction), *([second] if second else [])]
                briefs.append(
                    {
                        "shape": "link" if hops == 1 else "hops",
                        "start": start,
                        "answers": answers,
                        "context": middles,
                        "links": [link_type for link_type, _direction in steps],
                        "link_events": sorted({e for _m, _end, events in reached for e in events}),
                        "path": " then ".join(
                            f"{link_type} ({'from the start' if direction == 'out' else 'to the start'})"
                            if index == 0
                            else f"{link_type} ({'onward' if direction == 'out' else 'backward'})"
                            for index, (link_type, direction) in enumerate(steps)
                        ),
                        "balance": "/".join(link_type for link_type, _direction in steps),
                    }
                )
    return briefs


def lookup_briefs(ledger: Ledger) -> list[dict]:
    return [
        {
            "shape": "lookup",
            "start": record_id,
            "answers": [record_id],
            "context": [],
            "links": [],
            "link_events": [],
            "path": "the question is answered by the start record's own fields",
            "balance": record["kind"],
        }
        for record_id, record in sorted(ledger.records.items())
        if ledger.usable(record_id)
    ]


def list_briefs(ledger: Ledger) -> list[dict]:
    groups: dict[tuple[str, str, str], list[str]] = defaultdict(list)
    for record_id, record in sorted(ledger.records.items()):
        field = LIST_FIELD.get(record["kind"])
        value = record["fields"].get(field) if field else None
        if isinstance(value, str) and value and ledger.usable(record_id):
            groups[(record["kind"], field, value)].append(record_id)
    return [
        {
            "shape": "list",
            "start": None,
            "answers": members,
            "context": [],
            "links": [],
            "link_events": [],
            "path": f"every {kind} whose {field} is {value!r}",
            "balance": kind,
        }
        for (kind, field, value), members in sorted(groups.items())
        if 2 <= len(members) <= MAX_ANSWERS
    ]


def matter_briefs(ledger: Ledger) -> list[dict]:
    records_of_case: dict[str, list[str]] = defaultdict(list)
    for record_id in sorted(ledger.records):
        for case in ledger.cases_of(record_id):
            records_of_case[case].append(record_id)
    briefs = []
    for case, members in sorted(records_of_case.items()):
        members = [m for m in members if len(ledger.cases_of(m)) == 1]
        if len(members) < 3 or not all(ledger.usable(m) for m in members):
            continue
        members.sort(key=lambda m: ledger.events_of(m)[0])
        start = members[0]
        others = [m for m in members[1:] if ledger.pack(m) != ledger.pack(start)]
        answers: list[str] = []
        for candidate in others:  # one per ontology first, then the rest
            if ledger.pack(candidate) not in {ledger.pack(a) for a in answers}:
                answers.append(candidate)
        answers = answers[:MAX_ANSWERS]
        if not answers:
            continue
        matter = ledger.cases[case]
        briefs.append(
            {
                "shape": "matter",
                "start": start,
                "answers": answers,
                "context": [m for m in members if m != start and m not in answers],
                "links": [],
                "link_events": [],
                "path": "the answers are the other records of the same matter, in other business areas",
                "matter": {
                    "title": matter["title"],
                    "steps": [str(step["does"])[:220] for step in matter["steps"][:8]],
                },
                "balance": matter.get("theme") or "",
            }
        )
    return briefs


def reach(ledger: Ledger, brief: dict) -> str:
    packs = {ledger.pack(r) for r in [*brief["answers"], *brief["context"]]}
    if brief["start"]:
        packs.add(ledger.pack(brief["start"]))
    return "cross" if len(packs) > 1 else "single"


def spread(candidates: list[dict], wanted: int, source: random.Random) -> list[dict]:
    """Take ``wanted`` briefs, going round the link types or record kinds in turn."""
    by_balance: dict[str, list[dict]] = defaultdict(list)
    for brief in candidates:
        by_balance[brief["balance"]].append(brief)
    for members in by_balance.values():
        source.shuffle(members)
    taken: list[dict] = []
    while len(taken) < wanted and any(by_balance.values()):
        for name in sorted(by_balance):
            if by_balance[name] and len(taken) < wanted:
                taken.append(by_balance[name].pop())
    return taken


def capabilities_for(catalogue: dict, ledger: Ledger, brief: dict) -> list[str]:
    anchor = brief["start"] or brief["answers"][0]
    kind = ledger.records[anchor]["kind"]
    label = GRAPH_LABEL.get(kind, kind)
    ranked = []
    for entries in catalogue["capabilities"].values():
        for name, entry in entries.items():
            starts = {start.split(":")[-1] for start in entry["start_types"]}
            overlap = len(set(entry["links"]) & set(brief["links"]))
            if label in starts and (overlap or not brief["links"]):
                ranked.append((-overlap, name))
    return [name for _overlap, name in sorted(ranked)]


def make_briefs(_args: argparse.Namespace) -> None:
    ledger = Ledger()
    source = random.Random(1771)
    pools: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for brief in [
        *lookup_briefs(ledger),
        *link_briefs(ledger, 1),
        *link_briefs(ledger, 2),
        *list_briefs(ledger),
        *matter_briefs(ledger),
    ]:
        pools[(brief["shape"], reach(ledger, brief))].append(brief)
    catalogue = json.loads((ROOT / "out" / "catalogue.json").read_text())
    chosen: list[dict] = []
    used: set[tuple] = set()
    shortfall: Counter[str] = Counter()
    for (style, wanted_reach), shapes in SHAPES.items():
        for shape, wanted in shapes.items():
            available = [
                brief
                for brief in pools[(shape, wanted_reach)]
                if (brief["start"], tuple(brief["answers"])) not in used
            ]
            taken = spread(available, wanted, source)
            shortfall[f"{style}/{wanted_reach}/{shape}"] += wanted - len(taken)
            for brief in taken:
                used.add((brief["start"], tuple(brief["answers"])))
                chosen.append({**brief, "style": style, "reach": wanted_reach})
    source.shuffle(chosen)
    development = held_out = 0
    for index, brief in enumerate(chosen):
        if index % 4 == 0:
            development += 1
            brief["id"], brief["split"] = f"d{development:03d}", "development"
        else:
            held_out += 1
            brief["id"], brief["split"] = f"h{held_out:03d}", "held_out"
        anchor = brief["start"] or brief["answers"][0]
        in_session = index % 2 == 0
        brief["scope"] = "in_session" if in_session else "new_session"
        brief["session_id"] = (
            ledger.session_of_event[ledger.events_of(anchor)[0]] if in_session else None
        )
        answer_events = {answer: ledger.events_of(answer) for answer in brief["answers"]}
        relevance = {event: 2 for events in answer_events.values() for event in events}
        for event in brief["link_events"]:
            if event in ledger.session_of_event:
                relevance.setdefault(event, 2)
        for record_id in [*( [brief["start"]] if brief["start"] else []), *brief["context"]]:
            for event in ledger.events_of(record_id):
                relevance.setdefault(event, 1)
        packs = [ledger.pack(r) for r in [anchor, *brief["answers"], *brief["context"]]]
        brief["key"] = {
            "ontology_scope": ledger.pack(anchor),
            "ontologies": sorted(set(packs)),
            "capabilities": capabilities_for(catalogue, ledger, brief),
            "expected_outcome": "answer",
            "relevance": relevance,
            "required_evidence_groups": [answer_events[a] for a in brief["answers"]],
            "forbidden_evidence_ids": [],
            "answer": ", ".join(brief["answers"]),
        }
        brief["shown"] = {
            "id": brief["id"],
            "style": brief["style"],
            "shape": brief["shape"],
            "start": ledger.describe(brief["start"]) if brief["start"] else None,
            "path": brief["path"],
            "answers": [ledger.describe(answer) for answer in brief["answers"]],
            "look_alikes": ledger.look_alikes(brief["start"]) if brief["start"] else [],
            **({"matter": brief["matter"]} if "matter" in brief else {}),
        }
    PRIVATE.mkdir(parents=True, exist_ok=True)
    (PRIVATE / "briefs.json").write_text(json.dumps(chosen, ensure_ascii=False) + "\n")
    print(
        json.dumps(
            {
                "briefs": len(chosen),
                "by_style_and_reach": dict(
                    sorted(Counter(f"{b['style']}/{b['reach']}" for b in chosen).items())
                ),
                "by_shape": dict(sorted(Counter(b["shape"] for b in chosen).items())),
                "by_split": dict(Counter(b["split"] for b in chosen)),
                "candidates": {f"{s}/{r}": len(v) for (s, r), v in sorted(pools.items())},
                "shortfall": {name: count for name, count in shortfall.items() if count},
                "records_left_out_as_unreliable": len(ledger.unreliable),
                "with_capability_label": sum(bool(b["key"]["capabilities"]) for b in chosen),
            },
            indent=1,
        )
    )


def batches(items: list[dict]) -> list[list[dict]]:
    return [items[i : i + BRIEFS_PER_PROMPT] for i in range(0, len(items), BRIEFS_PER_PROMPT)]


def parse(path: Path) -> dict:
    raw = path.read_text()
    return json.loads(raw[raw.index("{") : raw.rindex("}") + 1])


def authored_questions() -> dict[str, dict]:
    found: dict[str, dict] = {}
    for path in sorted(PRIVATE.glob("author-answer-*.txt")):
        try:
            for entry in parse(path)["questions"]:
                if isinstance(entry.get("question"), str) and entry["question"].strip():
                    found[entry["id"]] = entry
        except (ValueError, KeyError):
            print(json.dumps({"unreadable": path.name}))
    return found


def make_prompts(args: argparse.Namespace) -> None:
    briefs = json.loads((PRIVATE / "briefs.json").read_text())
    if args.stage == "author":
        for index, batch in enumerate(batches(briefs)):
            body = json.dumps([brief["shown"] for brief in batch], ensure_ascii=False, indent=1)
            (PRIVATE / f"author-prompt-{index:02d}.txt").write_text(
                f"{AUTHOR_INSTRUCTIONS}\nBRIEFS:\n{body}\n"
            )
        print(json.dumps({"author_prompts": len(batches(briefs))}))
        return
    authored = authored_questions()
    items = [
        {**brief["shown"], "question": authored[brief["id"]]["question"]}
        for brief in briefs
        if brief["id"] in authored
    ]
    for index, batch in enumerate(batches(items)):
        body = json.dumps(batch, ensure_ascii=False, indent=1)
        (PRIVATE / f"check-prompt-{index:02d}.txt").write_text(
            f"{CHECK_INSTRUCTIONS}\nITEMS:\n{body}\n"
        )
    print(
        json.dumps(
            {
                "authored": len(authored),
                "briefs": len(briefs),
                "check_prompts": len(batches(items)),
            }
        )
    )


def assemble(_args: argparse.Namespace) -> None:
    briefs = json.loads((PRIVATE / "briefs.json").read_text())
    authored = authored_questions()
    verdicts: dict[str, dict] = {}
    for path in sorted(PRIVATE.glob("check-answer-*.txt")):
        try:
            for verdict in parse(path)["verdicts"]:
                verdicts[verdict["id"]] = verdict
        except (ValueError, KeyError):
            print(json.dumps({"unreadable": path.name}))
    intents = set(json.loads((ROOT / "out" / "catalogue.json").read_text())["shared_intents"])
    outcome: Counter[str] = Counter()
    questions, key = [], {}
    for brief in briefs:
        identifier = brief["id"]
        if identifier not in authored:
            outcome["no question written"] += 1
            continue
        verdict = verdicts.get(identifier, {})
        decision = verdict.get("verdict", "not checked")
        text = authored[identifier]["question"]
        if decision == "reject":
            outcome["rejected by the checker"] += 1
            continue
        if decision == "amend":
            if not str(verdict.get("question") or "").strip():
                outcome["amendment without a question"] += 1
                continue
            text = verdict["question"]
        outcome[{"amend": "amended", "accept": "accepted"}.get(decision, "not checked")] += 1
        questions.append(
            {
                "id": identifier,
                "split": brief["split"],
                "group": f"{brief['style']}/{brief['reach']}",
                "shape": brief["shape"],
                "scope": brief["scope"],
                "question": text.strip(),
                "session_id": brief["session_id"],
                "prior_turns": [],
            }
        )
        shared = [i for i in authored[identifier].get("shared_intents", []) if i in intents]
        key[identifier] = {
            **brief["key"],
            "shared_intents": shared,
            "tasks": brief["key"]["capabilities"],
        }
    inputs = HERE / "inputs"
    text = json.dumps(key, indent=1, ensure_ascii=False) + "\n"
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
    print(
        json.dumps(
            {
                "questions": len(questions),
                "outcome": dict(outcome),
                "by_group": dict(sorted(Counter(q["group"] for q in questions).items())),
                "by_shape": dict(sorted(Counter(q["shape"] for q in questions).items())),
                "by_split": dict(Counter(q["split"] for q in questions)),
                "by_scope": dict(Counter(q["scope"] for q in questions)),
                "with_capability_label": sum(bool(k["capabilities"]) for k in key.values()),
                "key_sha256": hashlib.sha256(text.encode()).hexdigest()[:16],
            },
            indent=1,
        )
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("briefs").set_defaults(run=make_briefs)
    prompts = commands.add_parser("prompts")
    prompts.add_argument("stage", choices=("author", "check"))
    prompts.set_defaults(run=make_prompts)
    commands.add_parser("assemble").set_defaults(run=assemble)
    args = parser.parse_args()
    args.run(args)


if __name__ == "__main__":
    main()
