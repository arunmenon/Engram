"""Generate the company dataset: one year of a fictional 600-person software company.

The scenario dataset (``build_scenario.py``) is small and clean: every record has a
handful of links, so a search that follows every link returns a few records and has
nothing to get wrong. This generator keeps the ontology packs' own event types (their
projection rules build records and links with no language model) and changes the shape
of the data. It was revised once after two independent realism reviews (Gemini 4 Neon
and Claude Opus 5.5, see ``company/reviews/``), before any retrieval ran on it.

- People have departments. Engineers write and review code, managers approve spending.
- Uneven connections: a few suppliers, services and accounts carry most of the links.
- Time behaves like a business: weekdays and office hours for people, any hour for
  incidents; every follow-up after the thing it follows; nothing dated in the future.
- Identifiers are handed out in time order, as a real system would.
- Text agrees with the facts beside it (a won deal has a winning note).
- Mess at the rates in ``MESS``: missing links, links to the wrong record, a name
  spelled differently, duplicates, credit notes, abandoned work, late paperwork,
  an identifier mentioned only in free text.
- Cause links (``parent_event_id``) only inside one system's own follow-ups.

Every count in ``VOLUME`` and every rate in ``MESS`` is an assumption; where the two
reviewers gave a range the value sits inside it. ``profile_company.py`` measures what
was generated. Limits that the fixed record types impose are listed in the README.
Deterministic: the same seed and scale write the same file.

Run: ``python experiments/task_retrieval/build_company.py [--scale 1.0]``
"""

from __future__ import annotations

import argparse
import bisect
import json
import random
import re
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SEED = 177
NAMESPACE = uuid.UUID("6f1f6b0e-0177-4c6e-9a55-5ce0a2d0c0de")
# The ledger refuses events dated in the future, so the year ends before the run date
START = datetime(2025, 12, 1, tzinfo=UTC)
DAYS = 365
END = START + timedelta(days=DAYS)

# Records created in the year at scale 1.0
VOLUME = {
    "employees": 600,
    "suppliers": 350,
    "purchase_orders": 2400,
    "access_grants_on_request": 4400,
    "services": 40,
    "changes": 20000,
    "deployments": 6000,
    "releases": 300,
    "incidents": 300,
    "accounts": 600,
    "tickets": 10000,
    "deals": 900,
    "commitments": 100,
}
DEPARTMENTS = {
    "engineering": 0.40, "sales": 0.15, "support": 0.12, "operations": 0.09, "finance": 0.06,
    "marketing": 0.06, "product": 0.05, "people": 0.03, "legal": 0.02, "security": 0.02,
}  # fmt: skip
# How uneven each draw is: weight of rank n is 1 / n**skew (0 is even)
SKEW = {
    "supplier": 0.7, "author": 0.7, "reviewer": 0.5, "holder": 0.5, "resource": 0.9,
    "service": 0.9, "incident_service": 0.5, "account": 0.6, "deal_account": 0.3,
    "incident_tickets": 1.0,
}  # fmt: skip
# Shares of records that carry each kind of mess
MESS = {
    "order_without_approval": 0.03,
    "order_approved_twice_when_large": 0.25,
    "order_standing": 0.12,
    "invoice_without_order": 0.30,
    "invoice_supplier_spelled_differently": 0.06,
    "invoice_billed_to_wrong_order": 0.01,
    "invoice_cites_unknown_order": 0.005,
    "invoice_sent_twice": 0.01,
    "invoice_is_credit_note": 0.03,
    "invoice_over_order_amount": 0.03,
    "paperwork_dated_earlier": 0.08,
    "employee_status_change": 0.12,
    "grant_revoked": 0.20,
    "leaver_keeps_some_access": 0.10,
    "change_by_bot": 0.08,
    "change_abandoned": 0.12,
    "change_without_review_human": 0.03,
    "change_without_review_bot": 0.50,
    "change_reviewed_twice": 0.20,
    "deployment_to_staging": 0.45,
    "deployment_rolled_back": 0.04,
    "incident_blamed_on_recent_deployment": 0.60,
    "incident_unresolved": 0.02,
    "ticket_escalated": 0.04,
    "ticket_mentions_incident_only_in_text": 0.02,
    "ticket_closed": 0.85,
    "account_spelled_differently": 0.04,
    "deal_closed": 0.60,
    "deal_won_when_closed": 0.30,
    "won_deal_with_handoff": 0.45,
    "commitment_fulfilled": 0.50,
}

STEMS_A = ["Bright", "North", "Hal", "Pell", "Iron", "Oak", "Mar", "Ves", "Gar", "Cor", "Ald", "Ben",
           "Cal", "Dun", "Ever", "Fox", "Grey", "Har", "Inch", "Jess", "Kel", "Lind", "Mor", "Nett",
           "Oron", "Pen", "Quill", "Rath", "Sker", "Tar", "Ulls", "Wex", "Yar", "Zen", "Stone", "Silver"]  # fmt: skip
STEMS_B = ["water", "gate", "cyon", "ucid", "bridge", "line", "low", "per", "net", "bel", "thic",
           "der", "more", "field", "hall", "well", "row", "ford", "amy", "so", "is", "ven", "le",
           "say", "rose", "feather", "lin", "ry", "bert", "mere", "combe", "wick", "nor", "haven", "crest"]  # fmt: skip
SUPPLIER_KINDS = {  # kind -> (name endings, share of suppliers, typical order amount)
    "cloud": (["Cloud", "Hosting", "Compute"], 0.06, 60000),
    "software": (["Software", "Labs", "Systems", "Analytics", "Data"], 0.30, 18000),
    "recruiting": (["Talent", "Staffing", "Search Partners"], 0.08, 25000),
    "legal": (["Legal", "LLP", "Law Group"], 0.05, 15000),
    "hardware": (["Devices", "Hardware", "Office Supply"], 0.10, 6000),
    "travel": (["Travel", "Events", "Catering"], 0.10, 3000),
    "facilities": (["Facilities", "Energy", "Telecom", "Security Services"], 0.10, 9000),
    "contractor": (["Consulting", "Design", "Studio"], 0.14, 12000),
    "insurance": (["Insurance Brokers", "Benefits", "Payroll Services"], 0.07, 40000),
}
LEGAL_ENDINGS = ["", "", "", " Ltd", " Inc", " LLC", " GmbH", " Group", " Co"]
INDUSTRIES = ["Retail", "Shipping", "Foods", "Health", "Airways", "Media", "Bank", "Motors", "Hotels",
              "Pharma", "Mining", "Energy", "Textiles", "Schools", "Games", "Insurance", "Books",
              "Telecom", "Outdoor", "Rail", "Dairy", "Robotics", "Cosmetics", "Travel", "Grocers"]  # fmt: skip
