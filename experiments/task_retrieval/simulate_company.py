"""Simulate a company's working days as agent traces, with a language model in control.

The model decides what happens and how it is said; this script only keeps the books.

- A model invents the cast (who works here, how they write) and the storylines.
- For each working day a model, shown the state of the company, decides who works on
  what: things that arrive from outside (a supplier's invoice, a customer's complaint,
  an alert) and things people set out to do.
- Each session is a person talking to their work assistant. One model call writes the
  person's message; another plays the assistant, which calls business tools. The script
  runs each tool call against a ledger and returns the result, so identifiers are real
  and later sessions see what earlier ones did. A failed or mistaken call stays in the trace.
- The output is free-form trace events in the shape Engram ingests (user message, tool
  call, tool result, assistant message, notification), with no ontology label on any event.
- The ledger is the record of what was actually done, with the trace event that did it.
  It is the ground truth for scoring; the person running the experiment reads only counts.

Nothing here is reproducible from a seed alone: the model's answers differ between runs.
The saved events and ledger are the dataset. Needs ``OPENAI_API_KEY``.

Run: ``python experiments/task_retrieval/simulate_company.py --days 10 --sessions-per-day 30``
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import random
import sys
import time
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parent
WORLD = ROOT / "company" / "inputs" / "world.json"
NAMESPACE = uuid.UUID("6f1f6b0e-0177-4c6e-9a55-5ce0a2d051a1")
ENDPOINT = "https://api.openai.com/v1/responses"
MODEL = {"model": "gpt-6-luna", "store": False, "text": {"format": {"type": "json_object"}}, "max_output_tokens": 3000}
DEPARTMENTS = {  # department -> (people in the pilot cast, what they use the assistant for)
    "engineering": (20, "write, review, merge and ship code changes for their services"),
    "site reliability": (4, "deploy services, run incidents, link incidents to deployments, publish releases"),
    "accounts payable": (5, "record supplier invoices, match them to purchase orders, settle them"),
    "procurement": (3, "raise purchase orders with suppliers"),
    "people operations": (3, "record joiners, leavers and status changes"),
    "IT and security": (4, "grant and revoke access to systems"),
    "customer support": (9, "log customer tickets, escalate them to incidents, close them"),
    "sales": (8, "create and close deals, hand won deals to engineering, record commitments made to customers"),
}
COMPANY = (
    "Acme is a fictional 600-person software company that sells an online commerce platform to other "
    "businesses. This is a simulation for a synthetic test dataset; everything is invented."
)
PREFIX = {"PurchaseOrder": ("PO-", 50000), "Approval": ("APR-", 70000), "VendorInvoice": ("INV-", 80000),
          "AccessGrant": ("GRT-", 30000), "Incident": ("INC-", 9000), "SupportTicket": ("SUP-", 600000),
          "Deal": ("DEAL-", 4000), "SalesCommitment": ("COM-", 2000), "Handoff": ("HND-", 5000),
          "Deployment": ("build-", 40000), "Review": ("RV-", 90000)}  # fmt: skip


class ToolError(Exception):
    """A tool call the business system refuses; the refusal is returned to the assistant."""


class Ledger:
    """What has actually been done: records, their links, and the trace event behind each write."""

    def __init__(self) -> None:
        self.records: dict[str, dict] = {}
        self.counters: dict[str, int] = {}
        self.writes = 0

    def issue(self, kind: str) -> str:
        prefix, base = PREFIX[kind]
        self.counters[kind] = self.counters.get(kind, 0) + 1
        return f"{prefix}{base + self.counters[kind]}"

    def put(self, kind: str, record_id: str, fields: dict, evidence: str, moment: str) -> dict:
        record = self.records.setdefault(record_id, {"kind": kind, "id": record_id, "fields": {}, "links": [], "history": []})
        record["fields"].update({k: v for k, v in fields.items() if v is not None})
        record["history"].append({"event": evidence, "at": moment, "set": sorted(k for k, v in fields.items() if v is not None)})
        self.writes += 1
        return record

    def link(self, source: str, link_type: str, target: str, evidence: str, moment: str) -> None:
        self.records[source]["links"].append({"type": link_type, "to": target, "event": evidence, "at": moment})
        self.writes += 1

    def need(self, record_id, kind: str) -> dict:
        record = self.records.get(str(record_id).strip())
        if record is None or record["kind"] != kind:
            raise ToolError(f"no {kind} with id {record_id!r}")
        return record

    def digest(self, per_kind: int = 6) -> dict:
        """A short view of the company's state for the model that plans the day."""
        by_kind: dict[str, list[dict]] = {}
        for record in self.records.values():
            by_kind.setdefault(record["kind"], []).append(record)
        view = {}
        for kind, found in sorted(by_kind.items()):
            if kind == "Employee":
                continue
            recent = sorted(found, key=lambda r: r["history"][-1]["at"])[-per_kind:]
            view[kind] = {"count": len(found), "latest": [{"id": r["id"], **{k: str(v)[:70] for k, v in list(r["fields"].items())[:5]}} for r in recent]}
        return view


def text_of(value) -> str:
    return json.dumps(value, ensure_ascii=False, default=str) if not isinstance(value, str) else value


