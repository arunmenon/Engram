"""Generate the company dataset: one year of a fictional 600-person company's domain events.

The scenario dataset (``build_scenario.py``) is small and clean: every record has a
handful of links, so a search that follows every link returns a few records and has
nothing to get wrong. This generator keeps the same event types (the ontology packs'
own, so projection rules build records and links with no language model) and changes
the shape of the data:

- uneven connections: a few suppliers, approvers, services, accounts and incidents
  carry most of the links, most carry a few (rank-weighted draws, ``SKEW``);
- time that behaves like a business: weekdays, office hours, month-end invoice
  bursts, and every follow-up after the thing it follows;
- mess, at the rates in ``MESS``: missing links, a supplier spelled differently on
  an invoice, re-recorded invoices, access never revoked after someone leaves;
- look-alike records: the same supplier across quarters, the same service across
  incidents, suppliers and accounts whose names share a word;
- cause links between events (``parent_event_id``), so the core intents have
  something to weigh.

Every count in ``VOLUME`` and every rate in ``MESS`` is an assumption written down
before any retrieval was run on this dataset; ``profile_company.py`` measures what
was actually generated. Deterministic: the same seed and scale write the same file.

Run: ``python experiments/task_retrieval/build_company.py [--scale 1.0]``
"""

from __future__ import annotations

import argparse
import bisect
import json
import random
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SEED = 177
NAMESPACE = uuid.UUID("6f1f6b0e-0177-4c6e-9a55-5ce0a2d0c0de")
# Follow-ups run up to 60 days past the year; the ledger refuses events dated in the future
START = datetime(2025, 10, 6, tzinfo=UTC)
DAYS = 364

# Records per year at scale 1.0 (assumed for a 600-person software company)
VOLUME = {
    "employees": 600,
    "suppliers": 400,
    "purchase_orders": 6000,
    "access_grants": 8000,
    "resources": 120,
    "services": 40,
    "changes": 12000,
    "deployments": 4000,
    "releases": 300,
    "incidents": 500,
    "accounts": 600,
    "tickets": 10000,
    "deals": 900,
    "commitments": 500,
}
# How uneven each draw is: weight of rank n is 1 / n**skew (0 is even)
SKEW = {
    "supplier": 1.0,
    "approver": 0.8,
    "holder": 0.6,
    "resource": 0.9,
    "service": 0.9,
    "reviewer": 0.9,
    "account": 0.8,
    "incident_tickets": 1.2,
}
# Shares of records that carry each kind of mess
MESS = {
    "order_without_approval": 0.10,
    "order_approved_twice": 0.04,
    "invoice_without_order": 0.08,
    "invoice_supplier_spelled_differently": 0.06,
    "invoice_recorded_again": 0.02,
    "grant_revoked": 0.25,
    "leaver_grant_not_revoked": 0.30,
    "employee_status_change": 0.12,
    "change_without_review": 0.30,
    "incident_without_deployment": 0.30,
    "incident_unresolved": 0.15,
    "ticket_escalated": 0.12,
    "deal_with_handoff": 0.35,
    "deal_closed": 0.60,
    "commitment_fulfilled": 0.60,
}