FIRST_NAMES = ["Ada", "Ben", "Chidi", "Dana", "Elif", "Farid", "Grace", "Hugo", "Ines", "Jun", "Kavya",
               "Liam", "Mina", "Noor", "Omar", "Priya", "Quinn", "Rosa", "Sven", "Tara", "Uma", "Viktor",
               "Wen", "Xavier", "Yara", "Zane", "Anika", "Bao", "Carmen", "Dev", "Esme", "Femi", "Gwen",
               "Hana", "Ivan", "Jorge", "Keiko", "Lars", "Mei", "Nia"]  # fmt: skip
LAST_NAMES = ["Okafor", "Lindqvist", "Nakamura", "Patel", "Moreau", "Haddad", "Kowalski", "Silva",
              "Ng", "Abara", "Fischer", "Rossi", "Chen", "Dubois", "Eze", "Garcia", "Hoang", "Ivanov",
              "Jensen", "Khan", "Larsen", "Mbeki", "Novak", "Ortiz", "Park", "Quint", "Reyes", "Sato",
              "Tanaka", "Usman", "Varga", "Walsh", "Xu", "Yilmaz", "Zhou", "Adler", "Brandt", "Costa",
              "Diaz", "Engel", "Farah", "Gupta", "Holm", "Iyer", "Joshi"]  # fmt: skip
EVERYONE_GETS = ["VPN gateway (user)", "badge system (user)", "HR self-service (user)", "email (user)",
                 "chat (user)", "expense tool (user)"]  # fmt: skip
SYSTEMS = ["source control", "deploy pipeline", "CRM", "support desk", "analytics workspace",
           "customer data warehouse", "feature flag service", "log archive", "container registry",
           "contract repository", "orders database", "billing database", "ERP general ledger",
           "cloud billing console", "incident paging tool", "data export tool", "finance reporting",
           "identity provider", "secrets vault", "payroll console", "firewall console"]  # fmt: skip
ACCESS_LEVELS = ["read", "write", "admin", "break-glass"]
SERVICE_GROUPS = {
    "commerce": ["checkout", "payments", "pricing", "carts", "coupons", "tax", "returns", "invoicing",
                 "subscriptions", "ledger", "billing", "inventory", "shipping", "catalog"],  # fmt: skip
    "identity": ["identity", "sessions", "profiles", "consent", "onboarding", "addresses", "fraud", "audit"],
    "messaging": ["notifications", "messaging", "webhooks", "partners", "gateway", "scheduler"],
    "insight": ["search", "reporting", "analytics", "exports", "imports", "recommendations", "reviews",
                "experiments", "media", "geocoding", "loyalty", "wishlists"],  # fmt: skip
}
SYMPTOMS = {  # group -> (what the incident title says, how customers put it)
    "commerce": [
        ("elevated checkout errors", ["we can't complete orders", "payment page keeps failing", "customers are abandoning at the pay step"]),
        ("duplicate charges on retry", ["a customer was charged twice", "we see double payments on our statement"]),
        ("wrong tax on invoices", ["the tax on our invoices looks wrong", "VAT is missing from this month's invoice"]),
        ("price mismatch between cart and checkout", ["the total changes when we go to pay", "basket price differs from the final price"]),
        ("refunds stuck in pending", ["our refund has not arrived", "refunds have shown pending for days"]),
    ],
    "identity": [
        ("login loop after sign-in", ["staff keep getting sent back to the login screen", "nobody can stay signed in"]),
        ("two-factor codes delayed", ["the security code arrives too late to use", "text codes are not coming through"]),
        ("password reset emails not sent", ["reset emails never arrive", "can't reset a password for a new starter"]),
    ],
    "messaging": [
        ("webhook deliveries duplicated", ["we received the same notification twice", "our system is getting repeat callbacks"]),
        ("order confirmation emails delayed", ["confirmation emails are hours late", "customers say they got no order email"]),
        ("API gateway returning 502", ["your API is giving us errors", "integration calls are failing on and off"]),
    ],
    "insight": [
        ("search returns no results", ["search shows nothing for products we know exist", "the search box is broken"]),
        ("report export empty", ["the export file has no rows", "monthly report downloads blank"]),
        ("dashboards showing stale data", ["numbers on the dashboard have not moved since yesterday", "charts look out of date"]),
        ("bulk import fails midway", ["our upload stops halfway", "import gives up after a few hundred rows"]),
    ],
}  # fmt: skip
EVERYDAY_TICKETS = [
    "how do we add a new user to our workspace", "please resend last month's invoice", "can we change the billing contact",
    "need help setting up single sign-on", "requesting a copy of the data processing agreement", "how do we export all orders to a spreadsheet",
    "a user left, how do we transfer their saved reports", "can the invoice show our purchase order number",
    "is there a way to schedule the weekly report", "feature request: approval step before refunds",
    "we were billed for more seats than we use", "how do we rotate our API key", "need a sandbox for our new developer",
    "the mobile app logs one user out every day", "product images look blurry after upload", "can we get a quote for 50 more seats",
    "address lookup picks the wrong city for one postcode", "where do we set the default currency", "one coupon code is rejected at payment",
    "asking for the uptime report for last quarter",
]  # fmt: skip
TICKET_OPENERS = ["{account}: {text}.", "{text} ({account})", "From {account}, {text}.", "{account} called, {text}.",
                  "Urgent, {account}: {text}.", "{account} asks again: {text}."]  # fmt: skip
ROOT_CAUSES = {  # confirmed root cause -> how it was resolved
    "a bad deploy": ["Rolled back the release.", "Reverted the change and redeployed."],
    "an expired certificate": ["Renewed the certificate and restarted the proxies."],
    "a config typo": ["Corrected the setting and reloaded the service."],
    "a traffic spike": ["Added capacity and raised the rate limits."],
    "a database lock": ["Killed the blocking query and added an index."],
    "a full disk": ["Cleared old logs and grew the volume."],
    "a slow upstream provider": ["Provider recovered; added a timeout and fallback."],
    "a cache stampede": ["Added request coalescing and warmed the cache."],
}
UPDATES = ["Investigating elevated error rates.", "Identified the failing component.", "Mitigation in progress.",
           "Error rates falling, monitoring.", "Paged the owning team.", "Customer comms sent."]  # fmt: skip