class Tools:
    """The company's business systems. Each write lands in the ledger with its evidence."""

    def __init__(self, ledger: Ledger, world: dict, staff: dict[str, dict], repos: dict[str, int]) -> None:
        self.ledger, self.world, self.staff, self.repos = ledger, world, staff, repos
        self.suppliers = {s["name"].lower(): s["name"] for s in world["pilot_suppliers"]}
        self.accounts = {a["name"].lower(): a["name"] for a in world["pilot_accounts"]}

    CATALOGUE = {
        "lookup.get": "(record_id) one record with its fields and links",
        "lookup.search": "(kind, text, limit=8) records of a kind whose fields contain the text; kinds: PurchaseOrder, Approval, VendorInvoice, AccessGrant, Change, Review, Deployment, Release, Incident, SupportTicket, Deal, Handoff, SalesCommitment, Employee",
        "lookup.recent": "(kind, limit=8) the most recently touched records of a kind",
        "lookup.directory": "(list, text) names in a reference list containing the text; list is one of suppliers, accounts, staff, services",
        "erp.create_purchase_order": "(supplier, description, amount, currency)",
        "erp.approve_purchase_order": "(po_id) approve as the person in this session",
        "ap.record_invoice": "(supplier, amount, currency, po_id=null) record a supplier invoice; po_id links it to a purchase order",
        "ap.settle_invoice": "(invoice_id)",
        "hr.set_employment_status": "(employee_id, status) status: active, on_leave, notice_period, terminated",
        "iam.grant_access": "(employee_id, resource)",
        "iam.revoke_access": "(grant_id)",
        "scm.open_change": "(repo, title, body, files) open a code change (pull request); repo like acme/checkout",
        "scm.review_change": "(repo, number, verdict, comment) verdict: approved or changes_requested",
        "scm.merge_change": "(repo, number)",
        "scm.abandon_change": "(repo, number)",
        "cd.deploy": "(service, environment, change_numbers) environment: staging or prod; ships merged changes",
        "cd.rollback": "(build_id)",
        "cd.publish_release": "(repo, version, change_numbers, breaking=false)",
        "oncall.open_incident": "(service, severity, title, summary) severity: SEV1 to SEV4",
        "oncall.post_update": "(incident_key, status, message) status: investigating, identified, mitigating, monitoring",
        "oncall.link_deployment": "(incident_key, build_id) record that a deployment is associated with the incident",
        "oncall.resolve_incident": "(incident_key, root_cause, resolution)",
        "desk.log_ticket": "(account, summary)",
        "desk.escalate_ticket": "(ticket_id, incident_key)",
        "desk.close_ticket": "(ticket_id, note)",
        "crm.create_deal": "(account, summary, amount_usd)",
        "crm.close_deal": "(deal_key, outcome, note) outcome: won or lost",
        "crm.handoff_to_engineering": "(deal_key, repo, number, note) point a deal at the code change that delivers it",
        "crm.record_commitment": "(account, promise) a promise made to a customer in a contract",
        "crm.mark_commitment_fulfilled": "(commitment_id, repo, version) the release that delivered the promise",
    }

    def run(self, name: str, args: dict, person: dict, evidence: str, moment: str) -> str:
        handler = getattr(self, name.replace(".", "_"), None)
        if name not in self.CATALOGUE or handler is None:
            return f"error: unknown tool {name}"
        try:
            return text_of(handler(person=person, evidence=evidence, moment=moment, **(args or {})))
        except ToolError as error:
            return f"error: {error}"
        except TypeError as error:
            return f"error: bad arguments for {name}: {str(error).split(') ', 1)[-1]}"

    # Reading
    def lookup_get(self, record_id, **_):
        record = self.ledger.records.get(str(record_id).strip())
        if record is None:
            raise ToolError(f"nothing with id {record_id!r}")
        return {"id": record["id"], "kind": record["kind"], **record["fields"], "links": [f"{link['type']} {link['to']}" for link in record["links"]]}

    def lookup_search(self, kind, text="", limit=8, **_):
        needle = str(text).lower()
        found = [r for r in self.ledger.records.values() if r["kind"] == kind and needle in json.dumps(r["fields"], default=str).lower()]
        return [{"id": r["id"], **{k: str(v)[:80] for k, v in list(r["fields"].items())[:6]}} for r in found[-int(limit):]] or "no matches"

    def lookup_recent(self, kind, limit=8, **_):
        return self.lookup_search(kind, "", limit)

    def lookup_directory(self, list, text="", **_):  # noqa: A002 - the tool's own argument name
        needle = str(text).lower()
        source = {"suppliers": list_names(self.world["pilot_suppliers"]), "accounts": list_names(self.world["pilot_accounts"]),
                  "staff": [f"{p['id']} {p['name']} ({p['title']}, {p['department']})" for p in self.staff.values()],
                  "services": sorted(self.repos)}.get(list)  # fmt: skip
        if source is None:
            raise ToolError("list must be suppliers, accounts, staff or services")
        return [name for name in source if needle in name.lower()][:15] or "no matches"

    def _supplier(self, name) -> str:
        if str(name).lower() not in self.suppliers:
            raise ToolError(f"supplier {name!r} is not in the supplier master; use lookup.directory")
        return self.suppliers[str(name).lower()]

    def _account(self, name) -> str:
        if str(name).lower() not in self.accounts:
            raise ToolError(f"account {name!r} is not in the CRM; use lookup.directory")
        return self.accounts[str(name).lower()]

    def _employee(self, employee_id) -> dict:
        if str(employee_id) not in self.staff:
            raise ToolError(f"no employee {employee_id!r}; use lookup.directory")
        return self.staff[str(employee_id)]

    def _repo(self, repo) -> str:
        service = str(repo).removeprefix("acme/")
        if service not in self.repos:
            raise ToolError(f"no repository {repo!r}; use lookup.directory")
        return service

    # Buying and paying
    def erp_create_purchase_order(self, supplier, description, amount, currency="USD", *, person, evidence, moment):
        order = self.ledger.issue("PurchaseOrder")
        self.ledger.put("PurchaseOrder", order, {"po_id": order, "supplier": self._supplier(supplier), "description": description,
                                                 "amount_decimal": str(amount), "currency": currency, "issued_on": moment[:10],
                                                 "requester": person["id"], "status": "pending_approval"}, evidence, moment)  # fmt: skip
        return f"created {order} status=pending_approval"

    def erp_approve_purchase_order(self, po_id, *, person, evidence, moment):
        order = self.ledger.need(po_id, "PurchaseOrder")
        if order["fields"].get("requester") == person["id"]:
            raise ToolError("the requester cannot approve their own purchase order")
        approval = self.ledger.issue("Approval")
        self.ledger.put("Approval", approval, {"approval_id": approval, "po_id": order["id"], "approved_on": moment[:10], "employee_id": person["id"]}, evidence, moment)
        self.ledger.link(approval, "APPROVED_BY", person["id"], evidence, moment)
        self.ledger.put("PurchaseOrder", order["id"], {"status": "approved"}, evidence, moment)
        return f"recorded {approval}: {order['id']} approved by {person['id']}"

    def ap_record_invoice(self, supplier, amount, currency="USD", po_id=None, *, person, evidence, moment):
        if po_id:
            self.ledger.need(po_id, "PurchaseOrder")
        invoice = self.ledger.issue("VendorInvoice")
        self.ledger.put("VendorInvoice", invoice, {"invoice_id": invoice, "supplier": self._supplier(supplier), "amount_decimal": str(amount),
                                                   "currency": currency, "received_on": moment[:10]}, evidence, moment)  # fmt: skip
        if po_id:
            self.ledger.link(invoice, "BILLED_AGAINST", str(po_id).strip(), evidence, moment)
        return f"recorded {invoice}" + (f" billed against {po_id}" if po_id else " with no purchase order")

    def ap_settle_invoice(self, invoice_id, *, person, evidence, moment):
        invoice = self.ledger.need(invoice_id, "VendorInvoice")
        if invoice["fields"].get("settled_on"):
            raise ToolError(f"{invoice['id']} was already settled on {invoice['fields']['settled_on']}")
        self.ledger.put("VendorInvoice", invoice["id"], {"settled_on": moment[:10]}, evidence, moment)
        return f"{invoice['id']} settled {moment[:10]}"

    # People and access
    def hr_set_employment_status(self, employee_id, status, *, person, evidence, moment):
        if status not in ("active", "on_leave", "notice_period", "terminated"):
            raise ToolError("status must be active, on_leave, notice_period or terminated")
        employee = self._employee(employee_id)
        self.ledger.put("Employee", employee["id"], {"employee_id": employee["id"], "employment_status": status, "effective_on": moment[:10]}, evidence, moment)
        return f"{employee['id']} employment_status={status} effective {moment[:10]}"

    def iam_grant_access(self, employee_id, resource, *, person, evidence, moment):
        employee = self._employee(employee_id)
        grant = self.ledger.issue("AccessGrant")
        self.ledger.put("AccessGrant", grant, {"grant_id": grant, "resource": resource, "granted_on": moment[:10]}, evidence, moment)
        self.ledger.link(grant, "GRANTED_TO", employee["id"], evidence, moment)
        return f"granted {grant}: {resource} to {employee['id']}"

    def iam_revoke_access(self, grant_id, *, person, evidence, moment):
        grant = self.ledger.need(grant_id, "AccessGrant")
        self.ledger.put("AccessGrant", grant["id"], {"revoked_on": moment[:10]}, evidence, moment)
        return f"revoked {grant['id']}"

    # Code and delivery
    def _change(self, repo, number) -> dict:
        return self.ledger.need(f"acme/{self._repo(repo)}#{number}", "Change")

    def scm_open_change(self, repo, title, body="", files=None, *, person, evidence, moment):
        service = self._repo(repo)
        self.repos[service] += 1
        change = f"acme/{service}#{self.repos[service]}"
        self.ledger.put("Change", change, {"repo": f"acme/{service}", "number": self.repos[service], "title": title, "body": body,
                                           "files": list(files or []), "author": person["id"], "state": "open"}, evidence, moment)  # fmt: skip
        return f"opened {change}"

    def scm_review_change(self, repo, number, verdict, comment="", *, person, evidence, moment):
        change = self._change(repo, number)
        if change["fields"].get("author") == person["id"]:
            raise ToolError("authors cannot review their own change")
        if verdict not in ("approved", "changes_requested"):
            raise ToolError("verdict must be approved or changes_requested")
        review = self.ledger.issue("Review")
        self.ledger.put("Review", review, {"review_id": review, "repo": change["fields"]["repo"], "number": change["fields"]["number"],
                                           "verdict": verdict, "reviewer": person["id"], "comment": comment}, evidence, moment)  # fmt: skip
        self.ledger.link(review, "REVIEWS", change["id"], evidence, moment)
        return f"recorded {review}: {verdict} on {change['id']}"

    def scm_merge_change(self, repo, number, *, person, evidence, moment):
        change = self._change(repo, number)
        if change["fields"]["state"] != "open":
            raise ToolError(f"{change['id']} is {change['fields']['state']}")
        self.ledger.put("Change", change["id"], {"state": "merged", "merged_on": moment[:10]}, evidence, moment)
        return f"merged {change['id']}"

    def scm_abandon_change(self, repo, number, *, person, evidence, moment):
        change = self._change(repo, number)
        if change["fields"]["state"] != "open":
            raise ToolError(f"{change['id']} is {change['fields']['state']}")
        self.ledger.put("Change", change["id"], {"state": "abandoned"}, evidence, moment)
        return f"abandoned {change['id']}"

    def cd_deploy(self, service, environment, change_numbers, *, person, evidence, moment):
        service = self._repo(service)
        if environment not in ("staging", "prod"):
            raise ToolError("environment must be staging or prod")
        changes = [self._change(service, number) for number in change_numbers or []]
        unmerged = [c["id"] for c in changes if c["fields"]["state"] != "merged"]
        if unmerged:
            raise ToolError(f"not merged: {', '.join(unmerged)}")
        build = self.ledger.issue("Deployment")
        self.ledger.put("Deployment", build, {"artifact_id": build, "service": service, "environment": environment, "started_at": moment,
                                              "repo": f"acme/{service}", "deployed_by": person["id"]}, evidence, moment)  # fmt: skip
        for change in changes:
            self.ledger.link(build, "DEPLOYS", change["id"], evidence, moment)
        return f"deployed {build} to {environment}: {service} with {len(changes)} change(s)"

    def cd_rollback(self, build_id, *, person, evidence, moment):
        build = self.ledger.need(build_id, "Deployment")
        self.ledger.put("Deployment", build["id"], {"rolled_back_at": moment}, evidence, moment)
        return f"rolled back {build['id']}"

    def cd_publish_release(self, repo, version, change_numbers, breaking=False, *, person, evidence, moment):
        service = self._repo(repo)
        changes = [self._change(service, number) for number in change_numbers or []]
        release = f"acme/{service}@{version}"
        if release in self.ledger.records:
            raise ToolError(f"{release} already exists")
        self.ledger.put("Release", release, {"repo": f"acme/{service}", "version": str(version), "released_at": moment, "breaking": bool(breaking)}, evidence, moment)
        for change in changes:
            self.ledger.link(release, "INCLUDES", change["id"], evidence, moment)
        return f"published {release} with {len(changes)} change(s)"

    # Incidents
    def oncall_open_incident(self, service, severity, title, summary="", *, person, evidence, moment):
        service = self._repo(service)
        incident = self.ledger.issue("Incident")
        self.ledger.put("Incident", incident, {"incident_key": incident, "scope": "prod", "service": service, "severity": severity, "title": title,
                                               "summary": summary, "status": "open", "commander": person["id"]}, evidence, moment)  # fmt: skip
        return f"opened {incident}"

    def oncall_post_update(self, incident_key, status, message, *, person, evidence, moment):
        incident = self.ledger.need(incident_key, "Incident")
        sequence = int(incident["fields"].get("update_seq", 0)) + 1
        self.ledger.put("Incident", incident["id"], {"status": status, "message": message, "update_seq": sequence}, evidence, moment)
        return f"update {sequence} posted on {incident['id']}"

    def oncall_link_deployment(self, incident_key, build_id, *, person, evidence, moment):
        incident, build = self.ledger.need(incident_key, "Incident"), self.ledger.need(build_id, "Deployment")
        self.ledger.link(incident["id"], "ASSOCIATED_DEPLOYMENT", build["id"], evidence, moment)
        return f"{incident['id']} associated with {build['id']}"

    def oncall_resolve_incident(self, incident_key, root_cause, resolution, *, person, evidence, moment):
        incident = self.ledger.need(incident_key, "Incident")
        self.ledger.put("Incident", incident["id"], {"status": "resolved", "confirmed_root_cause": root_cause, "resolution_summary": resolution}, evidence, moment)
        return f"resolved {incident['id']}"

    # Customers
    def desk_log_ticket(self, account, summary, *, person, evidence, moment):
        ticket = self.ledger.issue("SupportTicket")
        self.ledger.put("SupportTicket", ticket, {"ticket_id": ticket, "account": self._account(account), "summary": summary,
                                                  "opened_on": moment[:10], "assignee": person["id"]}, evidence, moment)  # fmt: skip
        return f"logged {ticket}"

    def desk_escalate_ticket(self, ticket_id, incident_key, *, person, evidence, moment):
        ticket, incident = self.ledger.need(ticket_id, "SupportTicket"), self.ledger.need(incident_key, "Incident")
        self.ledger.link(ticket["id"], "ESCALATED_TO", incident["id"], evidence, moment)
        return f"{ticket['id']} escalated to {incident['id']}"

    def desk_close_ticket(self, ticket_id, note="", *, person, evidence, moment):
        ticket = self.ledger.need(ticket_id, "SupportTicket")
        self.ledger.put("SupportTicket", ticket["id"], {"closed_on": moment[:10], "closing_note": note}, evidence, moment)
        return f"closed {ticket['id']}"

    def crm_create_deal(self, account, summary, amount_usd=None, *, person, evidence, moment):
        deal = self.ledger.issue("Deal")
        self.ledger.put("Deal", deal, {"deal_key": deal, "scope": "global", "account": self._account(account), "summary": summary,
                                       "amount_usd": amount_usd, "stage": "qualified", "owner": person["id"]}, evidence, moment)  # fmt: skip
        return f"created {deal}"

    def crm_close_deal(self, deal_key, outcome, note="", *, person, evidence, moment):
        deal = self.ledger.need(deal_key, "Deal")
        if outcome not in ("won", "lost"):
            raise ToolError("outcome must be won or lost")
        self.ledger.put("Deal", deal["id"], {"outcome": outcome, "closing_note": note, "stage": "closed"}, evidence, moment)
        return f"{deal['id']} closed {outcome}"

    def crm_handoff_to_engineering(self, deal_key, repo, number, note="", *, person, evidence, moment):
        deal, change = self.ledger.need(deal_key, "Deal"), self._change(repo, number)
        handoff = self.ledger.issue("Handoff")
        self.ledger.put("Handoff", handoff, {"handoff_key": handoff, "deal_key": deal["id"], "repo": change["fields"]["repo"],
                                             "number": change["fields"]["number"], "summary": note}, evidence, moment)  # fmt: skip
        self.ledger.link(deal["id"], "LINKED_CHANGE", change["id"], evidence, moment)
        return f"recorded {handoff}: {deal['id']} -> {change['id']}"

    def crm_record_commitment(self, account, promise, *, person, evidence, moment):
        commitment = self.ledger.issue("SalesCommitment")
        self.ledger.put("SalesCommitment", commitment, {"commitment_id": commitment, "account": self._account(account), "promise": promise,
                                                        "signed_on": moment[:10]}, evidence, moment)  # fmt: skip
        return f"recorded {commitment}"

    def crm_mark_commitment_fulfilled(self, commitment_id, repo, version, *, person, evidence, moment):
        commitment = self.ledger.need(commitment_id, "SalesCommitment")
        release = self.ledger.need(f"acme/{self._repo(repo)}@{version}", "Release")
        self.ledger.link(commitment["id"], "FULFILLED_BY_RELEASE", release["id"], evidence, moment)
        return f"{commitment['id']} fulfilled by {release['id']}"