NAME_FIRST = [
    "Brightwater",
    "Kestrel",
    "Northgate",
    "Halcyon",
    "Pellucid",
    "Orchard",
    "Tallis",
    "Meridian",
    "Quarry",
    "Larkspur",
    "Ironbridge",
    "Sable",
    "Fennel",
    "Cobalt",
    "Wren",
    "Juniper",
    "Oakline",
    "Marlow",
    "Vesper",
    "Thistle",
    "Garnet",
    "Pike",
    "Alder",
    "Corbel",
    "Saffron",
    "Aldgate",
    "Benthic",
    "Calder",
    "Dunmore",
    "Everline",
    "Foxhall",
    "Greywell",
    "Harrow",
    "Inchmore",
    "Jessamy",
    "Kelso",
    "Lindis",
    "Morven",
    "Nettle",
    "Oronsay",
    "Penrose",
    "Quill",
    "Rathlin",
    "Skerry",
    "Tarbert",
    "Ullswater",
    "Vane",
    "Wexcombe",
    "Yarrow",
    "Zennor",
]
SUPPLIER_SECOND = [
    "Labor Group",
    "Devices",
    "Freight",
    "Cloud",
    "Marine Logistics",
    "Office Supply",
    "Security Systems",
    "Telecom",
    "Data Services",
    "Facilities",
    "Tooling",
    "Analytics",
    "Catering",
    "Print Works",
    "Travel Partners",
    "Staffing",
    "Hardware",
    "Legal Services",
    "Energy",
    "Packaging",
    "Insurance Brokers",
    "Design",
    "Fleet Leasing",
    "Training",
    "Translation",
]
ACCOUNT_SECOND = [
    "Retail",
    "Shipping",
    "Foods",
    "Health",
    "Airways",
    "Media",
    "Bank",
    "Motors",
    "Hotels",
    "Pharma",
    "Mining",
    "Energy",
    "Textiles",
    "Schools",
    "Games",
    "Insurance",
    "Books",
    "Telecom",
    "Outdoor",
    "Rail",
    "Dairy",
    "Robotics",
    "Legal",
    "Cosmetics",
    "Travel",
]
SYSTEMS = [
    "ERP general ledger",
    "payroll console",
    "orders database",
    "billing database",
    "customer data warehouse",
    "source control",
    "deploy pipeline",
    "VPN gateway",
    "badge system",
    "HR records system",
    "support desk",
    "CRM",
    "cloud billing console",
    "secrets vault",
    "incident paging tool",
    "data export tool",
    "finance reporting",
    "firewall console",
    "identity provider",
    "log archive",
    "feature flag service",
    "container registry",
    "analytics workspace",
    "contract repository",
]
ACCESS_LEVELS = ["read", "write", "admin", "break-glass", "auditor"]
SERVICE_NAMES = [
    "checkout",
    "billing",
    "catalog",
    "search",
    "notifications",
    "identity",
    "shipping",
    "reporting",
    "payments",
    "pricing",
    "inventory",
    "returns",
    "recommendations",
    "reviews",
    "loyalty",
    "tax",
    "fraud",
    "sessions",
    "media",
    "exports",
    "imports",
    "webhooks",
    "audit",
    "gateway",
    "scheduler",
    "ledger",
    "invoicing",
    "onboarding",
    "messaging",
    "geocoding",
    "analytics",
    "experiments",
    "consent",
    "subscriptions",
    "coupons",
    "wishlists",
    "carts",
    "addresses",
    "profiles",
    "partners",
]
SYMPTOMS = [
    "the checkout page times out",
    "invoices show the wrong tax",
    "search returns no results",
    "password reset emails never arrive",
    "shipping labels fail to print",
    "the reports export is empty",
    "login loops back to the sign-in page",
    "catalog images are missing",
    "duplicate charges appear",
    "order confirmation emails are delayed",
    "saved carts disappear",
    "address lookup is slow",
    "refunds are stuck in pending",
    "coupons are rejected at payment",
    "the mobile app shows a blank order history",
    "webhooks are delivered twice",
    "prices differ between cart and checkout",
    "two-factor codes arrive late",
    "bulk uploads fail halfway",
    "dashboards show stale numbers",
]
TICKET_WORDING = [
    "{account} says {symptom}.",
    "{account} reports that {symptom} since this morning.",
    "Customer {account}: {symptom}. Several users affected.",
    "{account} called again, {symptom}.",
    "Urgent from {account}: {symptom}, blocking their team.",
    "{account} asked for an update because {symptom}.",
]
MITIGATIONS = [
    "Rolled back the latest build.",
    "Scaled the service up.",
    "Disabled the new feature flag.",
    "Failed over to the standby region.",
    "Restarted the stuck workers.",
    "Raised the connection pool limit.",
    "Paused the batch job.",
    "Routed traffic away from the bad zone.",
]
ROOT_CAUSES = [
    "a bad deploy",
    "an expired certificate",
    "a config typo",
    "a traffic spike",
    "a database lock",
    "a full disk",
    "a slow upstream provider",
    "a missing index",
    "a cache stampede",
]
CHANGE_VERBS = [
    "Add",
    "Fix",
    "Rework",
    "Speed up",
    "Remove",
    "Tighten",
    "Batch",
    "Validate",
    "Cache",
    "Log",
]
CHANGE_OBJECTS = [
    "retry on timeout",
    "tax rounding",
    "ranking of results",
    "audit log export",
    "session timeout",
    "notification sends",
    "single sign-on login",
    "report export",
    "address checks",
    "multi-currency totals",
    "duplicate charge on retry",
    "bulk upload",
    "image storage",
    "region routing",
    "rate limits",
    "error messages",
    "pagination",
    "health checks",
    "connection pooling",
    "feature flag cleanup",
    "schema migration",
    "dependency upgrade",
    "input validation",
    "background job queue",
    "access checks",
]
PROMISES = [
    "single sign-on for all staff",
    "audit log export",
    "EU data residency",
    "bulk order upload",
    "custom invoice templates",
    "real-time shipment tracking",
    "role-based reporting",
    "a sandbox environment",
    "99.9% uptime reporting",
    "multi-currency checkout",
    "a dedicated support line",
    "quarterly security reviews",
    "an on-premise connector",
    "priority incident updates",
    "custom data retention",
]
CLOSING_NOTES = [
    "Signed after security review.",
    "Lost on price.",
    "Signed with a pilot first.",
    "Lost to an incumbent vendor.",
    "Signed after a discount on year one.",
    "Stalled in legal review.",
]