CHANGE_TITLES = {
    "commerce": ["Retry payment capture on timeout", "Fix tax rounding for mixed baskets", "Add multi-currency totals", "Prevent duplicate charge on retry",
                 "Validate coupon stacking rules", "Speed up cart price recalculation", "Handle partial refunds", "Add purchase order number to invoices"],
    "identity": ["Add single sign-on login", "Tighten session timeout", "Rate limit password resets", "Fix login redirect loop",
                 "Add audit log for role changes", "Support passkeys on sign-in", "Expire stale consent records"],
    "messaging": ["Deduplicate webhook deliveries", "Batch notification sends", "Add retry with backoff to callbacks", "Queue order emails separately",
                  "Return clearer gateway errors", "Add delivery status endpoint"],
    "insight": ["Rework search ranking", "Speed up report export", "Fix empty export on large ranges", "Refresh dashboards incrementally",
                "Resume bulk import after failure", "Add scheduled weekly report", "Index product synonyms"],
    "any": ["Upgrade test fixtures", "Remove unused feature flag", "Add health check endpoint", "Fix flaky integration test", "Improve error messages",
            "Refactor config loading", "Add pagination to list endpoint", "Tune connection pool", "Add request tracing", "Document local setup"],
}  # fmt: skip
CHANGE_BODIES = ["", "", "", "See the linked ticket for context.", "Adds tests for the new path and removes the old workaround.",
                 "Rollout is behind a flag; enable per region.", "No behaviour change expected. Checklist: tests, docs, migration.",
                 "Fixes a customer-reported problem. Verified in staging.", "Follow-up to the incident review."]  # fmt: skip
LIBRARIES = ["requests", "pydantic", "fastapi", "sqlalchemy", "redis", "boto3", "numpy", "orjson", "uvicorn", "cryptography"]  # fmt: skip
PROMISES = ["single sign-on for all staff", "audit log export", "EU data residency", "bulk order upload", "custom invoice templates",
            "real-time shipment tracking", "role-based reporting", "a sandbox environment", "uptime reporting", "multi-currency checkout",
            "a dedicated support line", "quarterly security reviews", "priority incident updates", "custom data retention"]  # fmt: skip
CLOSING_NOTES = {
    "won": ["Signed after security review.", "Signed with a pilot first.", "Signed after a discount on year one.", "Expanded from the existing contract."],
    "lost": ["Lost on price.", "Lost to an incumbent vendor.", "Stalled in legal review and went quiet.", "Budget was pulled for this year."],
}  # fmt: skip
TOKEN = re.compile(r"⟦([A-Z]+):(\d+)⟧")
NUMBERING = {"PO": ("PO-", 50000), "APR": ("APR-", 70000), "INV": ("INV-", 80000), "GRT": ("GRT-", 30000),
             "SUP": ("SUP-", 600000), "INC": ("INC-", 9000), "DEAL": ("DEAL-", 4000), "COM": ("COM-", 2000),
             "HND": ("HND-", 5000), "RV": ("RV-", 90000), "BLD": ("build-", 40000), "ENG": ("ENG-", 2000)}  # fmt: skip


class RankedDraw:
    """Draw from a list where the first items are picked far more often than the last."""

    def __init__(self, source: random.Random, items: list, skew: float) -> None:
        self.source, self.items = source, list(items)
        total, self.cumulative = 0.0, []
        for rank in range(1, len(self.items) + 1):
            total += 1 / rank**skew
            self.cumulative.append(total)

    def one(self):
        spot = self.source.random() * self.cumulative[-1]
        return self.items[bisect.bisect_left(self.cumulative, spot)]