def list_names(entries: list[dict]) -> list[str]:
    return [entry["name"] for entry in entries]


class Model:
    def __init__(self, client: httpx.AsyncClient, concurrency: int) -> None:
        self.client, self.gate = client, asyncio.Semaphore(concurrency)
        self.usage = {"calls": 0, "failed": 0, "input_tokens": 0, "output_tokens": 0, "seconds": 0.0}

    async def ask(self, instructions: str, message: str, effort: str = "none") -> dict:
        body = MODEL | {"instructions": instructions, "input": message, "reasoning": {"effort": effort}}
        async with self.gate:
            for attempt in range(4):
                started = time.monotonic()
                try:
                    response = await self.client.post(ENDPOINT, json=body)
                    if response.status_code in (429, 500, 502, 503, 504):
                        raise RuntimeError(f"HTTP {response.status_code}")
                    response.raise_for_status()
                    result = response.json()
                    if result.get("model") != MODEL["model"] or result.get("status") != "completed":
                        raise RuntimeError("incomplete answer or another model")
                    text = "".join(part.get("text", "") for item in result["output"] if item.get("type") == "message" for part in item.get("content", []))
                    answer = json.loads(text)
                    self.usage["calls"] += 1
                    self.usage["seconds"] += time.monotonic() - started
                    self.usage["input_tokens"] += result.get("usage", {}).get("input_tokens", 0)
                    self.usage["output_tokens"] += result.get("usage", {}).get("output_tokens", 0)
                    return answer
                except Exception as error:  # noqa: BLE001 - retried, then counted
                    self.last_error = f"{type(error).__name__}: {str(error)[:300]}"
                    await asyncio.sleep(2 * (attempt + 1))
            self.usage["failed"] += 1
            return {}