class Company:
    def __init__(self, scale: float) -> None:
        self.random = random.Random(SEED)
        self.scale = scale
        self.events: list[dict] = []
        self.created = 0

    def count(self, name: str) -> int:
        return max(4, round(VOLUME[name] * self.scale))

    def chance(self, name: str) -> bool:
        return self.random.random() < MESS[name]

    def ranked(self, items: list, skew_name: str) -> RankedDraw:
        return RankedDraw(self.random, items, SKEW[skew_name])

    def working_moment(self, earliest_day: int = 0, month_end_pull: float = 0.0) -> datetime:
        """A moment in the year: mostly weekdays and office hours, a little busier later on."""
        r = self.random
        while True:
            day = earliest_day + int((DAYS - earliest_day) * r.random() ** 0.9)
            moment = START + timedelta(days=min(day, DAYS - 1))
            if moment.weekday() < 5 or r.random() < 0.08:
                break
        if r.random() < month_end_pull:
            next_month = (moment.replace(day=28) + timedelta(days=4)).replace(day=1)
            moment = min(
                next_month - timedelta(days=r.randint(1, 3)), START + timedelta(days=DAYS - 1)
            )
        hour = r.triangular(7, 20, 11) if r.random() < 0.92 else r.uniform(0, 24)
        return moment.replace(hour=0) + timedelta(hours=hour, seconds=r.randint(0, 59))

    def after(self, moment: datetime, low_hours: float, high_hours: float) -> datetime:
        """A follow-up: later than ``moment``, usually nearer the low end."""
        hours = low_hours + (high_hours - low_hours) * self.random.random() ** 2
        return moment + timedelta(hours=hours, seconds=self.random.randint(60, 3599))

    def emit(
        self,
        moment: datetime,
        domain: str,
        event_type: str,
        payload: dict,
        label: str,
        cause: dict | None = None,
    ) -> dict:
        self.created += 1
        source_id = f"{label}-{self.created:06d}"
        event = {
            "event_id": str(uuid.uuid5(NAMESPACE, source_id)),
            "event_type": event_type,
            "occurred_at": moment,
            "session_id": domain,
            "agent_id": f"{domain}-system",
            "payload": {
                **{k: v for k, v in payload.items() if v is not None},
                "source_event_id": source_id,
            },
        }
        if cause is not None:
            event["parent_event_id"] = cause["event_id"]
            if event["occurred_at"] <= cause["occurred_at"]:
                event["occurred_at"] = cause["occurred_at"] + timedelta(seconds=61)
        self.events.append(event)
        return event

    def finished(self) -> list[dict]:
        """Events in time order; one session per business area per day."""
        end = START + timedelta(days=DAYS + 60)
        ordered = sorted(
            (event for event in self.events if event["occurred_at"] < end),
            key=lambda event: event["occurred_at"],
        )
        kept = {event["event_id"] for event in ordered}
        for event in ordered:
            moment = event["occurred_at"]
            session = f"{event['session_id']}-{moment:%Y%m%d}"
            event["session_id"] = session
            event["trace_id"] = str(uuid.uuid5(NAMESPACE, session))
            event["payload_ref"] = f"synthetic:{event['event_id']}"
            event["occurred_at"] = moment.strftime("%Y-%m-%dT%H:%M:%SZ")
            if event.get("parent_event_id") not in kept:
                event.pop("parent_event_id", None)
        return ordered