class Company:
    def __init__(self, scale: float) -> None:
        self.random = random.Random(SEED)
        self.scale = scale
        self.events: list[dict] = []
        self.born: dict[str, datetime] = {}
        self.changes_born: dict[str, list[tuple[datetime, int]]] = {}
        self.tokens = 0

    def count(self, name: str) -> int:
        return max(4, round(VOLUME[name] * self.scale))

    def chance(self, name: str) -> bool:
        return self.random.random() < MESS[name]

    def ranked(self, items: list, skew_name: str) -> RankedDraw:
        return RankedDraw(self.random, items, SKEW[skew_name])

    def new(self, kind: str, moment: datetime) -> str:
        """A stand-in for an identifier; real numbers are handed out in time order at the end."""
        self.tokens += 1
        token = f"⟦{kind}:{self.tokens}⟧"
        self.born[token] = moment
        return token

    def new_change(self, repo: str, moment: datetime) -> int:
        self.tokens += 1
        self.changes_born.setdefault(repo, []).append((moment, -self.tokens))
        return -self.tokens

    def office_hours(self, day: datetime) -> datetime:
        """A moment in the working day; 3% of the time any hour, as people do work late."""
        r = self.random
        hour = r.uniform(0, 24) if r.random() < 0.03 else r.triangular(8, 18.5, 10.5)
        midnight = day.replace(hour=0, minute=0, second=0)
        return midnight + timedelta(hours=hour, seconds=r.randint(0, 59))

    def working_moment(self, earliest_day: int = 0) -> datetime:
        """A working moment in the year: weekdays, a little busier later on."""
        r = self.random
        while True:
            offset = earliest_day + int((DAYS - earliest_day) * r.random() ** 0.9)
            day = START + timedelta(days=offset)
            if day.weekday() < 5 or r.random() < 0.02:
                return self.office_hours(day)

    def any_moment(self, earliest_day: int = 0) -> datetime:
        seconds = self.random.randint(0, (DAYS - earliest_day) * 86400)
        return START + timedelta(days=earliest_day, seconds=seconds)

    def after(
        self, moment: datetime, low_hours: float, high_hours: float, people: bool = True
    ) -> datetime:
        """A follow-up: later than ``moment``, nearer the low end, in working time if people do it."""
        r = self.random
        hours = low_hours + (high_hours - low_hours) * r.random() ** 2
        later = moment + timedelta(hours=hours, seconds=r.randint(60, 3599))
        if not people or (later.weekday() < 5 and 8 <= later.hour < 18) or r.random() < 0.03:
            return later
        day = later if later.hour < 8 and later.weekday() < 5 else later + timedelta(days=1)
        while day.weekday() >= 5:
            day += timedelta(days=1)
        return max(self.office_hours(day), moment + timedelta(minutes=2))

    def dated(self, moment: datetime) -> str:
        """The date written on the paperwork: usually today, sometimes days earlier."""
        if self.chance("paperwork_dated_earlier"):
            moment -= timedelta(days=self.random.randint(1, 15))
        return max(moment, START).strftime("%Y-%m-%d")

    def emit(
        self,
        moment: datetime,
        area: str,
        event_type: str,
        payload: dict,
        label: str,
        follows: dict | None = None,
    ) -> dict:
        event = {
            "event_type": event_type,
            "occurred_at": moment,
            "area": area,
            "label": label,
            "payload": {k: v for k, v in payload.items() if v is not None},
            "follows": follows,
        }
        if follows is not None and moment <= follows["occurred_at"]:
            gap = timedelta(seconds=self.random.randint(61, 600))
            event["occurred_at"] = follows["occurred_at"] + gap
        self.events.append(event)
        return event

    def finished(self) -> list[dict]:
        """Events inside the year, in time order, identifiers numbered in order of creation."""
        ordered = sorted(
            (e for e in self.events if e["occurred_at"] < END), key=lambda e: e["occurred_at"]
        )
        final: dict[str, str] = {}
        by_kind: dict[str, list[tuple[datetime, str]]] = {}
        for token, moment in self.born.items():
            if moment < END:
                by_kind.setdefault(TOKEN.match(token).group(1), []).append((moment, token))
        for kind, born in by_kind.items():
            prefix, base = NUMBERING[kind]
            for position, (_moment, token) in enumerate(sorted(born), start=1):
                final[token] = f"{prefix}{base + position}"
        numbers: dict[int, int] = {}
        for repo, born in sorted(self.changes_born.items()):
            # The repository existed before this year, so numbering does not start at 1
            first = 100 + int(uuid.uuid5(NAMESPACE, repo).int % 4000)
            for position, (_moment, stand_in) in enumerate(sorted(born), start=1):
                numbers[stand_in] = first + position

        def settle(value):
            if isinstance(value, str):
                return TOKEN.sub(lambda match: final[match.group(0)], value)
            if isinstance(value, bool):
                return value
            if isinstance(value, int) and value < 0:
                return numbers[value]
            if isinstance(value, list):
                settled = [settle(item) for item in value]
                return sorted(settled) if all(isinstance(x, int) for x in settled) else settled
            if isinstance(value, dict):
                return {k: settle(v) for k, v in value.items()}
            return value

        counters: dict[str, int] = {}
        for event in ordered:
            counters[event["label"]] = counters.get(event["label"], 0) + 1
            source_id = f"{event['label']}-{counters[event['label']]:06d}"
            event["event_id"] = str(uuid.uuid5(NAMESPACE, source_id))
            event["payload"] = {**settle(event["payload"]), "source_event_id": source_id}
        written = []
        for event in ordered:
            moment, parent = event["occurred_at"], event["follows"]
            root = event
            while root["follows"] is not None:
                root = root["follows"]
            row = {
                "event_id": event["event_id"],
                "event_type": event["event_type"],
                "occurred_at": moment.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "session_id": f"{event['area']}-{moment:%Y%m%d}",
                "agent_id": f"{event['area']}-system",
                "trace_id": str(uuid.uuid5(NAMESPACE, "trace-" + root["event_id"])),
                "payload_ref": f"synthetic:{event['event_id']}",
                "payload": event["payload"],
            }
            if parent is not None:
                row["parent_event_id"] = parent["event_id"]
            written.append(row)
        return written


def respelled(source: random.Random, name: str) -> str:
    """The same company as a clerk might type it."""
    kind = source.randrange(7)
    if kind == 0:
        return name.upper()
    if kind == 1:
        return name.rstrip(".") + source.choice([" Ltd.", ", Inc", " Limited", " (UK)"])
    if kind == 2:
        return name.replace(" ", "  ", 1)
    if kind == 3 and len(name) > 5:
        spot = source.randrange(1, len(name) - 2)
        return name[:spot] + name[spot + 1] + name[spot] + name[spot + 2 :]
    if kind == 4:
        return "The " + name
    if kind == 5:
        return name.replace("Services", "Svcs").replace("Group", "Grp").lower()
    words = name.split()
    return f"{words[0]} {''.join(word[0] for word in words[1:]).upper()}" if len(words) > 1 else name[:-1]


def amount(source: random.Random, typical: float) -> float:
    """Money is long-tailed: most amounts near the typical one, a few many times larger."""
    value = typical * source.lognormvariate(0, 0.9)
    return round(value, -2) if source.random() < 0.4 else round(value, 2)


def money(value: float) -> str:
    return f"{value:.2f}"