async def invent_cast(model: Model, services: dict) -> list[dict]:
    async def department(name: str, count: int, does: str) -> list[dict]:
        extra = f" Give each engineer one or two of these services to own: {', '.join(services)}." if name in ("engineering", "site reliability") else ""
        answer = await model.ask(
            COMPANY,
            f"Invent {count} people who work in {name} at Acme. They use an AI work assistant to {does}.{extra}\n"
            "Make them different from each other: seniority, how busy they are, what they care about, and above all how they type. "
            "Real staff write tersely, skip greetings, use shorthand, make typos, paste fragments, or write long careful messages; some are not native English speakers. "
            "One or two per department are managers who approve things.\n"
            'Return JSON: {"people": [{"name": str, "title": str, "manager": bool, "workload": "light"|"normal"|"heavy", '
            '"services": [str], "cares_about": str, "typing_style": one sentence describing exactly how this person writes, "example_message": one message they might send their assistant}]}',
            effort="low",
        )
        return [{**person, "department": name} for person in answer.get("people", [])]

    groups = await asyncio.gather(*(department(name, count, does) for name, (count, does) in DEPARTMENTS.items()))
    cast = [person for group in groups for person in group if person.get("name")]
    for index, person in enumerate(cast):
        person["id"] = f"EMP-{1001 + index}"
        person["services"] = [s for s in person.get("services") or [] if s in services]
    return cast


