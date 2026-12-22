"""Write the prompt a second model uses to author the scenario questions and key.

The author sees a sample of the events: everything that mentions a set of
focus records, plus the events that record their neighbours. It is told to ask
only about focus records, for which the sample is complete.

Run: ``python experiments/task_retrieval/scenario_author_prompt.py OUT.txt``
"""

from __future__ import annotations

import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ID_FIELDS = ("employee_id", "po_id", "invoice_id", "approval_id", "grant_id", "ticket_id",
             "incident_key", "deal_key", "commitment_id", "handoff_key")  # fmt: skip
FOCUS = {"EMP-": 12, "PO-": 10, "INC-": 12, "DEAL-": 8, "COM-": 8, "SUP-": 6, "INV-": 6}

INSTRUCTIONS = """Do not call any tools. Answer with one JSON object only, no prose and no code fence.

You are writing an evaluation set for a retrieval system. You are the only one who sees the answer key; the person running the system will not read it.

The system holds a graph built from one company's business EVENTS. Each event records a RECORD (an employee, purchase order, approval, vendor invoice, access grant, support ticket, incident, deployment, change, review, release, deal, sales commitment) or a LINK between two records. Links: an approval is signed by an employee; an invoice is billed against a purchase order; an access grant is held by an employee; a support ticket is escalated to an incident; an incident is associated with a deployment; a deployment deploys changes; a release includes changes; a review reviews a change; a deal is linked to a change (handoff); a sales commitment is fulfilled by a release.

You see a SAMPLE of the events. It is complete for the FOCUS records listed below: every event that mentions a focus record is included. Ask only about focus records.

Write 60 questions a business user could ask:
- 16 "narrow": the starting record has links of two or more different kinds (for example an employee who both signs approvals and holds access grants; an incident with support tickets and a deployment; a purchase order with an approval and invoices), and the question asks about only ONE kind. Choose cases with at most 4 answer records.
- 12 "hops": the answer needs two links in a row (for example the deployment associated with the incident a ticket was escalated to; the supplier of the purchase order an invoice bills; the changes in the release that fulfils a commitment).
- 12 "link": the answer needs one link.
- 8 "lookup": answered by one record's own fields.
- 6 "describe": the question names no record identifier, only words (a supplier, account, resource, service or symptom), and has at most 3 answer records in the SAMPLE.
- 6 "none": looks similar but cannot be answered: the identifier is outside the valid ranges below, or the fact is not recorded. Expected outcome "abstain".
Name records by the identifier a user would type. Write the way a busy person talks: vary the wording, and avoid the system's own words for links (do not write "billed against", "escalated to", "granted to", "approved by", "fulfilled by", "associated deployment").
For every group make half "in_session" (session_id = the session of the main evidence event) and half "new_session" (session_id null).
Mark 15 questions as split "development" (ids d01..d15, spread over the groups) and 45 as "held_out" (h01..h45).

For each question give:
- "id", "split", "group" (narrow|hops|link|lookup|describe|none), "scope" (in_session|new_session), "question", "session_id"
- "ontology_scope": ontology of the starting record (finance, procure, hr, security, support, incops, sales, pdlc) or "none"
- "ontologies": every ontology the answer draws on
- "capabilities": the CAPABILITY ids that fit the question, best first (empty if none fits)
- "shared_intents": which of why, when, what, related, who_is, how_does fit, best first
- "expected_outcome": "answer" or "abstain"
- "relevance": object mapping EVENT ids to 2 (records an answer record, or states a link on the path) or 1 (useful context, such as the starting record's own event). Only ids from the SAMPLE.
- "required_evidence_groups": list of lists of EVENT ids graded 2. One inner list per answer record: the event(s) that record that answer record (interchangeable if several). At most 4 inner lists. Do not put link-only events here. Empty for abstain.
- "forbidden_evidence_ids": []
- "answer": the short correct answer (for the key only)

Output: {"questions": [ ... 60 objects ... ]}
"""


def main() -> None:
    random_source = random.Random(1770)
    events = [
        json.loads(line)
        for line in (ROOT / "scenario/inputs/events.jsonl").read_text().splitlines()
    ]
    catalogue = json.loads((ROOT / "scenario/out/catalogue.json").read_text())

    def identifiers(event: dict) -> set[str]:
        payload = event["payload"]
        found = {str(payload[f]) for f in ID_FIELDS if payload.get(f)}
        if payload.get("repo") and payload.get("number"):
            found.add(f"{payload['repo']}#{payload['number']}")
        for number in payload.get("change_numbers") or []:
            found.add(f"{payload['repo']}#{number}")
        for entry in payload.get("entries") or []:
            found.add(f"{payload['repo']}#{entry['pr_number']}")
        if payload.get("repo") and payload.get("version"):
            found.add(f"{payload['repo']}@{payload['version']}")
        if payload.get("artifact_id"):
            found.add(str(payload["artifact_id"]))
        return found

    mentions: dict[str, list[int]] = {}
    for index, event in enumerate(events):
        for identifier in identifiers(event):
            mentions.setdefault(identifier, []).append(index)
    focus: list[str] = []
    for prefix, count in FOCUS.items():
        pool = sorted(i for i in mentions if i.startswith(prefix))
        # Prefer well-connected records: they make the narrow and hop questions possible
        pool.sort(key=lambda i: -len(mentions[i]))
        focus += random_source.sample(pool[: max(count * 2, count)], count)
    chosen = {index for identifier in focus for index in mentions[identifier]}
    neighbours = {i for index in chosen for i in identifiers(events[index])} - set(focus)
    for identifier in neighbours:
        # A neighbour's own events: where it is recorded, and for changes where it ships
        for index in mentions[identifier]:
            if len(identifiers(events[index])) <= 2 or events[index]["event_type"].startswith(
                "pdlc."
            ):
                chosen.add(index)
    lines = []
    for index in sorted(chosen):
        event = events[index]
        payload = {
            k: v
            for k, v in event["payload"].items()
            if k not in ("source_event_id", "head_sha", "merge_sha", "files", "body")
        }
        lines.append(
            f"{event['payload']['source_event_id']} | {event['session_id']} | {event['event_type']} | {json.dumps(payload, ensure_ascii=False, separators=(',', ':'))}"
        )
    capabilities = [
        f"{name} [{ontology}] starts at {entry['start_types']} follows {entry['links']} :: {entry['question'].split('? ', 1)[1]}"
        for ontology, entries in sorted(catalogue["capabilities"].items())
        for name, entry in sorted(entries.items())
    ]
    ranges = "Valid identifier ranges: EMP-1001..1040, PO-50001..50110, APR-70001..70100, INV-80001..80150, GRT-30001..30170, SUP-60001..60130, INC-9001..9040, DEAL-4001..4040, COM-2001..2030."
    prompt = "\n".join([INSTRUCTIONS, ranges, "", "FOCUS records: " + ", ".join(sorted(focus)), "",
                        "CAPABILITIES (id [ontology] bindings :: wording)", *capabilities, "",
                        "SAMPLE EVENTS (event id | session | type | payload)", *lines, ""])  # fmt: skip
    Path(sys.argv[1]).write_text(prompt)
    print(
        json.dumps(
            {"focus": len(focus), "sample_events": len(lines), "bytes": len(prompt.encode())}
        )
    )


if __name__ == "__main__":
    main()