def build(scale: float = 1.0) -> list[dict]:
    c = Company(scale)
    r = c.random
    stems = [a + b for a in STEMS_A for b in STEMS_B]
    r.shuffle(stems)

    # People: departments, managers, joiners and leavers
    staff_count = c.count("employees")
    founding_count = int(staff_count * 0.85)
    joined_at = sorted(
        [START + timedelta(hours=8, minutes=r.randint(0, 50)) for _ in range(founding_count)]
        + [c.working_moment(earliest_day=3) for _ in range(staff_count - founding_count)]
    )
    people: list[dict] = []
    departments = [
        name for name, share in DEPARTMENTS.items() for _ in range(max(1, round(share * staff_count)))
    ]
    r.shuffle(departments)
    handles: set[str] = set()
    for index, joined in enumerate(joined_at):
        first, last = r.choice(FIRST_NAMES), r.choice(LAST_NAMES)
        handle = (first[0] + last).lower()
        while handle in handles:
            handle += str(r.randint(2, 99))
        handles.add(handle)
        people.append({"id": f"EMP-{1001 + index}", "name": f"{first} {last}", "handle": handle, "joined": joined,
                       "department": departments[index % len(departments)], "left": None, "manager": None})  # fmt: skip
    by_department: dict[str, list[dict]] = {}
    for person in people:
        by_department.setdefault(person["department"], []).append(person)
    managers: dict[str, list[dict]] = {}
    for department, members in by_department.items():
        founding = [p for p in members if p["joined"] < START + timedelta(days=1)] or members
        managers[department] = r.sample(founding, max(1, len(members) // 9))
        for person in members:
            others = [m for m in managers[department] if m is not person] or managers[department]
            person["manager"] = r.choice(others)["id"]
    all_managers = {m["id"] for group in managers.values() for m in group}
    for person in people:
        hired = c.emit(person["joined"], "hr", "hr.employment.recorded",
                       {"employee_id": person["id"], "employment_status": "active",
                        "effective_on": person["joined"].strftime("%Y-%m-%d"), "name": person["name"],
                        "department": person["department"], "manager_id": person["manager"],
                        "email": f"{person['handle']}@acme.example"}, "hr-emp")  # fmt: skip
        if person["id"] not in all_managers and c.chance("employee_status_change"):
            changed = c.after(person["joined"], 24 * 20, 24 * 330)
            status = r.choice(["on_leave", "terminated", "terminated", "terminated", "notice_period"])
            c.emit(changed, "hr", "hr.employment.recorded",
                   {"employee_id": person["id"], "employment_status": status, "effective_on": c.dated(changed),
                    "name": person["name"], "department": person["department"]}, "hr-status", hired)  # fmt: skip
            if status == "terminated":
                person["left"] = changed

    def at_work(person: dict, moment: datetime) -> bool:
        return person["joined"] <= moment and (person["left"] is None or moment < person["left"])

    # Suppliers: a software company's vendors, each with one currency
    suppliers: list[dict] = []
    kinds = [
        kind
        for kind, (_endings, share, _typical) in SUPPLIER_KINDS.items()
        for _ in range(max(1, round(share * c.count("suppliers"))))
    ]
    for index, kind in enumerate(kinds):
        endings, _share, typical = SUPPLIER_KINDS[kind]
        if kind == "contractor" and r.random() < 0.5:
            name = f"{r.choice(FIRST_NAMES)} {r.choice(LAST_NAMES)} {r.choice(endings)}"
        elif kind == "legal" and r.random() < 0.5:
            name = f"{r.choice(LAST_NAMES)} & {r.choice(LAST_NAMES)} LLP"
        elif suppliers and r.random() < 0.10:
            # A sister company: the same first word as an existing supplier
            name = f"{r.choice(suppliers)['name'].split()[0]} {r.choice(endings)}"
        elif r.random() < 0.08:
            name = f"{''.join(r.choice('ABCDEGHKLMNPRSTV') for _ in range(3))} {r.choice(endings)}"
        elif r.random() < 0.8:
            name = f"{stems[index % len(stems)]} {r.choice(endings)}"
        else:
            name = stems[index % len(stems)]
        suppliers.append({"name": name + r.choice(LEGAL_ENDINGS), "kind": kind, "typical": typical,
                          "currency": r.choices(["USD", "EUR", "GBP"], [78, 12, 10])[0]})  # fmt: skip
    r.shuffle(suppliers)
    supplier_draw = c.ranked(suppliers, "supplier")
    finance_approvers = managers["finance"]
    orders_of: dict[str, list[tuple[datetime, str]]] = {}
    invoices_made = 0

    def record_invoice(supplier: dict, received: datetime, value: float, order: str | None) -> None:
        nonlocal invoices_made
        invoices_made += 1
        invoice = c.new("INV", received)
        written = supplier["name"]
        if c.chance("invoice_supplier_spelled_differently"):
            written = respelled(r, written)
        if c.chance("invoice_is_credit_note"):
            value = -abs(value) * r.uniform(0.05, 1.0)
        fields = {"invoice_id": invoice, "supplier": written, "currency": supplier["currency"],
                  "amount_decimal": money(value)}  # fmt: skip
        first = c.emit(received, "finance", "finance.vendorinvoice.recorded",
                       {**fields, "received_on": c.dated(received)}, "fin-inv")  # fmt: skip
        cited = order
        if order and c.chance("invoice_billed_to_wrong_order"):
            others = [po for moment, po in orders_of[supplier["name"]] if po != order and moment < received]
            cited = r.choice(others) if others else order
        elif c.chance("invoice_cites_unknown_order"):
            cited = f"PO-{r.randint(41000, 48999)}"
        if cited:
            c.emit(c.after(first["occurred_at"], 0.1, 72), "finance", "finance.billed_against.recorded",
                   {"invoice_id": invoice, "po_id": cited}, "fin-bill", first)  # fmt: skip
        if value > 0 and r.random() < 0.9:
            # Paid in the weekly payment run: the invoice is recorded again with its settlement date
            paid = c.after(received, 24 * 12, 24 * 70)
            paid += timedelta(days=(3 - paid.weekday()) % 7)
            c.emit(paid, "finance", "finance.vendorinvoice.recorded",
                   {**fields, "settled_on": paid.strftime("%Y-%m-%d")}, "fin-paid", first)  # fmt: skip
        if c.chance("invoice_sent_twice"):
            again = c.after(received, 24, 24 * 10)
            c.emit(again, "finance", "finance.vendorinvoice.recorded",
                   {**fields, "invoice_id": c.new("INV", again), "received_on": c.dated(again)}, "fin-inv")  # fmt: skip

    for _ in range(c.count("purchase_orders")):
        supplier = supplier_draw.one()
        issued = c.working_moment()
        requester = r.choice([p for p in people if at_work(p, issued)] or people)
        value = amount(r, supplier["typical"])
        order = c.new("PO", issued)
        orders_of.setdefault(supplier["name"], []).append((issued, order))
        standing = c.chance("order_standing")
        purpose = "standing order" if standing else "purchase"
        order_event = c.emit(issued, "procure", "procure.purchaseorder.recorded",
                             {"po_id": order, "supplier": supplier["name"], "issued_on": c.dated(issued),
                              "currency": supplier["currency"], "amount_decimal": money(value),
                              "requester": requester["id"], "department": requester["department"],
                              "description": f"{supplier['kind']} {purpose} for {requester['department']}"}, "prc-po")  # fmt: skip
        large = value > supplier["typical"] * 2.5
        signers = [] if c.chance("order_without_approval") and not large else [requester["manager"]]
        if signers and large and c.chance("order_approved_twice_when_large"):
            signers.append(r.choice(finance_approvers)["id"])
        approved = order_event
        for signer in signers:
            moment = c.after(approved["occurred_at"], 1, 24 * 8)
            approved = c.emit(moment, "procure", "procure.approval.recorded",
                              {"approval_id": c.new("APR", moment), "po_id": order, "approved_on": c.dated(moment),
                               "employee_id": signer}, "prc-apr", order_event)  # fmt: skip
        billed_times = r.randint(6, 12) if standing else r.choice([0, 1, 1, 1, 1, 2, 2, 3])
        received = issued
        for _bill in range(billed_times):
            received = c.after(received, 24 * (25 if standing else 5), 24 * (35 if standing else 50))
            share = value / max(1, billed_times) * r.uniform(0.8, 1.1)
            if c.chance("invoice_over_order_amount"):
                share *= r.uniform(1.1, 1.6)
            record_invoice(supplier, received, share, order)
    # Bills with no purchase order: rent, utilities, subscriptions, many of them monthly
    recurring = [s for s in suppliers if s["kind"] in ("facilities", "software", "cloud", "insurance")]
    without_order = MESS["invoice_without_order"]
    wanted = round(invoices_made * without_order / (1 - without_order))
    while wanted > 0:
        supplier = r.choice(recurring) if r.random() < 0.7 else supplier_draw.one()
        monthly, received = r.random() < 0.6, c.working_moment()
        value = amount(r, supplier["typical"] / 6)
        for _month in range(r.randint(4, 12) if monthly else 1):
            if received >= END or wanted <= 0:
                break
            record_invoice(supplier, received, value * r.uniform(0.97, 1.05), None)
            wanted -= 1
            received = c.after(received, 24 * 27, 24 * 33)

    # Access: what everyone gets on day one, then access on request; leavers lose theirs
    requestable = [f"{system} ({level})" for level in ACCESS_LEVELS for system in SYSTEMS]
    resource_draw = c.ranked(requestable, "resource")
    shuffled_people = people[:]
    r.shuffle(shuffled_people)
    holder_draw = c.ranked(shuffled_people, "holder")
    held: set[tuple[str, str]] = set()
    grants_of: dict[str, list[tuple[str, str, datetime, dict]]] = {}

    def grant(person: dict, resource: str, moment: datetime) -> None:
        if (person["id"], resource) in held:
            return
        held.add((person["id"], resource))
        token = c.new("GRT", moment)
        event = c.emit(moment, "security", "security.accessgrant.recorded",
                       {"grant_id": token, "resource": resource, "granted_on": c.dated(moment)}, "sec-grant")  # fmt: skip
        c.emit(moment + timedelta(seconds=r.randint(61, 900)), "security", "security.granted_to.recorded",
               {"grant_id": token, "employee_id": person["id"]}, "sec-holder", event)  # fmt: skip
        grants_of.setdefault(person["id"], []).append((token, resource, moment, event))

    for person in people:
        for resource in r.sample(EVERYONE_GETS, r.randint(4, 6)):
            grant(person, resource, c.after(person["joined"], 1, 48))
    for _ in range(c.count("access_grants_on_request")):
        person = holder_draw.one()
        moment = c.working_moment()
        if not at_work(person, moment):
            moment = c.after(person["joined"], 24, 24 * 20)
            if not at_work(person, moment):
                continue
        grant(person, resource_draw.one(), moment)
    for person in people:
        mine = grants_of.get(person["id"], [])
        keeps: set[int] = set()
        if person["left"] and mine and c.chance("leaver_keeps_some_access"):
            keeps = set(r.sample(range(len(mine)), min(len(mine), r.randint(1, 2))))
        for index, (token, resource, granted, event) in enumerate(mine):
            if person["left"]:
                revoked = None if index in keeps else c.after(person["left"], 0.5, 72)
            else:
                revoked = c.after(granted, 24 * 20, 24 * 250) if c.chance("grant_revoked") else None
            if revoked:
                c.emit(revoked, "security", "security.accessgrant.recorded",
                       {"grant_id": token, "resource": resource, "granted_on": granted.strftime("%Y-%m-%d"),
                        "revoked_on": revoked.strftime("%Y-%m-%d")}, "sec-revoke", event)  # fmt: skip

    # Software delivery: engineers write and review changes; changes ship once per environment
    group_of = {service: group for group, names in SERVICE_GROUPS.items() for service in names}
    services = [service for names in SERVICE_GROUPS.values() for service in names]
    services = services[: c.count("services")]
    r.shuffle(services)
    service_draw = c.ranked(services, "service")
    engineers = by_department["engineering"][:]
    r.shuffle(engineers)
    author_draw = c.ranked(engineers, "author")
    r.shuffle(engineers)
    reviewer_draw = c.ranked(engineers, "reviewer")
    merged: dict[str, list[tuple[datetime, int, str]]] = {service: [] for service in services}
    opened_changes: dict[str, list[tuple[datetime, int]]] = {service: [] for service in services}
    modules = ["api", "models", "jobs", "config", "handlers", "client", "schema"]
    for _ in range(c.count("changes")):
        service = service_draw.one()
        repo, opened = f"acme/{service}", c.working_moment()
        by_bot = c.chance("change_by_bot")
        author = r.choice(["dependabot[bot]", "renovate[bot]"]) if by_bot else None
        if not by_bot:
            person = author_draw.one()
            if not at_work(person, opened):
                continue
            author = person["handle"]
        number = c.new_change(repo, opened)
        opened_changes[service].append((opened, number))
        if by_bot:
            library = r.choice(LIBRARIES)
            old = f"{r.randint(1, 4)}.{r.randint(0, 20)}.{r.randint(0, 9)}"
            title = f"Bump {library} from {old} to {r.randint(5, 6)}.{r.randint(0, 20)}.0"
            body = f"Bumps {library}. Release notes and changelog are in the upstream repository."
            files, work = ["requirements.txt", "uv.lock"], []
        else:
            pool = CHANGE_TITLES[group_of[service]] if r.random() < 0.6 else CHANGE_TITLES["any"]
            title, body = r.choice(pool), r.choice(CHANGE_BODIES)
            touched = {
                f"src/{service}/{r.choice(modules)}{r.choice(['', '_v2', '_util'])}.py"
                for _ in range(min(15, 1 + int(r.expovariate(0.4))))
            }
            if r.random() < 0.7:
                touched.add(f"tests/test_{service}.py")
            files = sorted(touched)
            work = [
                {"tracker": "jira", "external_key": c.new("ENG", opened)}
                for _ in range(r.choice([0, 1, 1, 1, 1, 2, 3]))
            ]
        sha = uuid.uuid5(NAMESPACE, f"sha-{number}").hex[:12]
        created = c.emit(opened, "pdlc", "pdlc.change.created",
                         {"repo": repo, "number": number, "title": title, "body": body or None, "head_sha": sha,
                          "files": files, "work_items": work or None, "author": author}, "eng-chg")  # fmt: skip
        last = created
        unreviewed = "change_without_review_bot" if by_bot else "change_without_review_human"
        if not c.chance(unreviewed):
            verdicts = ["changes_requested", "approved"] if c.chance("change_reviewed_twice") else ["approved"]
            for verdict in verdicts:
                reviewer = reviewer_draw.one()
                while reviewer["handle"] == author:
                    reviewer = reviewer_draw.one()
                moment = c.after(last["occurred_at"], 0.5, 60)
                last = c.emit(moment, "pdlc", "pdlc.change.reviewed",
                              {"repo": repo, "number": number, "review_id": c.new("RV", moment), "verdict": verdict,
                               "reviewer": reviewer["handle"]}, "eng-rev", last)  # fmt: skip
        if c.chance("change_abandoned"):
            c.emit(c.after(last["occurred_at"], 24, 24 * 40), "pdlc", "pdlc.change.abandoned",
                   {"repo": repo, "number": number, "title": title}, "eng-drop", last)  # fmt: skip
            continue
        merge = c.emit(c.after(last["occurred_at"], 0.3, 40), "pdlc", "pdlc.change.merged",
                       {"repo": repo, "number": number, "title": title, "body": body or None, "files": files,
                        "merge_sha": sha}, "eng-merge", last)  # fmt: skip
        merged[service].append((merge["occurred_at"], number, title))
    for service in services:
        merged[service].sort()
        opened_changes[service].sort()
    merge_times = {service: [entry[0] for entry in merged[service]] for service in services}

    planned: dict[tuple[str, str], list[datetime]] = {}
    for _ in range(c.count("deployments")):
        environment = "staging" if c.chance("deployment_to_staging") else "prod"
        moment = c.working_moment(earliest_day=2)
        planned.setdefault((service_draw.one(), environment), []).append(moment)
    prod_deployments: dict[str, list[tuple[datetime, str]]] = {service: [] for service in services}
    for (service, environment), moments in sorted(planned.items()):
        shipped_up_to = 0
        for started in sorted(moments):
            ready = bisect.bisect_left(merge_times[service], started)
            shipping = merged[service][shipped_up_to : min(ready, shipped_up_to + 60)]
            if not shipping:
                continue
            shipped_up_to += len(shipping)
            build_id = c.new("BLD", started)
            fields = {"service": service, "environment": environment, "artifact_id": build_id,
                      "repo": f"acme/{service}", "change_numbers": [entry[1] for entry in shipping]}  # fmt: skip
            event = c.emit(started, "pdlc", "pdlc.service.deployed", fields, "eng-dep")
            if environment == "prod":
                prod_deployments[service].append((event["occurred_at"], build_id))
                if c.chance("deployment_rolled_back"):
                    c.emit(c.after(started, 0.2, 8, people=False), "pdlc", "pdlc.service.rolledback",
                           fields, "eng-back", event)  # fmt: skip

    releases: dict[str, list[tuple[datetime, str]]] = {service: [] for service in services}
    included_up_to = {service: 0 for service in services}
    release_plan = sorted(
        (c.working_moment(earliest_day=20), service_draw.one()) for _ in range(c.count("releases"))
    )
    for published, service in release_plan:
        ready = bisect.bisect_left(merge_times[service], published)
        included = merged[service][included_up_to[service] : ready][-200:]
        if not included:
            continue
        included_up_to[service] = ready
        version = f"{2 + len(releases[service]) // 10}.{len(releases[service]) % 10}.0"
        entries = [
            {"pr_number": number, "section": "Fixes" if title.startswith(("Fix", "Prevent")) else "Features"}
            for _moment, number, title in included
        ]
        c.emit(published, "pdlc", "pdlc.release.published",
               {"repo": f"acme/{service}", "version": version, "has_breaking": r.random() < 0.1,
                "entries": entries}, "eng-rel")  # fmt: skip
        releases[service].append((published, version))

    # Incidents happen at any hour; some are traced to the latest deployment
    incident_service_draw = c.ranked(services, "incident_service")
    incidents: list[dict] = []
    loudness = {"SEV1": 40, "SEV2": 10, "SEV3": 2, "SEV4": 1}
    for _ in range(c.count("incidents")):
        service = incident_service_draw.one()
        title, voices = r.choice(SYMPTOMS[group_of[service]])
        opened = c.any_moment(earliest_day=5)
        key = c.new("INC", opened)
        fields = {"scope": "prod", "incident_key": key, "service": service}
        recent = [
            entry
            for entry in prod_deployments[service]
            if timedelta(0) < opened - entry[0] < timedelta(hours=72)
        ]
        suspect = max(recent) if recent and c.chance("incident_blamed_on_recent_deployment") else None
        severity = r.choices(["SEV1", "SEV2", "SEV3", "SEV4"], [4, 18, 48, 30])[0]
        start = c.emit(opened, "incops", "incops.incident.opened",
                       {**fields, "severity": severity, "title": f"{service}: {title}",
                        "region": r.choice(["us-east", "us-east", "eu-west", "ap-south"]),
                        "summary": f"Alerting shows {title} on {service}."}, "inc-open")  # fmt: skip
        if suspect:
            c.emit(c.after(start["occurred_at"], 0.2, 20, people=False), "incops",
                   "incops.associated_deployment.recorded",
                   {"incident_scope": "prod", "incident_key": key, "environment": "prod", "artifact_id": suspect[1],
                    "started_at": suspect[0].strftime("%Y-%m-%dT%H:%M:%SZ")}, "inc-dep", start)  # fmt: skip
        last = start
        notes = r.sample(UPDATES, r.randint(1, 4))
        for sequence, note in enumerate(notes, start=1):
            status = "mitigating" if sequence == len(notes) else "investigating"
            last = c.emit(c.after(last["occurred_at"], 0.1, 4, people=False), "incops", "incops.incident.updated",
                          {**fields, "status": status, "message": note, "update_seq": sequence}, "inc-upd", last)  # fmt: skip
        if not c.chance("incident_unresolved"):
            other_causes = [cause for cause in ROOT_CAUSES if cause != "a bad deploy"]
            cause = "a bad deploy" if suspect and r.random() < 0.8 else r.choice(other_causes)
            c.emit(c.after(last["occurred_at"], 0.3, 30, people=False), "incops", "incops.incident.resolved",
                   {**fields, "resolution_summary": r.choice(ROOT_CAUSES[cause]), "confirmed_root_cause": cause},
                   "inc-res", last)  # fmt: skip
        incidents.append({"key": key, "opened": start["occurred_at"], "voices": voices,
                          "noise": loudness[severity] * r.random()})  # fmt: skip
    incident_draw = c.ranked(sorted(incidents, key=lambda i: -i["noise"]), "incident_tickets")

    # Customers: accounts, support tickets, deals and commitments
    accounts: list[str] = []
    account_stems = stems[::-1]
    for index in range(c.count("accounts")):
        if index and r.random() < 0.10:
            name = f"{r.choice(accounts).split()[0]} {r.choice(INDUSTRIES)}"
        elif r.random() < 0.02:
            name = r.choice(suppliers)["name"]  # also one of our suppliers
        else:
            name = f"{account_stems[index % len(account_stems)]} {r.choice(INDUSTRIES)}"
        accounts.append(name)
    accounts = list(dict.fromkeys(accounts))
    r.shuffle(accounts)
    account_draw = c.ranked(accounts, "account")

    def written_account(account: str) -> str:
        return respelled(r, account) if c.chance("account_spelled_differently") else account

    incident_times = sorted((incident["opened"], incident["key"]) for incident in incidents)
    for _ in range(c.count("tickets")):
        account = account_draw.one()
        incident = incident_draw.one() if incidents and c.chance("ticket_escalated") else None
        if incident:
            opened = c.after(incident["opened"], 0.1, 36, people=False)
            text = r.choice(incident["voices"])
        else:
            opened, text = c.working_moment(), r.choice(EVERYDAY_TICKETS)
            if c.chance("ticket_mentions_incident_only_in_text"):
                earlier = bisect.bisect_left(incident_times, (opened, ""))
                if earlier:
                    text += f", support thinks it is the same as {incident_times[earlier - 1][1]}"
        ticket = c.new("SUP", opened)
        fields = {"ticket_id": ticket, "account": written_account(account), "opened_on": opened.strftime("%Y-%m-%d"),
                  "summary": r.choice(TICKET_OPENERS).format(account=account, text=text)}  # fmt: skip
        raised = c.emit(opened, "support", "support.supportticket.recorded", fields, "sup-tkt")
        last = raised
        if incident:
            last = c.emit(c.after(raised["occurred_at"], 0.1, 10), "support", "support.escalated_to.recorded",
                          {"ticket_id": ticket, "incident_scope": "prod", "incident_key": incident["key"]},
                          "sup-esc", raised)  # fmt: skip
        if c.chance("ticket_closed"):
            closed = c.after(last["occurred_at"], 1, 24 * 12)
            c.emit(closed, "support", "support.supportticket.recorded",
                   {**fields, "closed_on": closed.strftime("%Y-%m-%d")}, "sup-close", raised)  # fmt: skip

    deal_account_draw = c.ranked(accounts, "deal_account")
    deals_per_account: dict[str, int] = {}
    won: list[tuple[datetime, str]] = []
    for _ in range(c.count("deals")):
        account = deal_account_draw.one()
        if deals_per_account.get(account, 0) >= 8:
            continue
        deals_per_account[account] = deals_per_account.get(account, 0) + 1
        scope, opened = r.choice(["na", "na", "emea", "apac"]), c.working_moment()
        deal, value = c.new("DEAL", opened), int(round(amount(r, 60000), -3)) or 5000
        promise = r.choice(PROMISES)
        created = c.emit(opened, "sales", "sales.deal.created",
                         {"scope": scope, "deal_key": deal, "account": written_account(account), "region": scope,
                          "stage": "qualified", "summary": f"{account} wants {promise}.", "amount_usd": value},
                         "sal-deal")  # fmt: skip
        if not c.chance("deal_closed"):
            continue
        outcome = "won" if c.chance("deal_won_when_closed") else "lost"
        final_value = int(value * r.uniform(0.7, 1.05)) if outcome == "won" else value
        closed = c.emit(c.after(opened, 24 * 14, 24 * 150), "sales", "sales.deal.closed",
                        {"scope": scope, "deal_key": deal, "account": account, "outcome": outcome,
                         "closing_note": r.choice(CLOSING_NOTES[outcome]), "final_amount_usd": final_value},
                        "sal-close", created)  # fmt: skip
        if outcome != "won":
            continue
        won.append((closed["occurred_at"], account))
        if c.chance("won_deal_with_handoff"):
            service, handed = service_draw.one(), c.after(closed["occurred_at"], 2, 24 * 10)
            open_before = bisect.bisect_left(opened_changes[service], (handed, 0))
            if open_before:
                change = opened_changes[service][max(0, open_before - r.randint(1, 15))][1]
                c.emit(handed, "sales", "generic.handoff.logged",
                       {"scope": scope, "handoff_key": c.new("HND", handed), "deal_key": deal, "deal_scope": scope,
                        "repo": f"acme/{service}", "number": change,
                        "summary": f"{account} was promised {promise}; engineering change is in progress."},
                       "sal-hand", closed)  # fmt: skip
    for _ in range(c.count("commitments")):
        if not won:
            break
        closed_at, account = r.choice(won)
        signed = c.after(closed_at, 1, 24 * 20)
        commitment = c.new("COM", signed)
        promised = c.emit(signed, "sales", "sales.salescommitment.recorded",
                          {"commitment_id": commitment, "account": account, "promise": r.choice(PROMISES),
                           "signed_on": c.dated(signed)}, "sal-com")  # fmt: skip
        service = service_draw.one()
        later = [entry for entry in releases[service] if entry[0] > signed + timedelta(days=14)]
        if later and c.chance("commitment_fulfilled"):
            c.emit(c.after(later[0][0], 1, 72), "sales", "sales.fulfilled_by_release.recorded",
                   {"commitment_id": commitment, "repo": f"acme/{service}", "version": later[0][1]},
                   "sal-ful", promised)  # fmt: skip
    return c.finished()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scale", type=float, default=1.0)
    parser.add_argument("--dataset", default="company")
    args = parser.parse_args()
    events = build(args.scale)
    output = ROOT / args.dataset / "inputs" / "events.jsonl"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("".join(json.dumps(event, ensure_ascii=False) + "\n" for event in events))
    print(json.dumps({"scale": args.scale, "events": len(events),
                      "sessions": len({event["session_id"] for event in events}),
                      "first": events[0]["occurred_at"], "last": events[-1]["occurred_at"],
                      "with_cause": sum("parent_event_id" in event for event in events)}))  # fmt: skip


if __name__ == "__main__":
    main()