async def invent_storylines(model: Model, world: dict, cast: list[dict], days: int) -> list[dict]:
    answer = await model.ask(
        COMPANY,
        f"Plan {max(8, days + 4)} storylines that run through the next {days} working days at Acme, the kind of things that really occupy a company: "
        "a supplier dispute over invoices, a string of incidents after a risky deployment, a large customer deal that needs an engineering change and a contractual promise, "
        "a leaver whose access must be removed, a quarter-end rush, an audit request, a customer escalation, a migration project. "
        "Most storylines must cross departments. Every beat must be something done in the company's systems, which can only: "
        + "; ".join(does for _count, does in DEPARTMENTS.values())
        + ". No meetings, documents, trackers or emails. Use only these names.\n"
        f"Services: {', '.join(world['pilot_services'])}\nSuppliers: {', '.join(list_names(world['pilot_suppliers']))}\n"
        f"Customer accounts: {', '.join(list_names(world['pilot_accounts']))}\n"
        f"Staff: {'; '.join(f'{p['name']} ({p['title']}, {p['department']})' for p in cast)}\n"
        "The company's systems are empty when day 1 starts, so every storyline must begin by someone creating the first record in it (raising the purchase order, opening the change, logging the ticket) before anything can be disputed, escalated or followed up.\n"
        'Return JSON: {"storylines": [{"title": str, "summary": str, "beats": [{"day": integer from 1 to '
        f"{days}"
        ', "what_happens": one or two sentences naming who does what}]}]}',
        effort="low",
    )
    return answer.get("storylines", [])


