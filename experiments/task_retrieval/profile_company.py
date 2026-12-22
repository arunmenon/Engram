"""Measure the shape of a generated dataset from its events alone.

Prints, and writes to ``<dataset>/out/profile.json``: how many records of each kind,
how many links each record has (median, 90th and 99th percentile, most), how many
records lack a link they would normally have, how many names look alike, and how
events spread over sessions. These are the numbers a reader needs to judge whether
the data is shaped like a real company's; they are measured, not the generator's targets.

Run: ``python experiments/task_retrieval/profile_company.py [--dataset company]``
"""

from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parent

# event type -> (record kind, fields that identify the record)
RECORDS = {
    "hr.employment.recorded": ("Employee", ("employee_id",)),
    "procure.purchaseorder.recorded": ("PurchaseOrder", ("po_id",)),
    "procure.approval.recorded": ("Approval", ("approval_id",)),
    "finance.vendorinvoice.recorded": ("VendorInvoice", ("invoice_id",)),
    "security.accessgrant.recorded": ("AccessGrant", ("grant_id",)),
    "pdlc.change.created": ("Change", ("repo", "number")),
    "pdlc.service.deployed": ("Deployment", ("artifact_id",)),
    "pdlc.release.published": ("Release", ("repo", "version")),
    "incops.incident.opened": ("Incident", ("incident_key",)),
    "support.supportticket.recorded": ("SupportTicket", ("ticket_id",)),
    "sales.deal.created": ("Deal", ("deal_key",)),
    "sales.salescommitment.recorded": ("SalesCommitment", ("commitment_id",)),
}


def spread(values: list[int]) -> dict:
    ordered = sorted(values)
    if not ordered:
        return {"records": 0}
    at = lambda share: ordered[min(len(ordered) - 1, int(share * len(ordered)))]  # noqa: E731
    return {
        "records": len(ordered),
        "median": median(ordered),
        "p90": at(0.9),
        "p99": at(0.99),
        "most": ordered[-1],
    }