class RankedDraw:
    """Draw from a list where the first items are picked far more often than the last."""

    def __init__(self, source: random.Random, items: list, skew: float) -> None:
        self.source, self.items = source, list(items)
        total, self.cumulative = 0.0, []
        for rank in range(1, len(self.items) + 1):
            total += 1 / rank**skew
            self.cumulative.append(total)

    def one(self):
        return self.items[
            bisect.bisect_left(self.cumulative, self.source.random() * self.cumulative[-1])
        ]


def names(source: random.Random, seconds: list[str], wanted: int) -> list[str]:
    """Company names; many share a first word, so names alone do not identify one."""
    combined = [f"{first} {second}" for first in NAME_FIRST for second in seconds]
    source.shuffle(combined)
    chosen = combined[:wanted]
    for extra in range(wanted - len(chosen)):
        chosen.append(
            f"{combined[extra % len(combined)]} {['International', 'Holdings', 'Northern', 'Pacific'][extra // len(combined) % 4]}"
        )
    return chosen


def respelled(source: random.Random, name: str) -> str:
    """The same supplier as a clerk might type it."""
    return source.choice(
        [
            name.upper(),
            f"{name} Ltd.",
            f"{name}, Inc",
            name.replace(" ", "  ", 1),
            name[:-1],
            f"The {name}",
        ]
    )


def day_of(moment: datetime) -> str:
    return moment.strftime("%Y-%m-%d")


def before(moments: list[datetime], moment: datetime) -> int:
    """How many of the sorted ``moments`` are earlier than ``moment``."""
    return bisect.bisect_left(moments, moment)