def moment_text(moment: datetime) -> str:
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


class Trace:
    """Trace events in the shape Engram ingests; no event carries an ontology label."""

    def __init__(self) -> None:
        self.events: list[dict] = []
        self.count = 0

    def add(self, session: str, moment: datetime, event_type: str, payload: dict, parent: dict | None = None, tool_name: str | None = None) -> dict:
        self.count += 1
        source_id = f"sim-e{self.count:06d}"
        event = {
            "event_id": str(uuid.uuid5(NAMESPACE, source_id)),
            "event_type": event_type,
            "occurred_at": moment_text(moment),
            "session_id": session,
            "agent_id": "work-assistant",
            "trace_id": str(uuid.uuid5(NAMESPACE, session)),
            "payload_ref": f"simulated:{source_id}",
            "payload": {**payload, "source_event_id": source_id},
        }
        if parent is not None:
            event["parent_event_id"] = parent["event_id"]
        if tool_name:
            event["tool_name"] = tool_name
        self.events.append(event)
        return event


def transcript(turns: list[dict]) -> str:
    return "\n".join(f"{turn['who']}: {turn['text']}" for turn in turns)


async def run_session(model: Model, tools: Tools, trace: Trace, person: dict, plan: dict, start: datetime, session: str, source: random.Random) -> dict:
    clock = start
    turns: list[dict] = []
    if plan.get("incoming"):
        trace.add(session, clock, "application.notification", {"kind": "notification", "text": str(plan["incoming"])})
        turns.append({"who": "INCOMING", "text": str(plan["incoming"])})
        clock += timedelta(seconds=source.randint(30, 900))
    persona = (
        f"{COMPANY}\nYou are {person['name']}, {person['title']} in {person['department']} at Acme (employee id {person['id']}). "
        f"You care about: {person.get('cares_about', '')}. How you type: {person.get('typing_style', '')} "
        f"Example of your messages: {person.get('example_message', '')}\n"
        "You are typing to your AI work assistant, which can look things up and act in the company's systems for you. "
        "Write only what this person would really type right now: no explanation of who you are unless you would, no pleasantries unless that is your style. "
        "You often do not know record numbers and describe things instead. You sometimes ask for two things at once, or ask a question instead of an action. "
        f"The assistant can only work in the company's systems: for your department that means it can {DEPARTMENTS[person['department']][1]}, and look up any record. "
        "It cannot write documents, trackers or emails, so you do not ask for those. Give the specifics it needs (names, amounts, what happened) the way you would type them."
    )
    assistant = (
        f"{COMPANY}\nYou are the AI work assistant for Acme staff. You are helping {person['name']} ({person['title']}, {person['department']}, {person['id']}). "
        "You act only through the tools below. Never invent a record id: look things up when you are not given an id. If a tool returns an error, deal with it or tell the user. "
        "Do only what was asked. Keep replies short and factual. "
        "When the user asks you to create or record something and has given the specifics, do it straight away: the systems hold no quotes, receipts, attachments or test results, so do not go looking for them. "
        "Make at most three lookups for one request; if they find nothing, say so and stop searching.\nTools:\n"
        + "\n".join(f"- {name}{description}" for name, description in Tools.CATALOGUE.items())
        + '\nReturn JSON: {"tool_calls": [{"tool": name, "args": {argument: value}}], "message": text for the user or null}. '
        "Give tool_calls while you still need results (leave message null); give a message with no tool_calls when you are done with this request."
    )
    written = 0
    for turn_number in range(1, 3):
        if turn_number == 1:
            ask = f"Today: {moment_text(clock)}.\nWhat is on your desk: {plan.get('situation', '')}\n" + (f"What just arrived:\n{plan['incoming']}\n" if plan.get("incoming") else "") + 'Return JSON: {"message": what you type to the assistant}'
        else:
            ask = f"The conversation so far:\n{transcript(turns)}\n\nIf you would now type something more (the next thing you need done, a correction, the details the assistant asked for), write it. Do not ask it to search again for something it could not find: either give the details so it can create the record, or drop it. If you would simply get on with your day, return null.\n" + 'Return JSON: {"message": text or null}'
        said = (await model.ask(persona, ask)).get("message")
        if not said:
            break
        turn_id = f"{session}-t{turn_number}"
        clock += timedelta(seconds=source.randint(20, 240))
        user_event = trace.add(session, clock, "observation.input", {"kind": "user_message", "turn_id": turn_id, "text": str(said)})
        turns.append({"who": person["name"], "text": str(said)})
        for _round in range(4):
            answer = await model.ask(assistant, f"Now: {moment_text(clock)}.\nConversation and tool results so far:\n{transcript(turns)}\n\nReply with the JSON object.", effort="low")
            calls = [call for call in answer.get("tool_calls") or [] if isinstance(call, dict) and call.get("tool")][:5]
            for call in calls:
                clock += timedelta(seconds=source.randint(1, 8))
                arguments = call.get("args") if isinstance(call.get("args"), dict) else {}
                shown = f"{call['tool']}({', '.join(f'{key}={json.dumps(value, ensure_ascii=False)}' for key, value in arguments.items())})"
                call_id = f"{turn_id}-c{trace.count}"
                call_event = trace.add(session, clock, "observation.input", {"kind": "tool_call", "turn_id": turn_id, "tool_call_id": call_id, "text": shown}, user_event)
                clock += timedelta(seconds=source.randint(1, 6))
                result_event = trace.add(session, clock, "tool.execute", {"kind": "tool_result", "turn_id": turn_id, "tool_call_id": call_id, "output": ""}, call_event, str(call["tool"]))
                before = tools.ledger.writes
                output = tools.run(str(call["tool"]), arguments, person, result_event["payload"]["source_event_id"], moment_text(clock))
                written += tools.ledger.writes - before
                result_event["payload"]["output"] = output[:1500]
                turns.append({"who": "TOOL CALL", "text": shown})
                turns.append({"who": "TOOL RESULT", "text": output[:1500]})
            if answer.get("message") and not calls:
                clock += timedelta(seconds=source.randint(2, 15))
                trace.add(session, clock, "agent.invoke", {"kind": "assistant_message", "turn_id": turn_id, "text": str(answer["message"])}, user_event)
                turns.append({"who": "ASSISTANT", "text": str(answer["message"])})
                break
            if not calls:
                break
        clock += timedelta(seconds=source.randint(20, 600))
    return {"session": session, "person": person["id"], "turns": sum(t["who"] == person["name"] for t in turns), "writes": written}


