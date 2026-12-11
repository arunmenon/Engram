"""Generate the scenario dataset: one fictional company's domain events.

Unlike the agent traces in ``inputs/events.jsonl``, these are the ontology
packs' own event types (``finance.vendorinvoice.recorded``,
``support.escalated_to.recorded``, ``pdlc.service.deployed`` ...), so the packs'
projection rules build the records and links directly and no language model is
involved. The company is built so that records have several kinds of link
(an employee signs approvals and holds access grants; an incident has support
tickets and a deployment; a change is deployed, released, reviewed and tied to
deals), which is where narrowing a search to one capability can matter.

Deterministic: the same seed writes the same file.
Run: ``python experiments/task_retrieval/build_scenario.py``
"""

from __future__ import annotations

import json
import random
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "scenario" / "inputs" / "events.jsonl"
SEED = 177
NAMESPACE = uuid.UUID("6f1f6b0e-0177-4c6e-9a55-5ce0a2d0e177")
START = datetime(2026, 1, 5, 8, 0, tzinfo=UTC)

SUPPLIERS = [
    "Brightwater Labor Group", "Kestrel Devices", "Northgate Freight", "Halcyon Cloud",
    "Pellucid Marine Logistics", "Orchard Office Supply", "Tallis Security Systems",
    "Meridian Telecom", "Quarry Data Services", "Larkspur Facilities", "Ironbridge Tooling",
    "Sable Analytics", "Fennel Catering", "Cobalt Print Works", "Wren Travel Partners",
    "Juniper Staffing", "Oakline Hardware", "Marlow Legal Services", "Vesper Energy",
    "Thistle Packaging", "Garnet Insurance Brokers", "Pike Street Design", "Alder Fleet Leasing",
    "Corbel Training Institute", "Saffron Translation",
]  # fmt: skip
ACCOUNTS = [
    "Aldgate Retail", "Benthic Shipping", "Calder Foods", "Dunmore Health", "Everline Airways",
    "Foxhall Media", "Greywell Bank", "Harrow Motors", "Inchmore Hotels", "Jessamy Pharma",
    "Kelso Mining", "Lindisfarne Energy", "Morven Textiles", "Nettlebed Schools", "Oronsay Games",
    "Penrose Insurance", "Quillfeather Books", "Rathlin Telecom", "Skerry Outdoor", "Tarbert Rail",
    "Ullswater Dairy", "Vane Robotics", "Wexcombe Legal", "Yarrow Cosmetics", "Zennor Travel",
]  # fmt: skip
RESOURCES = [
    "ERP general ledger", "payroll console", "prod database (orders)", "prod database (billing)",
    "customer data warehouse", "source control admin", "deploy pipeline", "VPN gateway",
    "badge system", "HR records system", "support desk admin", "CRM admin", "cloud billing console",
    "secrets vault", "incident paging tool", "data export tool", "finance reporting", "firewall console",
]  # fmt: skip
SERVICES = ["checkout", "billing", "catalog", "search", "notifications", "identity", "shipping", "reporting"]  # fmt: skip
SYMPTOMS = [
    "checkout page times out", "invoices show the wrong tax", "search returns no results",
    "password reset emails never arrive", "shipping labels fail to print", "reports export is empty",
    "login loops back to the sign-in page", "catalog images are missing", "duplicate charges appear",
    "order confirmation emails are delayed", "saved carts disappear", "address lookup is slow",
]  # fmt: skip
PROMISES = [
    "single sign-on for all staff", "audit log export", "EU data residency", "bulk order upload",
    "custom invoice templates", "real-time shipment tracking", "role-based reporting",
    "sandbox environment", "99.9% uptime reporting", "multi-currency checkout",
]  # fmt: skip
CHANGE_TITLES = [
    "Add retry to payment capture", "Cache catalog lookups", "Fix tax rounding", "Rework search ranking",
    "Add audit log export", "Tighten session timeout", "Batch notification sends", "Add SSO login",
    "Speed up report export", "Validate shipping addresses", "Add multi-currency totals",
    "Fix duplicate charge on retry", "Add bulk order upload", "Move images to object storage",
    "Add EU region routing", "Rate limit password resets",
]  # fmt: skip