def integrity(events: list[dict]) -> dict:
    """Things a real system guarantees, or a reader would spot at once if they were wrong."""
    from datetime import datetime

    moment = {
        e["event_id"]: datetime.fromisoformat(e["occurred_at"].replace("Z", "+00:00"))
        for e in events
    }
    people_areas = ("finance", "procure", "hr", "sales")
    by_people = [
        moment[e["event_id"]] for e in events if e["session_id"].rsplit("-", 1)[0] in people_areas
    ]
    in_hours = sum(m.weekday() < 5 and 8 <= m.hour < 19 for m in by_people)
    parents = [(e, e["parent_event_id"]) for e in events if "parent_event_id" in e]
    first_seen: dict[str, list[tuple[int, object]]] = defaultdict(list)
    fields = {"po_id": "procure.purchaseorder.recorded", "ticket_id": "support.supportticket.recorded",
              "incident_key": "incops.incident.opened", "deal_key": "sales.deal.created",
              "grant_id": "security.accessgrant.recorded", "approval_id": "procure.approval.recorded"}  # fmt: skip
    seen: set[str] = set()
    for event in events:
        for field, creator in fields.items():
            value = event["payload"].get(field)
            if event["event_type"] == creator and value not in seen:
                seen.add(value)
                first_seen[field].append((int(value.rsplit("-", 1)[1]), moment[event["event_id"]]))
    out_of_order = {
        field: sum(a[0] > b[0] for a, b in zip(found, found[1:], strict=False))
        for field, found in first_seen.items()
    }
    closed = [e["payload"] for e in events if e["event_type"] == "sales.deal.closed"]
    contradictions = sum(
        (p["outcome"] == "won") != p["closing_note"].startswith(("Signed", "Expanded"))
        for p in closed
    )
    business_dates = ("issued_on", "approved_on", "granted_on", "revoked_on", "opened_on", "closed_on",
                      "settled_on", "signed_on", "received_on", "effective_on")  # fmt: skip
    future = sum(
        event["payload"][field] > event["occurred_at"][:10]
        for event in events for field in business_dates if event["payload"].get(field)
    )  # fmt: skip
    return {
        "people_events_in_weekday_office_hours": round(in_hours / max(1, len(by_people)), 3),
        "causes_missing_or_later_than_their_effect": sum(
            parent not in moment or moment[parent] >= moment[e["event_id"]] for e, parent in parents
        ),
        "identifiers_created_out_of_number_order": out_of_order,
        "closed_deals_whose_note_contradicts_the_outcome": contradictions,
        "business_dates_later_than_the_event": future,
        "distinct_trace_ids": len({e["trace_id"] for e in events}),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", default="company")
    args = parser.parse_args()
    here = ROOT / args.dataset
    events = [
        json.loads(line) for line in (here / "inputs" / "events.jsonl").read_text().splitlines()
    ]
    records: dict[str, set] = defaultdict(set)
    links: dict[str, Counter] = defaultdict(Counter)

    def link(name: str, owner) -> None:
        links[name][owner] += 1

    (
        invoices_with_order,
        orders_approved,
        grants_revoked,
        incidents_with_deploy,
        tickets_escalated,
    ) = set(), set(), set(), set(), set()
    reviewed, changes_deployed, commitments_met, deals_handed = set(), set(), set(), set()
    supplier_spellings: dict[str, set] = defaultdict(set)
    for event in events:
        kind, payload = event["event_type"], event["payload"]
        if kind in RECORDS:
            name, fields = RECORDS[kind]
            records[name].add(tuple(payload[field] for field in fields))
        if kind == "procure.purchaseorder.recorded":
            link("purchase orders per supplier", payload["supplier"])
        elif kind == "procure.approval.recorded":
            link("approvals per approver", payload["employee_id"])
            orders_approved.add(payload["po_id"])
        elif kind == "finance.billed_against.recorded":
            link("invoices per purchase order", payload["po_id"])
            invoices_with_order.add(payload["invoice_id"])
        elif kind == "finance.vendorinvoice.recorded":
            supplier_spellings[
                " ".join(payload["supplier"].lower().replace(",", "").replace(".", "").split())
            ].add(payload["supplier"])
        elif kind == "security.granted_to.recorded":
            link("access grants per employee", payload["employee_id"])
        elif kind == "security.accessgrant.recorded":
            if payload.get("revoked_on"):
                grants_revoked.add(payload["grant_id"])
        elif kind == "pdlc.change.created":
            link("changes per service", payload["repo"])
        elif kind == "pdlc.change.reviewed":
            link("reviews per reviewer", payload["reviewer"])
            reviewed.add((payload["repo"], payload["number"]))
        elif kind == "pdlc.service.deployed":
            link("deployments per service", payload["service"])
            link("changes per deployment", payload["artifact_id"])
            links["changes per deployment"][payload["artifact_id"]] = len(payload["change_numbers"])
            changes_deployed.update(
                (payload["repo"], number) for number in payload["change_numbers"]
            )
        elif kind == "pdlc.release.published":
            links["changes per release"][(payload["repo"], payload["version"])] = len(
                payload["entries"]
            )
        elif kind == "incops.incident.opened":
            link("incidents per service", payload["service"])
        elif kind == "incops.associated_deployment.recorded":
            incidents_with_deploy.add(payload["incident_key"])
        elif kind == "support.supportticket.recorded":
            link("tickets per account", payload["account"])
        elif kind == "support.escalated_to.recorded":
            link("tickets per incident", payload["incident_key"])
            tickets_escalated.add(payload["ticket_id"])
        elif kind == "sales.deal.created":
            link("deals per account", payload["account"])
        elif kind == "generic.handoff.logged":
            deals_handed.add(payload["deal_key"])
        elif kind == "sales.fulfilled_by_release.recorded":
            commitments_met.add(payload["commitment_id"])

    def share(part: int, whole: str) -> float:
        return round(part / max(1, len(records[whole])), 3)

    checks = integrity(events)
    first_words = Counter(name.split()[0] for name in links["purchase orders per supplier"])
    sessions = Counter(event["session_id"] for event in events)
    by_area = Counter(event["session_id"].rsplit("-", 1)[0] for event in events)
    profile = {
        "events": len(events),
        "first": events[0]["occurred_at"],
        "last": events[-1]["occurred_at"],
        "events_with_a_cause": round(sum("parent_event_id" in e for e in events) / len(events), 3),
        "events_per_area": dict(by_area.most_common()),
        "records": {name: len(found) for name, found in sorted(records.items())},
        "records_total": sum(len(found) for found in records.values()),
        "links_per_record": {
            name: spread(list(counts.values())) for name, counts in sorted(links.items())
        },
        "share_missing_a_usual_link": {
            "purchase orders never approved": round(
                1 - share(len(orders_approved), "PurchaseOrder"), 3
            ),
            "invoices with no purchase order": round(
                1 - share(len(invoices_with_order), "VendorInvoice"), 3
            ),
            "changes never reviewed": round(1 - share(len(reviewed), "Change"), 3),
            "changes never deployed": round(
                1 - share(len(changes_deployed & records["Change"]), "Change"), 3
            ),
            "incidents with no deployment": round(
                1 - share(len(incidents_with_deploy), "Incident"), 3
            ),
            "tickets not tied to an incident": round(
                1 - share(len(tickets_escalated), "SupportTicket"), 3
            ),
            "commitments not yet met by a release": round(
                1 - share(len(commitments_met), "SalesCommitment"), 3
            ),
            "deals with no engineering handoff": round(1 - share(len(deals_handed), "Deal"), 3),
        },
        "access_grants_revoked": share(len(grants_revoked), "AccessGrant"),
        "look_alikes": {
            "suppliers": len(links["purchase orders per supplier"]),
            "suppliers sharing a first word with another": sum(
                first_words[name.split()[0]] > 1 for name in links["purchase orders per supplier"]
            ),
            "suppliers written more than one way on invoices": sum(
                len(found) > 1 for found in supplier_spellings.values()
            ),
        },
        "events_per_session": spread(list(sessions.values())),
        "events_per_record": round(
            len(events) / max(1, sum(len(found) for found in records.values())), 2
        ),
        "integrity": checks,
    }
    (here / "out").mkdir(exist_ok=True)
    (here / "out" / "profile.json").write_text(json.dumps(profile, indent=1) + "\n")
    print(json.dumps(profile, indent=1))


if __name__ == "__main__":
    main()