async def plan_day(model: Model, day: int, date: datetime, storylines: list[dict], cast: list[dict], ledger: Ledger, world: dict, wanted: int) -> list[dict]:
    # Storylines start once there is something in the systems for them to build on
    beats = [f"{line['title']}: {beat['what_happens']}" for line in storylines for beat in line.get("beats", []) if beat.get("day") == day and day > 2]
    existing = sorted(kind for kind, view in ledger.digest().items() if view["count"])
    missing = sorted(set(PREFIX) | {"Change", "Release"} - set(existing) - {"Approval", "Review", "Handoff"})
    answer = await model.ask(
        COMPANY,
        f"It is working day {day}, {date:%A %Y-%m-%d}. Decide what {wanted} work sessions happen today between staff and their AI work assistant.\n"
        f"Storyline beats due today:\n{chr(10).join('- ' + beat for beat in beats) or '- none'}\n\n"
        f"Staff (id, name, title, department, workload, services):\n{chr(10).join(f'{p['id']} {p['name']}, {p['title']}, {p['department']}, {p.get('workload', 'normal')}, {', '.join(p['services'])}' for p in cast)}\n\n"
        f"Services: {', '.join(world['pilot_services'])}\nSuppliers: {', '.join(list_names(world['pilot_suppliers']))}\nCustomer accounts: {', '.join(list_names(world['pilot_accounts']))}\n\n"
        f"What exists in the company's systems so far (counts and the latest few of each kind):\n{json.dumps(ledger.digest(), ensure_ascii=False)}\n\n"
        "What the assistant can do in the company's systems, by department: "
        + "; ".join(f"{name}: {does}" for name, (_count, does) in DEPARTMENTS.items())
        + ". It can also look up any record. It cannot send email or edit documents.\n\n"
        f"Kinds of record that do not exist at all yet: {', '.join(missing) or 'none'}. Nobody can look these up, approve, bill, review, deploy, link or escalate them today unless an earlier session today creates one first.\n\n"
        "Rules for a believable day:\n"
        "- The systems hold only what is listed above. If a kind of record is not listed, none exists yet, so nobody can ask about one or act on one: someone has to create it first. On the first days most sessions create things.\n"
        "- Nine in ten sessions are a concrete piece of system work that the assistant can finish with the actions listed for that person's department: raise this purchase order for this supplier at this amount; record this invoice; open this code change with this title in this repository; review or merge that change; deploy; open an incident on this service; log this customer's ticket; create this deal. State the specifics (supplier or account name, amount, service, what the change does, what the customer said). Do not plan trackers, documents, spreadsheets, meetings, reminders, emails or status reports: those systems do not exist here.\n"
        "- One in ten may be a request the assistant can only partly help with, as happens in real life.\n"
        "- Most sessions are routine work for that person's job. A few follow the storyline beats. Busy people have two or three sessions; some people have none.\n"
        "- About a third start with something arriving from outside: a supplier's emailed invoice, a customer's message, a monitoring alert, a manager's request. Give its literal text in 'incoming', written as its sender would write it.\n"
        "- About a quarter involve records from two departments (an invoice and its purchase order; a ticket and an incident; a deal and a code change; a leaver and their access).\n"
        "- About a fifth are only questions about what already exists, and can only be about things listed above.\n"
        "- Work builds on what exists: approve or bill listed purchase orders, review or merge listed changes, deploy merged changes, escalate tickets to listed incidents. Refer to an existing record only if it is listed above. New things need no id.\n"
        "- Engineers work on their own services, on specific problems, not generic chores.\n"
        'Return JSON: {"sessions": [{"person": employee id, "start_hour": number between 0 and 24 (office hours unless it is an incident), '
        '"situation": two to four sentences from that person\'s point of view: what they need to get done and the concrete details they have in hand, '
        '"incoming": literal text that arrived, or null}]}',
        effort="low",
    )
    known = {person["id"] for person in cast}
    return [plan for plan in answer.get("sessions", []) if isinstance(plan, dict) and plan.get("person") in known]