class Scenario:
    def __init__(self) -> None:
        self.random = random.Random(SEED)
        self.events: list[dict] = []
        self.clock = START
        self.counters: dict[str, int] = {}

    def emit(self, domain: str, event_type: str, payload: dict, label: str) -> dict:
        """One event, a few minutes to a few hours after the previous one."""
        self.clock += timedelta(minutes=self.random.randint(7, 190))
        week = (self.clock - START).days // 7 + 1
        self.counters[label] = self.counters.get(label, 0) + 1
        source_id = f"{label}-{self.counters[label]:04d}"
        event_id = str(uuid.uuid5(NAMESPACE, source_id))
        session = f"{domain}-w{week:02d}"
        event = {
            "event_id": event_id,
            "event_type": event_type,
            "occurred_at": self.clock.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "session_id": session,
            "agent_id": "synthetic-agent",
            "trace_id": str(uuid.uuid5(NAMESPACE, session)),
            "payload_ref": f"synthetic:{event_id}",
            "payload": {
                **{k: v for k, v in payload.items() if v is not None},
                "source_event_id": source_id,
            },
        }
        self.events.append(event)
        return event

    def day(self) -> str:
        return self.clock.strftime("%Y-%m-%d")


def build() -> list[dict]:
    s = Scenario()
    r = s.random
    steps: list = []  # (callable) business steps, shuffled so domains interleave in time

    employees = [f"EMP-{1001 + i}" for i in range(40)]
    managers = employees[:8]
    orders = [f"PO-{50001 + i}" for i in range(110)]
    order_supplier = {po: r.choice(SUPPLIERS) for po in orders}

    for employee in employees:
        steps.append(
            lambda e=employee: s.emit(
                "hr",
                "hr.employment.recorded",
                {"employee_id": e, "employment_status": "active", "effective_on": s.day()},
                "hr-emp",
            )
        )
    for employee in r.sample(employees[8:], 10):
        status = r.choice(["on_leave", "terminated", "notice_period"])
        steps.append(
            lambda e=employee, st=status: s.emit(
                "hr",
                "hr.employment.recorded",
                {"employee_id": e, "employment_status": st, "effective_on": s.day()},
                "hr-status",
            )
        )

    for po in orders:
        steps.append(
            lambda p=po: s.emit(
                "procure",
                "procure.purchaseorder.recorded",
                {"po_id": p, "supplier": order_supplier[p], "issued_on": s.day()},
                "prc-po",
            )
        )
    for index, po in enumerate(r.sample(orders, 100)):
        approver = r.choice(managers)
        steps.append(
            lambda p=po, i=index, a=approver: s.emit(
                "procure",
                "procure.approval.recorded",
                {
                    "approval_id": f"APR-{70001 + i}",
                    "po_id": p,
                    "approved_on": s.day(),
                    "employee_id": a,
                },
                "prc-apr",
            )
        )

    invoices = [f"INV-{80001 + i}" for i in range(150)]
    for index, invoice in enumerate(invoices):
        po = r.choice(orders) if index < 135 else None
        supplier = order_supplier[po] if po else r.choice(SUPPLIERS)
        amount = f"{r.randint(400, 98000)}.{r.choice(['00', '50', '25', '80'])}"

        def invoice_step(inv=invoice, sup=supplier, amt=amount, order=po) -> None:
            settled = s.day() if r.random() < 0.5 else None
            s.emit(
                "finance",
                "finance.vendorinvoice.recorded",
                {
                    "invoice_id": inv,
                    "supplier": sup,
                    "currency": r.choice(["USD", "USD", "EUR", "GBP"]),
                    "amount_decimal": amt,
                    "settled_on": settled,
                },
                "fin-inv",
            )
            if order:
                s.emit(
                    "finance",
                    "finance.billed_against.recorded",
                    {"invoice_id": inv, "po_id": order},
                    "fin-bill",
                )

        steps.append(invoice_step)

    for index in range(170):
        holder = r.choice(employees)
        resource = r.choice(RESOURCES)

        def grant_step(i=index, h=holder, res=resource) -> None:
            grant = f"GRT-{30001 + i}"
            s.emit(
                "security",
                "security.accessgrant.recorded",
                {"grant_id": grant, "resource": res, "granted_on": s.day(), "revoked_on": None},
                "sec-grant",
            )
            s.emit(
                "security",
                "security.granted_to.recorded",
                {"grant_id": grant, "employee_id": h},
                "sec-holder",
            )

        steps.append(grant_step)

    # Software delivery: changes, reviews, deployments, releases
    changes: list[tuple[str, int]] = []
    deployments: list[dict] = []
    releases: list[tuple[str, str]] = []
    incidents: list[str] = []
    change_number = {service: 100 for service in SERVICES}
    for index in range(160):
        service = r.choice(SERVICES)
        change_number[service] += 1
        change = (f"acme/{service}", change_number[service])
        changes.append(change)
        title = r.choice(CHANGE_TITLES)

        def change_step(c=change, t=title, i=index) -> None:
            sha = uuid.uuid5(NAMESPACE, f"sha-{c}").hex[:12]
            work = [{"tracker": "jira", "external_key": f"ENG-{2000 + i // 2}"}]
            s.emit(
                "pdlc",
                "pdlc.change.created",
                {
                    "repo": c[0],
                    "number": c[1],
                    "title": t,
                    "body": f"{t} in {c[0]}.",
                    "head_sha": sha,
                    "files": [f"src/{c[0].split('/')[1]}/main.py"],
                    "work_items": work,
                },
                "eng-chg",
            )
            if r.random() < 0.65:
                s.emit(
                    "pdlc",
                    "pdlc.change.reviewed",
                    {
                        "repo": c[0],
                        "number": c[1],
                        "review_id": f"RV-{9000 + i}",
                        "verdict": r.choice(["approved", "approved", "changes_requested"]),
                        "reviewer": r.choice(employees),
                    },
                    "eng-rev",
                )
            s.emit(
                "pdlc",
                "pdlc.change.merged",
                {
                    "repo": c[0],
                    "number": c[1],
                    "title": t,
                    "body": f"{t} in {c[0]}.",
                    "files": [f"src/{c[0].split('/')[1]}/main.py"],
                    "merge_sha": sha,
                },
                "eng-merge",
            )

        steps.append(change_step)

    r.shuffle(steps)
    for step in steps:
        step()

    # Later steps refer to what exists, so they run after the first pass
    by_repo: dict[str, list[int]] = {}
    for repo, number in changes:
        by_repo.setdefault(repo, []).append(number)
    later: list = []
    for index in range(60):
        service = r.choice(SERVICES)
        repo = f"acme/{service}"
        numbers = r.sample(
            by_repo.get(repo, []), k=min(len(by_repo.get(repo, [])), r.randint(2, 4))
        )
        if not numbers:
            continue

        def deploy_step(svc=service, rp=repo, nums=numbers, i=index) -> None:
            environment = r.choice(["prod", "prod", "staging"])
            event = s.emit(
                "pdlc",
                "pdlc.service.deployed",
                {
                    "service": svc,
                    "environment": environment,
                    "artifact_id": f"build-{4000 + i}",
                    "repo": rp,
                    "change_numbers": sorted(nums),
                },
                "eng-dep",
            )
            deployments.append(
                {
                    "service": svc,
                    "environment": environment,
                    "artifact_id": f"build-{4000 + i}",
                    "started_at": event["occurred_at"],
                }
            )

        later.append(deploy_step)
    for index in range(20):
        repo = f"acme/{r.choice(SERVICES)}"
        numbers = r.sample(
            by_repo.get(repo, []), k=min(len(by_repo.get(repo, [])), r.randint(4, 7))
        )
        version = f"{r.randint(2, 5)}.{index}.0"
        if not numbers:
            continue
        releases.append((repo, version))
        later.append(
            lambda rp=repo, v=version, nums=numbers: s.emit(
                "pdlc",
                "pdlc.release.published",
                {
                    "repo": rp,
                    "version": v,
                    "has_breaking": r.random() < 0.2,
                    "entries": [
                        {"pr_number": n, "section": r.choice(["Features", "Fixes"])}
                        for n in sorted(nums)
                    ],
                },
                "eng-rel",
            )
        )
    r.shuffle(later)
    for step in later:
        step()

    final: list = []
    for index in range(40):
        key = f"INC-{9001 + index}"
        incidents.append(key)
        service = r.choice(SERVICES)
        symptom = r.choice(SYMPTOMS)
        deployment = (
            r.choice([d for d in deployments if d["service"] == service] or deployments)
            if index < 30
            else None
        )

        def incident_step(k=key, svc=service, sym=symptom, dep=deployment) -> None:
            region = r.choice(["us-east", "eu-west", "ap-south"])
            s.emit(
                "incops",
                "incops.incident.opened",
                {
                    "scope": "prod",
                    "incident_key": k,
                    "severity": r.choice(["SEV1", "SEV2", "SEV2", "SEV3"]),
                    "title": f"{svc}: {sym}",
                    "region": region,
                    "summary": f"Customers report that {sym}.",
                    "service": svc,
                },
                "inc-open",
            )
            if dep:
                s.emit(
                    "incops",
                    "incops.associated_deployment.recorded",
                    {
                        "incident_scope": "prod",
                        "incident_key": k,
                        "environment": dep["environment"],
                        "artifact_id": dep["artifact_id"],
                        "started_at": dep["started_at"],
                    },
                    "inc-dep",
                )
            s.emit(
                "incops",
                "incops.incident.updated",
                {
                    "scope": "prod",
                    "incident_key": k,
                    "status": "mitigating",
                    "message": r.choice(
                        [
                            "Rolled back the latest build.",
                            "Scaled the service up.",
                            "Disabled the new feature flag.",
                            "Failed over to the standby region.",
                        ]
                    ),
                    "update_seq": 1,
                    "service": svc,
                },
                "inc-upd",
            )
            if r.random() < 0.75:
                s.emit(
                    "incops",
                    "incops.incident.resolved",
                    {
                        "scope": "prod",
                        "incident_key": k,
                        "resolution_summary": r.choice(
                            [
                                "Rollback restored service.",
                                "Config fix deployed.",
                                "Capacity added.",
                                "Upstream provider recovered.",
                            ]
                        ),
                        "confirmed_root_cause": r.choice(
                            [
                                "a bad deploy",
                                "an expired certificate",
                                "a config typo",
                                "a traffic spike",
                                "a database lock",
                            ]
                        ),
                        "service": svc,
                    },
                    "inc-res",
                )

        final.append(incident_step)
    for index in range(130):
        account = r.choice(ACCOUNTS)
        symptom = r.choice(SYMPTOMS)
        escalate = index < 75

        def ticket_step(i=index, acc=account, sym=symptom, esc=escalate) -> None:
            ticket = f"SUP-{60001 + i}"
            s.emit(
                "support",
                "support.supportticket.recorded",
                {
                    "ticket_id": ticket,
                    "account": acc,
                    "summary": f"{acc} says {sym}.",
                    "opened_on": s.day(),
                    "closed_on": None,
                },
                "sup-tkt",
            )
            if esc and s.counters.get("inc-open"):
                opened = [
                    e["payload"]["incident_key"]
                    for e in s.events
                    if e["event_type"] == "incops.incident.opened"
                ]
                s.emit(
                    "support",
                    "support.escalated_to.recorded",
                    {
                        "ticket_id": ticket,
                        "incident_scope": "prod",
                        "incident_key": r.choice(opened[: max(1, len(opened) // 2)]),
                    },
                    "sup-esc",
                )

        final.append(ticket_step)
    for index in range(40):
        account = r.choice(ACCOUNTS)
        scope = r.choice(["na", "emea"])

        def deal_step(i=index, acc=account, sc=scope) -> None:
            deal = f"DEAL-{4001 + i}"
            amount = r.randint(20, 900) * 1000
            s.emit(
                "sales",
                "sales.deal.created",
                {
                    "scope": sc,
                    "deal_key": deal,
                    "account": acc,
                    "region": sc,
                    "summary": f"{acc} wants {r.choice(PROMISES)}.",
                    "stage": "qualified",
                    "amount_usd": amount,
                },
                "sal-deal",
            )
            if i < 30:
                repo, number = r.choice(changes)
                s.emit(
                    "sales",
                    "generic.handoff.logged",
                    {
                        "scope": sc,
                        "handoff_key": f"HND-{500 + i}",
                        "deal_key": deal,
                        "deal_scope": sc,
                        "repo": repo,
                        "number": number,
                        "summary": f"Engineering change needed for {acc}.",
                    },
                    "sal-hand",
                )
            if r.random() < 0.6:
                s.emit(
                    "sales",
                    "sales.deal.closed",
                    {
                        "scope": sc,
                        "deal_key": deal,
                        "account": acc,
                        "outcome": r.choice(["won", "won", "lost"]),
                        "final_amount_usd": amount,
                        "closing_note": r.choice(
                            [
                                "Signed after security review.",
                                "Lost on price.",
                                "Signed with a pilot first.",
                            ]
                        ),
                    },
                    "sal-close",
                )

        final.append(deal_step)
    for index in range(30):
        account = r.choice(ACCOUNTS)
        promise = r.choice(PROMISES)
        release = r.choice(releases) if index < 20 and releases else None

        def commitment_step(i=index, acc=account, p=promise, rel=release) -> None:
            commitment = f"COM-{2001 + i}"
            s.emit(
                "sales",
                "sales.salescommitment.recorded",
                {"commitment_id": commitment, "account": acc, "promise": p, "signed_on": s.day()},
                "sal-com",
            )
            if rel:
                s.emit(
                    "sales",
                    "sales.fulfilled_by_release.recorded",
                    {"commitment_id": commitment, "repo": rel[0], "version": rel[1]},
                    "sal-ful",
                )

        final.append(commitment_step)
    r.shuffle(final)
    for step in final:
        step()
    return s.events


if __name__ == "__main__":
    events = build()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text("".join(json.dumps(event, ensure_ascii=False) + "\n" for event in events))
    kinds: dict[str, int] = {}
    for event in events:
        kinds[event["event_type"]] = kinds.get(event["event_type"], 0) + 1
    print(
        json.dumps(
            {
                "events": len(events),
                "sessions": len({e["session_id"] for e in events}),
                "first": events[0]["occurred_at"],
                "last": events[-1]["occurred_at"],
                "by_type": kinds,
            },
            indent=1,
        )
    )