def build(scale: float = 1.0) -> list[dict]:
    c = Company(scale)
    r = c.random

    # People
    employees = [f"EMP-{1001 + i}" for i in range(c.count("employees"))]
    managers = employees[: max(4, len(employees) // 10)]
    left_on: dict[str, datetime] = {}
    for index, employee in enumerate(employees):
        joined = (
            START + timedelta(hours=8, minutes=index)
            if index < len(employees) * 0.8
            else c.working_moment()
        )
        hired = c.emit(
            joined,
            "hr",
            "hr.employment.recorded",
            {
                "employee_id": employee,
                "employment_status": "active",
                "effective_on": day_of(joined),
            },
            "hr-emp",
        )
        if employee not in managers and c.chance("employee_status_change"):
            changed = c.after(joined, 24 * 20, 24 * 300)
            status = r.choice(["on_leave", "terminated", "terminated", "notice_period"])
            c.emit(
                changed,
                "hr",
                "hr.employment.recorded",
                {
                    "employee_id": employee,
                    "employment_status": status,
                    "effective_on": day_of(changed),
                },
                "hr-status",
                hired,
            )
            if status == "terminated":
                left_on[employee] = changed

    # Buying: purchase orders, approvals, invoices
    suppliers = names(r, SUPPLIER_SECOND, c.count("suppliers"))
    supplier_draw = c.ranked(suppliers, "supplier")
    approver_draw = c.ranked(managers, "approver")
    approval_number = invoice_number = 0
    for index in range(c.count("purchase_orders")):
        order, supplier = f"PO-{50001 + index}", supplier_draw.one()
        issued = c.working_moment()
        order_event = c.emit(
            issued,
            "procure",
            "procure.purchaseorder.recorded",
            {"po_id": order, "supplier": supplier, "issued_on": day_of(issued)},
            "prc-po",
        )
        approvals = (
            0
            if c.chance("order_without_approval")
            else 2
            if c.chance("order_approved_twice")
            else 1
        )
        approved = issued
        for _ in range(approvals):
            approval_number += 1
            approved = c.after(approved, 1, 24 * 10)
            c.emit(
                approved,
                "procure",
                "procure.approval.recorded",
                {
                    "approval_id": f"APR-{70000 + approval_number}",
                    "po_id": order,
                    "approved_on": day_of(approved),
                    "employee_id": approver_draw.one(),
                },
                "prc-apr",
                order_event,
            )
        # Most orders are billed once; standing orders are billed month after month
        billed_times = (
            r.choice([0, 1, 1, 1, 1, 1, 2, 2, 3]) if r.random() < 0.96 else r.randint(6, 12)
        )
        received = issued
        for _ in range(billed_times):
            invoice_number += 1
            received = c.after(received, 24 * 5, 24 * 45)
            record_invoice(
                c, f"INV-{80000 + invoice_number}", supplier, received, order, order_event
            )
    for _ in range(round(invoice_number * MESS["invoice_without_order"])):
        invoice_number += 1
        record_invoice(
            c,
            f"INV-{80000 + invoice_number}",
            supplier_draw.one(),
            c.working_moment(month_end_pull=0.3),
            None,
            None,
        )

    # Access: grants, holders, revocations
    resources = [f"{system} ({level})" for system in SYSTEMS for level in ACCESS_LEVELS][
        : c.count("resources")
    ]
    holder_order = employees[:]
    r.shuffle(holder_order)
    holder_draw, resource_draw = c.ranked(holder_order, "holder"), c.ranked(resources, "resource")
    held: set[tuple[str, str]] = set()
    for index in range(c.count("access_grants")):
        grant = f"GRT-{30001 + index}"
        # Nobody is granted the same access twice
        for _attempt in range(8):
            holder, resource = holder_draw.one(), resource_draw.one()
            if (holder, resource) not in held:
                break
        held.add((holder, resource))
        granted = c.working_moment()
        if holder in left_on and granted > left_on[holder]:
            # Access is granted while someone still works here, never before the year starts
            earliest = START + timedelta(days=1)
            granted = earliest + (left_on[holder] - earliest) * r.random()
        grant_event = c.emit(
            granted,
            "security",
            "security.accessgrant.recorded",
            {"grant_id": grant, "resource": resource, "granted_on": day_of(granted)},
            "sec-grant",
        )
        c.emit(
            granted + timedelta(seconds=61),
            "security",
            "security.granted_to.recorded",
            {"grant_id": grant, "employee_id": holder},
            "sec-holder",
            grant_event,
        )
        revoked = None
        if holder in left_on:
            if not c.chance("leaver_grant_not_revoked"):
                revoked = c.after(left_on[holder], 1, 24 * 14)
        elif c.chance("grant_revoked"):
            revoked = c.after(granted, 24 * 20, 24 * 250)
        if revoked:
            c.emit(
                revoked,
                "security",
                "security.accessgrant.recorded",
                {
                    "grant_id": grant,
                    "resource": resource,
                    "granted_on": day_of(granted),
                    "revoked_on": day_of(revoked),
                },
                "sec-revoke",
                grant_event,
            )

    # Software delivery: changes, reviews, deployments, releases
    services = SERVICE_NAMES[: c.count("services")]
    service_draw, reviewer_draw = (
        c.ranked(services, "service"),
        c.ranked(holder_order[::-1], "reviewer"),
    )
    change_number = {service: 100 for service in services}
    merged: dict[str, list[tuple[datetime, int, dict]]] = {service: [] for service in services}
    for index in range(c.count("changes")):
        service = service_draw.one()
        change_number[service] += 1
        repo, number = f"acme/{service}", change_number[service]
        title = f"{r.choice(CHANGE_VERBS)} {r.choice(CHANGE_OBJECTS)}"
        opened = c.working_moment()
        sha = uuid.uuid5(NAMESPACE, f"sha-{repo}-{number}").hex[:12]
        files = [f"src/{service}/{r.choice(['main', 'api', 'models', 'jobs', 'config'])}.py"]
        body = f"{title} in the {service} service."
        created = c.emit(
            opened,
            "pdlc",
            "pdlc.change.created",
            {
                "repo": repo,
                "number": number,
                "title": title,
                "body": body,
                "head_sha": sha,
                "files": files,
                "work_items": [{"tracker": "jira", "external_key": f"ENG-{2000 + index // 2}"}],
            },
            "eng-chg",
        )
        last = created
        if not c.chance("change_without_review"):
            last = c.emit(
                c.after(opened, 1, 72),
                "pdlc",
                "pdlc.change.reviewed",
                {
                    "repo": repo,
                    "number": number,
                    "review_id": f"RV-{90000 + index}",
                    "verdict": r.choice(["approved", "approved", "approved", "changes_requested"]),
                    "reviewer": reviewer_draw.one(),
                },
                "eng-rev",
                created,
            )
        merge = c.emit(
            c.after(last["occurred_at"], 0.5, 48),
            "pdlc",
            "pdlc.change.merged",
            {
                "repo": repo,
                "number": number,
                "title": title,
                "body": body,
                "files": files,
                "merge_sha": sha,
            },
            "eng-merge",
            last,
        )
        merged[service].append((merge["occurred_at"], number, merge))
    for service in services:
        merged[service].sort(key=lambda entry: entry[0])
    merge_times = {service: [entry[0] for entry in merged[service]] for service in services}

    deployed: dict[str, list[tuple[datetime, dict, dict]]] = {service: [] for service in services}
    for index in range(c.count("deployments")):
        service = service_draw.one()
        started = c.working_moment(earliest_day=7)
        ready = before(merge_times[service], started)
        if not ready:
            continue
        # A deployment ships the changes merged most recently before it
        shipped = merged[service][max(0, ready - r.randint(1, 6)) : ready]
        environment = r.choice(["prod", "prod", "prod", "staging"])
        identity = {
            "service": service,
            "environment": environment,
            "artifact_id": f"build-{40000 + index}",
        }
        event = c.emit(
            started,
            "pdlc",
            "pdlc.service.deployed",
            {
                **identity,
                "repo": f"acme/{service}",
                "change_numbers": sorted(entry[1] for entry in shipped),
            },
            "eng-dep",
            shipped[-1][2],
        )
        deployed[service].append((event["occurred_at"], identity, event))
    for service in services:
        deployed[service].sort(key=lambda entry: entry[0])

    releases: dict[str, list[tuple[datetime, str]]] = {service: [] for service in services}
    release_marker = {service: 0 for service in services}
    release_moments = sorted(
        (c.working_moment(earliest_day=20), service_draw.one()) for _ in range(c.count("releases"))
    )
    for published, service in release_moments:
        ready = before(merge_times[service], published)
        included = merged[service][release_marker[service] : ready][-30:]
        if not included:
            continue
        release_marker[service] = ready
        version = f"{2 + len(releases[service]) // 10}.{len(releases[service]) % 10}.0"
        c.emit(
            published,
            "pdlc",
            "pdlc.release.published",
            {
                "repo": f"acme/{service}",
                "version": version,
                "has_breaking": r.random() < 0.15,
                "entries": [
                    {"pr_number": entry[1], "section": r.choice(["Features", "Fixes", "Fixes"])}
                    for entry in included
                ],
            },
            "eng-rel",
            included[-1][2],
        )
        releases[service].append((published, version))

    # Incidents and the support tickets around them
    incidents: list[dict] = []
    for index in range(c.count("incidents")):
        service, symptom = service_draw.one(), r.choice(SYMPTOMS)
        key, opened = f"INC-{9001 + index}", c.working_moment(earliest_day=10)
        fields = {"scope": "prod", "incident_key": key, "service": service}
        prod = [entry for entry in deployed[service] if entry[1]["environment"] == "prod"]
        recent = before([entry[0] for entry in prod], opened)
        suspect = (
            prod[recent - 1] if recent and not c.chance("incident_without_deployment") else None
        )
        start = c.emit(
            opened,
            "incops",
            "incops.incident.opened",
            {
                **fields,
                "severity": r.choice(["SEV1", "SEV2", "SEV2", "SEV3", "SEV3", "SEV3"]),
                "title": f"{service}: {symptom}",
                "region": r.choice(["us-east", "eu-west", "ap-south"]),
                "summary": f"Customers report that {symptom}.",
            },
            "inc-open",
            suspect[2] if suspect else None,
        )
        if suspect:
            c.emit(
                c.after(start["occurred_at"], 0.1, 6),
                "incops",
                "incops.associated_deployment.recorded",
                {
                    "incident_scope": "prod",
                    "incident_key": key,
                    "environment": "prod",
                    "artifact_id": suspect[1]["artifact_id"],
                    "started_at": suspect[0].strftime("%Y-%m-%dT%H:%M:%SZ"),
                },
                "inc-dep",
                start,
            )
        last = start
        for sequence in range(1, r.randint(1, 4) + 1):
            last = c.emit(
                c.after(last["occurred_at"], 0.2, 5),
                "incops",
                "incops.incident.updated",
                {
                    **fields,
                    "status": "mitigating",
                    "message": r.choice(MITIGATIONS),
                    "update_seq": sequence,
                },
                "inc-upd",
                last,
            )
        if not c.chance("incident_unresolved"):
            c.emit(
                c.after(last["occurred_at"], 0.5, 30),
                "incops",
                "incops.incident.resolved",
                {
                    **fields,
                    "resolution_summary": r.choice(
                        [
                            "Rollback restored service.",
                            "Config fix deployed.",
                            "Capacity added.",
                            "Upstream provider recovered.",
                            "Hotfix shipped.",
                        ]
                    ),
                    "confirmed_root_cause": r.choice(ROOT_CAUSES),
                },
                "inc-res",
                last,
            )
        incidents.append(
            {"key": key, "opened": start["occurred_at"], "symptom": symptom, "event": start}
        )
    incident_order = incidents[:]
    r.shuffle(incident_order)
    incident_draw = c.ranked(incident_order, "incident_tickets")

    accounts = names(r, ACCOUNT_SECOND, c.count("accounts"))
    account_draw = c.ranked(accounts, "account")
    for index in range(c.count("tickets")):
        ticket, account = f"SUP-{60001 + index}", account_draw.one()
        incident = incident_draw.one() if incidents and c.chance("ticket_escalated") else None
        opened = c.after(incident["opened"], 0.1, 48) if incident else c.working_moment()
        symptom = incident["symptom"] if incident and r.random() < 0.8 else r.choice(SYMPTOMS)
        closed = day_of(c.after(opened, 2, 24 * 12)) if r.random() < 0.7 else None
        raised = c.emit(
            opened,
            "support",
            "support.supportticket.recorded",
            {
                "ticket_id": ticket,
                "account": account,
                "opened_on": day_of(opened),
                "closed_on": closed,
                "summary": r.choice(TICKET_WORDING).format(account=account, symptom=symptom),
            },
            "sup-tkt",
            incident["event"] if incident else None,
        )
        if incident:
            c.emit(
                c.after(raised["occurred_at"], 0.1, 8),
                "support",
                "support.escalated_to.recorded",
                {"ticket_id": ticket, "incident_scope": "prod", "incident_key": incident["key"]},
                "sup-esc",
                raised,
            )

    # Sales: deals, handoffs to engineering, commitments and the releases that meet them
    for index in range(c.count("deals")):
        deal, account, scope = (
            f"DEAL-{4001 + index}",
            account_draw.one(),
            r.choice(["na", "na", "emea", "apac"]),
        )
        amount, opened = r.randint(20, 900) * 1000, c.working_moment()
        created = c.emit(
            opened,
            "sales",
            "sales.deal.created",
            {
                "scope": scope,
                "deal_key": deal,
                "account": account,
                "region": scope,
                "stage": "qualified",
                "summary": f"{account} wants {r.choice(PROMISES)}.",
                "amount_usd": amount,
            },
            "sal-deal",
        )
        if c.chance("deal_with_handoff"):
            service = service_draw.one()
            handed = c.after(opened, 24, 24 * 40)
            later = before(merge_times[service], handed)
            if later < len(merged[service]):
                c.emit(
                    handed,
                    "sales",
                    "generic.handoff.logged",
                    {
                        "scope": scope,
                        "handoff_key": f"HND-{5000 + index}",
                        "deal_key": deal,
                        "deal_scope": scope,
                        "repo": f"acme/{service}",
                        "number": merged[service][later][1],
                        "summary": f"Engineering change needed for {account}.",
                    },
                    "sal-hand",
                    created,
                )
        if c.chance("deal_closed"):
            c.emit(
                c.after(opened, 24 * 7, 24 * 120),
                "sales",
                "sales.deal.closed",
                {
                    "scope": scope,
                    "deal_key": deal,
                    "account": account,
                    "outcome": r.choice(["won", "won", "lost"]),
                    "final_amount_usd": amount,
                    "closing_note": r.choice(CLOSING_NOTES),
                },
                "sal-close",
                created,
            )
    for index in range(c.count("commitments")):
        commitment, account = f"COM-{2001 + index}", account_draw.one()
        signed = c.working_moment()
        promised = c.emit(
            signed,
            "sales",
            "sales.salescommitment.recorded",
            {
                "commitment_id": commitment,
                "account": account,
                "promise": r.choice(PROMISES),
                "signed_on": day_of(signed),
            },
            "sal-com",
        )
        service = service_draw.one()
        later = [entry for entry in releases[service] if entry[0] > signed + timedelta(days=14)]
        if later and c.chance("commitment_fulfilled"):
            c.emit(
                later[0][0] + timedelta(hours=r.randint(1, 72)),
                "sales",
                "sales.fulfilled_by_release.recorded",
                {"commitment_id": commitment, "repo": f"acme/{service}", "version": later[0][1]},
                "sal-ful",
                promised,
            )
    return c.finished()


def record_invoice(
    c: Company,
    invoice: str,
    supplier: str,
    received: datetime,
    order: str | None,
    order_event: dict | None,
) -> None:
    r = c.random
    if r.random() < 0.3:
        received = c.working_moment(
            earliest_day=min(DAYS - 1, max(0, (received - START).days)), month_end_pull=1.0
        )
    written = (
        respelled(r, supplier) if c.chance("invoice_supplier_spelled_differently") else supplier
    )
    amount = f"{r.choice([r.randint(40, 900), r.randint(900, 20000), r.randint(20000, 240000)])}.{r.choice(['00', '00', '50', '25', '80', '99'])}"
    fields = {
        "invoice_id": invoice,
        "supplier": written,
        "currency": r.choice(["USD", "USD", "USD", "EUR", "GBP"]),
        "amount_decimal": amount,
    }
    settled = day_of(c.after(received, 24 * 10, 24 * 75)) if r.random() < 0.7 else None
    first = c.emit(
        received,
        "finance",
        "finance.vendorinvoice.recorded",
        {**fields, "settled_on": settled},
        "fin-inv",
        order_event,
    )
    if order:
        c.emit(
            c.after(first["occurred_at"], 0.1, 72),
            "finance",
            "finance.billed_against.recorded",
            {"invoice_id": invoice, "po_id": order},
            "fin-bill",
            first,
        )
    if c.chance("invoice_recorded_again"):
        corrected = {
            **fields,
            "amount_decimal": f"{r.randint(40, 240000)}.00",
            "settled_on": settled,
        }
        c.emit(
            c.after(first["occurred_at"], 24, 24 * 20),
            "finance",
            "finance.vendorinvoice.recorded",
            corrected,
            "fin-fix",
            first,
        )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scale", type=float, default=1.0)
    parser.add_argument("--dataset", default="company")
    args = parser.parse_args()
    events = build(args.scale)
    output = ROOT / args.dataset / "inputs" / "events.jsonl"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("".join(json.dumps(event, ensure_ascii=False) + "\n" for event in events))
    sessions = {event["session_id"] for event in events}
    print(
        json.dumps(
            {
                "scale": args.scale,
                "events": len(events),
                "sessions": len(sessions),
                "first": events[0]["occurred_at"],
                "last": events[-1]["occurred_at"],
                "with_cause": sum("parent_event_id" in event for event in events),
            }
        )
    )


if __name__ == "__main__":
    main()