async def main_async(args: argparse.Namespace) -> int:
    source = random.Random(177)
    world = json.loads(WORLD.read_text())
    here = ROOT / args.dataset
    (here / "inputs").mkdir(parents=True, exist_ok=True)
    by_group: dict[str, list[str]] = {}
    for service, profile in world["services"].items():
        by_group.setdefault(profile["group"], []).append(service)
    world["pilot_services"] = [service for names in by_group.values() for service in sorted(names)[: args.services_per_group]]
    world["pilot_suppliers"] = source.sample(world["suppliers"], args.suppliers)
    world["pilot_accounts"] = source.sample(world["accounts"], args.accounts)
    async with httpx.AsyncClient(headers={"Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}"}, timeout=180, trust_env=False) as client:
        model = Model(client, args.concurrency)
        setup = here / "inputs" / "setup.json"
        if setup.exists():
            saved = json.loads(setup.read_text())
            cast, storylines = saved["cast"], saved["storylines"]
        else:
            cast = await invent_cast(model, {s: world["services"][s] for s in world["pilot_services"]})
            storylines = await invent_storylines(model, world, cast, args.days)
            setup.write_text(json.dumps({"cast": cast, "storylines": storylines, "services": world["pilot_services"],
                                         "suppliers": list_names(world["pilot_suppliers"]), "accounts": list_names(world["pilot_accounts"])},
                                        ensure_ascii=False, indent=1) + "\n")  # fmt: skip
        staff = {person["id"]: person for person in cast}
        ledger, trace = Ledger(), Trace()
        repos = {service: 100 + int(uuid.uuid5(NAMESPACE, service).int % 4000) for service in world["pilot_services"]}
        tools = Tools(ledger, world, staff, repos)
        for person in cast:
            ledger.records[person["id"]] = {"kind": "Employee", "id": person["id"], "links": [], "history": [{"event": None, "at": "", "set": []}],
                                            "fields": {"employee_id": person["id"], "name": person["name"], "title": person["title"], "department": person["department"]}}  # fmt: skip
        day_date, summaries, started = datetime.fromisoformat(args.first_day).replace(tzinfo=UTC), [], time.monotonic()
        for day in range(1, args.days + 1):
            while day_date.weekday() >= 5:
                day_date += timedelta(days=1)
            plans = await plan_day(model, day, day_date, storylines, cast, ledger, world, args.sessions_per_day)
            plans.sort(key=lambda plan: float(plan.get("start_hour") or 9))
            # Sessions run a few at a time in order of their start, so later ones see what earlier ones did
            results = []
            for batch_start in range(0, len(plans), args.together):
                batch = plans[batch_start : batch_start + args.together]
                results += await asyncio.gather(*(
                    run_session(model, tools, trace, staff[plan["person"]], plan,
                                day_date + timedelta(hours=min(23.5, max(0.0, float(plan.get("start_hour") or 9))), seconds=source.randint(0, 900)),
                                f"sim-d{day:02d}-s{batch_start + offset + 1:02d}", source)
                    for offset, plan in enumerate(batch)
                ))  # fmt: skip
            summaries.append({"day": day, "date": f"{day_date:%Y-%m-%d}", "sessions": len(results), "events": len(trace.events), "ledger_writes": ledger.writes})
            print(json.dumps(summaries[-1] | {"model_calls": model.usage["calls"], "elapsed_s": round(time.monotonic() - started)}), flush=True)
            day_date += timedelta(days=1)
            ordered = sorted(trace.events, key=lambda event: (event["occurred_at"], event["payload"]["source_event_id"]))
            (here / "inputs" / "events.jsonl").write_text("".join(json.dumps(event, ensure_ascii=False) + "\n" for event in ordered))
            (here / "inputs" / "ledger.json").write_text(json.dumps({"records": ledger.records}, ensure_ascii=False, indent=0, default=str) + "\n")
        report = {"days": summaries, "events": len(trace.events), "sessions": sum(day["sessions"] for day in summaries),
                  "ledger_records": len(ledger.records), "ledger_writes": ledger.writes,
                  "model": {**model.usage, "seconds": round(model.usage["seconds"])}, "wall_seconds": round(time.monotonic() - started)}  # fmt: skip
        (here / "out").mkdir(exist_ok=True)
        (here / "out" / "simulation-report.json").write_text(json.dumps(report, indent=1) + "\n")
        print(json.dumps({k: v for k, v in report.items() if k != "days"}))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", default="simulation")
    parser.add_argument("--days", type=int, default=10)
    parser.add_argument("--sessions-per-day", type=int, default=30)
    parser.add_argument("--first-day", default="2026-11-02")
    parser.add_argument("--services-per-group", type=int, default=3)
    parser.add_argument("--suppliers", type=int, default=25)
    parser.add_argument("--accounts", type=int, default=40)
    parser.add_argument("--concurrency", type=int, default=12)
    parser.add_argument("--together", type=int, default=6, help="sessions that run at the same time")
    args = parser.parse_args()
    if "OPENAI_API_KEY" not in os.environ:
        print("OPENAI_API_KEY is not set", file=sys.stderr)
        return 1
    return asyncio.run(main_async(args))


if __name__ == "__main__":
    raise SystemExit(main())
