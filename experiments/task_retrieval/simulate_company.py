"""Simulate a company's working days as agent traces, with a language model in control.

The model decides what happens and how it is said; this script only keeps the books.

- A larger model designs the company: the cast (who works here, how they write) and the
  matters that run through it, each a chain of steps across people, days and departments.
  Each day it also plans the ordinary work that belongs to no matter, including help
  that needs no company system at all.
- Each session is a person talking to their work assistant, played by a small model. One call writes the
  person's message; another plays the assistant, which calls business tools. The script
  runs each tool call against a ledger and returns the result, so identifiers are real
  and later sessions see what earlier ones did. A failed or mistaken call stays in the trace.
- The output is free-form trace events in the shape Engram ingests (user message, tool
  call, tool result, assistant message, notification), with no ontology label on any event.
- The ledger is the record of what was actually done, with the trace event that did it.
  It is the ground truth for scoring; the person running the experiment reads only counts.

Nothing here is reproducible from a seed alone: the model's answers differ between runs.
The saved events and ledger are the dataset. Needs ``OPENAI_API_KEY``.

Run: ``python experiments/task_retrieval/simulate_company.py --days 60 --staff 150 --matters 380 --background-per-day 50``
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import random
import re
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
    "people operations": (3, "add joiners and record leavers and status changes"),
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
        # A supplier or customer is accepted under any of the ways its name is commonly written
        self.suppliers = {alias.lower(): s["name"] for s in world["pilot_suppliers"] for alias in [s["name"], *s.get("also_written_as", [])]}
        self.accounts = {alias.lower(): a["name"] for a in world["pilot_accounts"] for alias in [a["name"], *a.get("also_written_as", [])]}

    CATALOGUE = {
        "lookup.get": "(record_id) one record with its fields and links",
        "lookup.search": "(text, kind=null, limit=8) records whose fields share words with the text, best match first; kind narrows it and may be left out; kinds: PurchaseOrder, Approval, VendorInvoice, AccessGrant, Change, Review, Deployment, Release, Incident, SupportTicket, Deal, Handoff, SalesCommitment, Employee",
        "lookup.recent": "(kind, limit=8) the most recently touched records of a kind",
        "lookup.directory": "(list, text) names in a reference list containing the text; list is one of suppliers, accounts, staff, services",
        "erp.create_purchase_order": "(supplier, description, amount, currency)",
        "erp.approve_purchase_order": "(po_id) approve as the person in this session",
        "ap.record_invoice": "(supplier, supplier_invoice_number, amount, currency, po_id=null, lines=null) record a supplier invoice; po_id links it to a purchase order; lines is what was billed",
        "ap.settle_invoice": "(invoice_id)",
        "hr.record_joiner": "(name, title, department, location, starts_on) add a new member of staff",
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
        incoming = [f"{link['type']} from {other['id']}" for other in self.ledger.records.values() for link in other["links"] if link["to"] == record["id"]]
        return {"id": record["id"], "kind": record["kind"], **record["fields"], "links": [f"{link['type']} {link['to']}" for link in record["links"]] + incoming}

    def lookup_search(self, text="", kind=None, limit=8, **_):
        words = {word for word in re.findall(r"[a-z0-9]+", str(text).lower()) if len(word) > 2}
        scored = []
        for position, record in enumerate(self.ledger.records.values()):
            if kind and record["kind"] != kind:
                continue
            content = (record["id"] + " " + json.dumps(record["fields"], default=str)).lower()
            hits = sum(word in content for word in words) + (100 if record["id"].lower() in str(text).lower() else 0)
            if not words or hits * 2 >= len(words):
                scored.append((hits, position, record))
        best = [record for _hits, _position, record in sorted(scored, key=lambda item: (-item[0], -item[1]))[: int(limit)]]
        return [{"id": r["id"], "kind": r["kind"], **{k: str(v)[:80] for k, v in list(r["fields"].items())[:6]}} for r in best] or "no matches"

    def lookup_recent(self, kind, limit=8, **_):
        return self.lookup_search("", kind, limit)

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
        if not person.get("manager"):
            raise ToolError("only a manager can approve a purchase order")
        if order["fields"].get("status") == "approved":
            raise ToolError(f"{order['id']} is already approved")
        approval = self.ledger.issue("Approval")
        self.ledger.put("Approval", approval, {"approval_id": approval, "po_id": order["id"], "approved_on": moment[:10], "employee_id": person["id"]}, evidence, moment)
        self.ledger.link(approval, "APPROVED_BY", person["id"], evidence, moment)
        self.ledger.put("PurchaseOrder", order["id"], {"status": "approved"}, evidence, moment)
        return f"recorded {approval}: {order['id']} approved by {person['id']}"

    def ap_record_invoice(self, supplier, supplier_invoice_number, amount, currency="USD", po_id=None, lines=None, *, person, evidence, moment):
        if po_id:
            self.ledger.need(po_id, "PurchaseOrder")
        for other in self.ledger.records.values():
            if other["kind"] == "VendorInvoice" and other["fields"].get("supplier") == self._supplier(supplier) and str(other["fields"].get("supplier_invoice_number")) == str(supplier_invoice_number):
                raise ToolError(f"duplicate: {supplier} invoice {supplier_invoice_number} is already recorded as {other['id']}")
        invoice = self.ledger.issue("VendorInvoice")
        self.ledger.put("VendorInvoice", invoice, {"invoice_id": invoice, "supplier": self._supplier(supplier), "supplier_invoice_number": str(supplier_invoice_number), "lines": lines, "amount_decimal": str(amount),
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
    def hr_record_joiner(self, name, title, department, location=None, starts_on=None, *, person, evidence, moment):
        if any(str(name).lower() == other["name"].lower() for other in self.staff.values()):
            raise ToolError(f"{name} is already in the staff directory")
        employee_id = f"EMP-{1001 + len(self.staff)}"
        self.staff[employee_id] = {"id": employee_id, "name": str(name), "title": str(title), "department": str(department), "services": []}
        self.ledger.put("Employee", employee_id, {"employee_id": employee_id, "name": name, "title": title, "department": department, "location": location,
                                                  "employment_status": "active", "effective_on": starts_on or moment[:10]}, evidence, moment)  # fmt: skip
        return f"added {employee_id}: {name}"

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
        if not changes:  # as a delivery pipeline does: ship whatever is merged and not yet in this environment
            shipped = {link["to"] for r in self.ledger.records.values() if r["kind"] == "Deployment" and r["fields"].get("environment") == environment for link in r["links"]}
            changes = [r for r in self.ledger.records.values() if r["kind"] == "Change" and r["fields"]["repo"] == f"acme/{service}" and r["fields"]["state"] == "merged" and r["id"] not in shipped]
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
        unmerged = [c["id"] for c in changes if c["fields"]["state"] != "merged"]
        if unmerged:
            raise ToolError(f"not merged: {', '.join(unmerged)}")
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
        self.by_model: dict[str, dict] = {}

    async def ask(self, instructions: str, message: str, effort: str = "none", limit: int = 3000, model: str | None = None) -> dict:
        name = model or MODEL["model"]
        body = MODEL | {"model": name, "instructions": instructions, "input": message, "reasoning": {"effort": effort}, "max_output_tokens": limit}
        async with self.gate:
            for attempt in range(6):
                started = time.monotonic()
                try:
                    response = await self.client.post(ENDPOINT, json=body)
                    if response.status_code in (429, 500, 502, 503, 504):
                        raise RuntimeError(f"HTTP {response.status_code}")
                    response.raise_for_status()
                    result = response.json()
                    if not str(result.get("model", "")).startswith(name) or result.get("status") != "completed":
                        raise RuntimeError(f"status {result.get('status')} {result.get('incomplete_details')} model {result.get('model')}")
                    text = "".join(part.get("text", "") for item in result["output"] if item.get("type") == "message" for part in item.get("content", []))
                    answer = json.loads(text)
                    self.usage["calls"] += 1
                    used = self.by_model.setdefault(name, {"calls": 0, "input_tokens": 0, "output_tokens": 0})
                    used["calls"] += 1
                    used["input_tokens"] += result.get("usage", {}).get("input_tokens", 0)
                    used["output_tokens"] += result.get("usage", {}).get("output_tokens", 0)
                    self.usage["seconds"] += time.monotonic() - started
                    self.usage["input_tokens"] += result.get("usage", {}).get("input_tokens", 0)
                    self.usage["output_tokens"] += result.get("usage", {}).get("output_tokens", 0)
                    return answer
                except Exception as error:  # noqa: BLE001 - retried, then counted
                    self.last_error = f"{type(error).__name__}: {str(error)[:300]}"
                    await asyncio.sleep(4 * (attempt + 1))
            self.usage["failed"] += 1
            print(f"model call failed: {getattr(self, 'last_error', '')}", file=sys.stderr, flush=True)
            return {}


THEMES = {  # kind of matter -> (share of all matters, what the chain of work looks like)
    "buying and paying": (0.16, "a purchase order is raised, approved by a manager who is not the requester, the supplier's invoice arrives and is recorded against it, and it is settled; include disputes over amounts, invoices that arrive with no purchase order, part deliveries billed separately, repeat orders with the same supplier, and an order that is never approved"),
    "joiners, leavers and access": (0.10, "people operations adds a joiner, or records someone going on leave, giving notice or leaving; IT and security grant the access that person needs or revoke what they hold; include access left in place after someone left and noticed later"),
    "access reviews": (0.08, "IT and security review who holds access to a system: they look up grants, revoke stale ones, grant replacements, and answer an auditor's or manager's questions about who had access when; mostly dull and routine"),
    "building and shipping software": (0.18, "an engineer opens a code change, a different engineer reviews it (sometimes asking for changes first), it is merged, site reliability deploys it to staging and then prod, and a release is published; include abandoned changes, small dependency bumps and a deployment that is rolled back"),
    "minor incidents and alerts": (0.08, "a SEV3 or SEV4 incident or a noisy alert on one service: opened, a couple of updates, resolved within hours with a mundane cause (a full disk, an expired certificate, a slow query, a flaky job), usually with no customer impact and often with no deployment involved"),
    "outages": (0.05, "a deployment goes to prod, a SEV1 or SEV2 incident is opened on that or a dependent service (often outside office hours), updates are posted as the investigation moves, the incident is linked to the deployment, the deployment is rolled back or a fix is shipped, and the incident is resolved with a root cause"),
    "customer problems": (0.15, "support logs a customer's ticket; most are how-to questions, billing queries or misconfigurations closed with an explanation; some are reported by several customers and escalated to an incident, engineering ships a fix, and support closes the tickets"),
    "selling": (0.12, "a seller creates a deal, sometimes records a promise made to the customer in the contract, hands the deal to engineering by pointing it at the code change that delivers it, the change ships in a release, the promise is marked fulfilled and the deal is closed won; include renewals, deals lost and promises that are late"),
    "matters that cross the whole company": (0.08, "one thread that passes through four or more departments, for example a supplier outage that causes an incident, customer tickets and a disputed invoice; an audit that asks who approved what and who had access; a leaver who owned open deals, open changes and access"),
}
MATTERS_PER_CALL = 5


def staff_lines(cast: list[dict]) -> str:
    return "\n".join(f"{p['id']} {p['name']}, {p['title']}, {p['department']}" + (", manager" if p.get("manager") else "") + (f", owns {', '.join(p['services'])}" if p.get("services") else "") + f", {p.get('location', '')}" for p in cast)


async def invent_cast(model: Model, planner: str, services: dict, head_count: int) -> list[dict]:
    """One department at a time, each told the names already taken, so no two people share a name."""
    cast: list[dict] = []
    basis = sum(count for count, _does in DEPARTMENTS.values())
    for name, (count, does) in DEPARTMENTS.items():
        wanted = max(2, round(count * head_count / basis))
        taken = ", ".join(person["name"] for person in cast) or "none yet"
        owns = f" Give each person one to three of these services to own, so that every service has an owner: {', '.join(services)}." if name in ("engineering", "site reliability") else ""
        answer = await model.ask(
            COMPANY,
            f"Invent {wanted} people who work in {name} at Acme. They use an AI work assistant to {does}.{owns}\n"
            f"Names already taken by other staff: {taken}.\n"
            "Requirements:\n"
            "- No given name and no family name may repeat, within this list or against the names already taken. Names reflect a company with offices in several countries.\n"
            "- Each person has a home city; a department sits mostly in one or two time zones, and the company as a whole spans at least four.\n"
            f"- About one person in six is a manager who approves things (at least one in this department).\n"
            "- People differ in seniority, workload and what they care about.\n"
            "- Above all they differ in how they type to an assistant. Real staff: some write three words with no capitals, some paste fragments, some write long careful paragraphs, some use internal shorthand and abbreviations, some make typos, some are not native English speakers and it shows in specific ways, some are curt, some ramble. Most are brief. Do not make everyone articulate, and do not give anyone a catchphrase.\n"
            'Return JSON: {"people": [{"name": str, "title": str, "manager": bool, "location": city, "utc_offset_hours": number, "workload": "light"|"normal"|"heavy", '
            '"services": [str], "cares_about": str, "typing_style": two sentences describing exactly how this person writes, '
            '"example_messages": [three messages they might type, of clearly different lengths and with no phrase in common]}]}',
            effort="low",
            limit=60000,
            model=planner,
        )
        seen = {person["name"].lower() for person in cast}
        for person in answer.get("people", []):
            if person.get("name") and person["name"].lower() not in seen:
                seen.add(person["name"].lower())
                cast.append({**person, "department": name})
        print(json.dumps({"department": name, "people_so_far": len(cast)}), flush=True)
    for index, person in enumerate(cast):
        person["id"] = f"EMP-{1001 + index}"
        person["services"] = [service for service in person.get("services") or [] if service in services]
        person["example_message"] = " | ".join(str(message) for message in person.get("example_messages") or [])
    return cast


async def invent_cases(model: Model, planner: str, world: dict, cast: list[dict], days: int, total: int) -> list[dict]:
    source = random.Random(1770)
    by_department: dict[str, list[dict]] = {}
    for person in cast:
        by_department.setdefault(person["department"], []).append(person)

    async def batch(name: str, shape: str, first_day: int, last_day: int) -> list[dict]:
        # Each call sees part of the company, so matters spread over people, customers and suppliers,
        # and the parts overlap, so the same names recur across matters as they do in a real company
        people = [person for group in by_department.values() for person in source.sample(group, min(len(group), 10 if len(group) > 20 else 5))]
        for group in by_department.values():
            if not any(person.get("manager") for person in people if person["department"] == group[0]["department"]):
                people += [person for person in group if person.get("manager")][:1]
        services = source.sample(world["pilot_services"], min(8, len(world["pilot_services"])))
        suppliers = source.sample(world["pilot_suppliers"], min(10, len(world["pilot_suppliers"])))
        accounts = source.sample(world["pilot_accounts"], min(14, len(world["pilot_accounts"])))
        answer = await model.ask(
            COMPANY,
            f"Write {MATTERS_PER_CALL} separate matters of the kind '{name}' that occupy Acme staff. The usual shape: {shape}.\n"
            f"The simulation runs for {days} working days; these matters start between day {first_day} and day {last_day}.\n"
            "Each matter is a chain of steps. Each step is one member of staff asking their AI work assistant to do something in the company's systems. "
            "A matter's first step must create its first record, and every later step may rely only on records that earlier steps of the same matter created.\n"
            "The assistant's tools (the only things that can happen):\n"
            + "\n".join(f"- {tool}{description}" for tool, description in Tools.CATALOGUE.items())
            + "\nRules:\n"
            "- Make the matters differ from each other in who is involved, what goes wrong, how many steps they take (from 2 to 14) and how they end. Most are routine and end without drama. Some end badly or are left unfinished.\n"
            "- Use the right person for each step: the right department, a manager for approvals, never the author as reviewer or the requester as approver, engineers on services they own.\n"
            "- A service fault must be on a service that could plausibly cause it.\n"
            "- Take as long as a real company would: reviews wait a day or two, invoices arrive weeks after the order, deals run for weeks, with gaps of several days in which nothing happens. Incidents can start at any hour, including nights; other work happens in the person's local daytime.\n"
            "- 'does' is written from that person's point of view with the real details they have: names, amounts, the invoice number printed on the supplier's invoice, file paths, error text, what the customer said. "
            "It never contains a record number from Acme's systems; the person refers to earlier work the way they would remember it. People call companies and colleagues by short forms.\n"
            "- 'incoming' is the literal text of something that arrived and prompted the step (a supplier's email with its invoice lines, a customer's message, a monitoring alert, a chat message from a colleague), or null. About one step in three has one. Write it as its sender would, messy where they would be.\n"
            f"Use only these names.\nStaff:\n{staff_lines(people)}\nServices: {', '.join(services)}\n"
            f"Suppliers: {', '.join(list_names(suppliers))}\nCustomer accounts: {', '.join(list_names(accounts))}\n"
            'Return JSON: {"matters": [{"title": str, "start_day": integer from ' + f"{first_day} to {last_day}" + ', "steps": [{"day_offset": working days after start_day, never decreasing, '
            '"person": employee id, "start_hour_utc": number from 0 to 24, "does": two to four sentences, "incoming": text or null}]}]}',
            effort="medium",
            limit=60000,
            model=planner,
        )
        return [matter | {"theme": name} for matter in answer.get("matters", []) if isinstance(matter, dict) and matter.get("steps")]

    calls = []
    for name, (share, shape) in THEMES.items():
        count = max(1, round(total * share / MATTERS_PER_CALL))
        for index in range(count):  # spread each kind of matter over the whole period
            first = 1 + index * max(1, days - 2) // count
            calls.append(batch(name, shape, first, min(max(1, days - 1), first + max(2, days // count))))
    groups = await asyncio.gather(*calls)
    known = {person["id"] for person in cast}
    cases = []
    for matter in (matter for group in groups for matter in group):
        steps = [step for step in matter["steps"] if isinstance(step, dict) and step.get("person") in known and step.get("does")]
        if steps:
            cases.append({"id": f"case-{len(cases) + 1:04d}", "title": matter.get("title", ""), "theme": matter["theme"], "start_day": max(1, int(matter.get("start_day") or 1)), "steps": steps, "log": []})
    return cases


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
        "Type in your own style described above; it matters more than being clear or complete. The examples show the style only: never reuse their phrases, openers or sign-offs. Do not tidy it into a neat, well-formed request. "
        "Most of what you type is short, often under fifteen words. The assistant can already see anything that just arrived, so you never retype or summarise it: you point at it ('this', 'the one from Dana', 'see below'). "
        "You leave out what the assistant can look up, and names you shorten the way colleagues do (a first name, an abbreviation, part of a company's name). You add a detail only if the assistant could not know it otherwise. "
        "Use a record number only if it appears in what is on your desk; otherwise describe the thing the way you remember it. You sometimes ask for two things at once, or ask a question instead of an action. "
        + (
            "This time you want help with words or thinking, not the company's systems: paste what you have (the email, the notes, the log lines, the numbers) into your message as you really would."
            if plan.get("kind") == "general"
            else f"In the company's systems the assistant can, for your department, {DEPARTMENTS[person['department']][1]}, and look up any record. "
            "Give the specifics it needs (names, amounts, what happened) the way you would type them."
        )
    )
    assistant = (
        f"{COMPANY}\nYou are the AI work assistant for Acme staff. You are helping {person['name']} ({person['title']}, {person['department']}, {person['id']}). "
        "You act only through the tools below. Never invent a record id: look things up when you are not given an id. If a tool returns an error, deal with it or tell the user. "
        "Do only what was asked. Keep replies short and factual. "
        "When you fill in a record, write it the way a careful clerk fills in a form: a short title in your own words, the facts in plain system language, never the user's sentences copied over. "
        "When the user asks you to create or record something and has given the specifics, do it straight away: the systems hold no quotes, receipts, attachments or test results, so do not go looking for them. "
        "If two or three lookups find nothing, tell the user what you could not find and stop; never mention limits on your tools or how many searches you made. "
        "Some requests need no systems at all (drafting a message, summarising pasted text, explaining something): answer those directly in your message.\nTools:\n"
        + "\n".join(f"- {name}{description}" for name, description in Tools.CATALOGUE.items())
        + '\nReturn JSON: {"tool_calls": [{"tool": name, "args": {argument: value}}], "message": text for the user or null}. '
        "Give tool_calls while you still need results (leave message null); give a message with no tool_calls when you are done with this request."
    )
    written, outcomes = 0, []
    for turn_number in range(1, 3):
        if turn_number == 1:
            ask = f"Today: {moment_text(clock)}.\nWhat is on your desk: {plan.get('situation', '')}\n" + (f"What just arrived:\n{plan['incoming']}\n" if plan.get("incoming") else "") + 'Return JSON: {"message": what you type to the assistant}'
        else:
            ask = f"The conversation so far:\n{transcript([turn for turn in turns if not turn['who'].startswith('TOOL')])}\n\nIf you would now type something more (the next thing you need done, a correction, the details the assistant asked for), write it in a few words. React to what the assistant just said: answer its question, correct one detail, or ask for the next thing. Never restate your first message. Do not ask it to search again for something it could not find: either give the details so it can create the record, or drop it. More often than not you simply get on with your day: then return null.\n" + 'Return JSON: {"message": text or null}'
        said = (await model.ask(persona, ask)).get("message")
        if not said or str(said).strip().lower() in ("null", "none", ""):
            break
        turn_id = f"{session}-t{turn_number}"
        clock += timedelta(seconds=source.randint(20, 240))
        user_event = trace.add(session, clock, "observation.input", {"kind": "user_message", "turn_id": turn_id, "text": str(said)})
        turns.append({"who": person["name"], "text": str(said)})
        replied = False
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
                if tools.ledger.writes > before:
                    outcomes.append(output[:160])
                written += tools.ledger.writes - before
                result_event["payload"]["output"] = output[:1500]
                turns.append({"who": "TOOL CALL", "text": shown})
                turns.append({"who": "TOOL RESULT", "text": output[:1500]})
            if answer.get("message") and not calls:
                clock += timedelta(seconds=source.randint(2, 15))
                trace.add(session, clock, "agent.invoke", {"kind": "assistant_message", "turn_id": turn_id, "text": str(answer["message"])}, user_event)
                turns.append({"who": "ASSISTANT", "text": str(answer["message"])})
                replied = True
                break
            if not calls:
                break
        if not replied:  # the assistant always closes the request, as a real one does
            answer = await model.ask(assistant, f"Now: {moment_text(clock)}.\nConversation and tool results so far:\n{transcript(turns)}\n\nYou have what you need. Reply with the JSON object: a message for the user and no tool_calls.", effort="low")
            if answer.get("message"):
                clock += timedelta(seconds=source.randint(2, 15))
                trace.add(session, clock, "agent.invoke", {"kind": "assistant_message", "turn_id": turn_id, "text": str(answer["message"])}, user_event)
                turns.append({"who": "ASSISTANT", "text": str(answer["message"])})
        clock += timedelta(seconds=source.randint(20, 600))
    return {"session": session, "person": person["id"], "turns": sum(t["who"] == person["name"] for t in turns), "writes": written, "outcomes": outcomes}


async def plan_day(model: Model, planner: str, day: int, date: datetime, cases: list[dict], cast: list[dict], ledger: Ledger, world: dict, wanted: int) -> list[dict]:
    """The day's work that belongs to no ongoing matter: routine jobs, questions, and help with words."""
    answer = await model.ask(
        COMPANY,
        f"It is working day {day}, {date:%A %Y-%m-%d}. Plan {wanted} sessions between staff and their AI work assistant that are the ordinary background of the day. "
        "They are separate from these ongoing matters, which are already planned and must not be touched or repeated:\n"
        + "\n".join(f"- {case['title']}" for case in cases if case["start_day"] <= day <= case["start_day"] + int(case["steps"][-1].get("day_offset") or 0))
        + f"\n\nStaff:\n{staff_lines(cast)}\n\nServices: {', '.join(world['pilot_services'])}\nSuppliers: {', '.join(list_names(world['pilot_suppliers']))}\n"
        f"Customer accounts: {', '.join(list_names(world['pilot_accounts']))}\n\n"
        f"What exists in the company's systems so far (counts and the latest few of each kind):\n{json.dumps(ledger.digest(), ensure_ascii=False)}\n\n"
        "What the assistant can do in the company's systems, by department: "
        + "; ".join(f"{name}: {does}" for name, (_count, does) in DEPARTMENTS.items())
        + ". It can also look up any record.\n\n"
        "Mix, roughly:\n"
        "- 40% kind 'systems': one routine, self-contained piece of work for that person's job, using suppliers, accounts and services that the ongoing matters do not use where possible (a small purchase, a one-off invoice, a dependency bump, a customer's how-to ticket, an access request, a new deal, a status change for someone going on leave). Spread these evenly over all eight departments.\n"
        "- 20% kind 'question': the person wants to know something about what already exists in the systems. Only about things listed above; describe them the way the person remembers them, usually without a record number.\n"
        "- 40% kind 'general': help that needs no company system: drafting a reply or an announcement, summarising a pasted email chain or meeting notes, explaining an error message or a log excerpt, reworking a paragraph, a spreadsheet formula, preparing for a conversation. Put the pasted material in 'incoming'. Many of these touch several departments or none.\n"
        "People work in their own local daytime; give start_hour_utc accordingly. Busy people may have two sessions; many people have none.\n"
        'Return JSON: {"sessions": [{"person": employee id, "kind": "systems"|"question"|"general", "start_hour_utc": number from 0 to 24, '
        '"situation": two to four sentences from that person\'s point of view with the concrete details they have, "incoming": literal text that arrived or that they will paste, or null}]}',
        effort="low",
        limit=40000,
        model=planner,
    )
    known = {person["id"] for person in cast}
    return [plan for plan in answer.get("sessions", []) if isinstance(plan, dict) and plan.get("person") in known]


def due_steps(cases: list[dict], day: int, staff: dict[str, dict], source: random.Random) -> list[dict]:
    """Steps of ongoing matters that fall on this day, each told what happened earlier in its matter."""
    plans = []
    for case in cases:
        for index, step in enumerate(case["steps"]):
            if case["start_day"] + int(step.get("day_offset") or 0) != day:
                continue
            earlier = [entry for entry in case["log"] if entry["index"] < index]
            known_numbers = [outcome for entry in earlier for outcome in entry["outcomes"] if entry["person"] == step["person"] or source.random() < 0.25]
            background = "".join(f"\n- {staff[entry['person']]['name']} ({staff[entry['person']]['department']}): {entry['does']}" for entry in earlier)
            situation = str(step["does"]) + (f"\nWhat has happened so far in this matter:{background}" if background else "") + (
                "\nRecord numbers you happen to have: " + "; ".join(known_numbers) if known_numbers else "")
            plans.append({"person": step["person"], "kind": "systems", "start_hour_utc": step.get("start_hour_utc"), "situation": situation,
                          "incoming": step.get("incoming"), "case": case["id"], "step": index})  # fmt: skip
    return plans


def save_state(path: Path, day: int, day_date: datetime, ledger: Ledger, trace: Trace, cases: list[dict], repos: dict, staff: dict, session_log: list, summaries: list) -> None:
    state = {"day": day, "next_date": day_date.isoformat(), "ledger": {"records": ledger.records, "counters": ledger.counters, "writes": ledger.writes},
             "trace": {"events": trace.events, "count": trace.count}, "cases": cases, "repos": repos, "staff": staff, "session_log": session_log, "summaries": summaries}  # fmt: skip
    partial = path.with_suffix(".partial")
    partial.write_text(json.dumps(state, ensure_ascii=False, default=str))
    partial.replace(path)


async def main_async(args: argparse.Namespace) -> int:
    world = json.loads(WORLD.read_text())
    here = ROOT / args.dataset
    (here / "inputs").mkdir(parents=True, exist_ok=True)
    by_group: dict[str, list[str]] = {}
    for service, profile in world["services"].items():
        by_group.setdefault(profile["group"], []).append(service)
    picker = random.Random(177)
    world["pilot_services"] = [service for names in by_group.values() for service in sorted(names)[: args.services_per_group]]
    world["pilot_suppliers"] = picker.sample(world["suppliers"], min(args.suppliers, len(world["suppliers"])))
    world["pilot_accounts"] = picker.sample(world["accounts"], min(args.accounts, len(world["accounts"])))
    async with httpx.AsyncClient(headers={"Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}"}, timeout=900, trust_env=False) as client:
        model = Model(client, args.concurrency)
        setup = here / "inputs" / "setup.json"
        if setup.exists():
            saved = json.loads(setup.read_text())
            cast, cases = saved["cast"], saved["cases"]
        else:
            cast = await invent_cast(model, args.planner, {s: world["services"][s] for s in world["pilot_services"]}, args.staff)
            if not cast:
                raise SystemExit("the cast could not be invented")
            cases = await invent_cases(model, args.planner, world, cast, args.days, args.matters)
            setup.write_text(json.dumps({"planner": args.planner, "cast": cast, "cases": cases, "services": world["pilot_services"],
                                         "suppliers": list_names(world["pilot_suppliers"]), "accounts": list_names(world["pilot_accounts"])},
                                        ensure_ascii=False, indent=1) + "\n")  # fmt: skip
        print(json.dumps({"cast": len(cast), "matters": len(cases), "steps": sum(len(case["steps"]) for case in cases), "setup_models": model.by_model}), flush=True)
        ledger, trace = Ledger(), Trace()
        staff = {person["id"]: person for person in cast}
        repos = {service: 100 + int(uuid.uuid5(NAMESPACE, service).int % 4000) for service in world["pilot_services"]}
        day_date, summaries, session_log, first = datetime.fromisoformat(args.first_day).replace(tzinfo=UTC), [], [], 1
        state_path = here / "state.json"
        if state_path.exists():  # carry on after the last finished day
            state = json.loads(state_path.read_text())
            ledger.records, ledger.counters, ledger.writes = state["ledger"]["records"], state["ledger"]["counters"], state["ledger"]["writes"]
            trace.events, trace.count = state["trace"]["events"], state["trace"]["count"]
            cases, repos, staff, session_log, summaries = state["cases"], state["repos"], state["staff"], state["session_log"], state["summaries"]
            day_date, first = datetime.fromisoformat(state["next_date"]), state["day"] + 1
            print(json.dumps({"resuming_at_day": first, "events": len(trace.events)}), flush=True)
        else:
            for person in cast:
                ledger.records[person["id"]] = {"kind": "Employee", "id": person["id"], "links": [], "history": [{"event": None, "at": "", "set": []}],
                                                "fields": {"employee_id": person["id"], "name": person["name"], "title": person["title"], "department": person["department"],
                                                           "location": person.get("location"), "employment_status": "active"}}  # fmt: skip
        tools = Tools(ledger, world, staff, repos)
        started = time.monotonic()
        for day in range(first, args.days + 1):
            source = random.Random(177_000 + day)
            while day_date.weekday() >= 5:
                day_date += timedelta(days=1)
            failed_before, calls_before = model.usage["failed"], model.usage["calls"]
            steps = due_steps(cases, day, staff, source)
            other = await plan_day(model, args.planner, day, day_date, cases, cast, ledger, world, args.background_per_day)
            if not other:
                raise SystemExit(f"day {day} could not be planned; rerun the same command to carry on from day {day}")
            latest: dict[str, float] = {}
            for plan in steps:  # within a matter, a later step never starts before an earlier one
                hour = max(float(plan.get("start_hour_utc") or 9), latest.get(plan["case"], 0.0))
                plan["start_hour_utc"], latest[plan["case"]] = hour, hour + 0.4
            plans = sorted(steps + other, key=lambda plan: (float(plan.get("start_hour_utc") or 9), plan.get("step", 0)))
            # Sessions run a few at a time in order of their start; two steps of one matter never run together,
            # and a later step never runs before an earlier one of the same matter
            ordered_plans, waiting = [], list(plans)
            while waiting:
                batch, held = [], []
                for plan in waiting:
                    blocked = plan.get("case") and any(other_plan.get("case") == plan["case"] for other_plan in batch + held)
                    (held if blocked or len(batch) >= args.together else batch).append(plan)
                ordered_plans.append(batch)
                waiting = held
            results, number, by_case = [], 0, {case["id"]: case for case in cases}
            for batch in ordered_plans:
                starts = []
                for plan in batch:
                    number += 1
                    hour = min(23.9, max(0.0, float(plan.get("start_hour_utc") or 9)))
                    starts.append((plan, day_date + timedelta(hours=hour, seconds=source.randint(0, 1500)), f"sim-d{day:02d}-s{number:03d}"))
                done = await asyncio.gather(*(run_session(model, tools, trace, staff[plan["person"]], plan, start, name, source) for plan, start, name in starts))
                for (plan, _start, name), result in zip(starts, done, strict=True):
                    if plan.get("case"):
                        case = by_case[plan["case"]]
                        case["log"].append({"index": plan["step"], "person": plan["person"], "does": case["steps"][plan["step"]]["does"], "outcomes": result["outcomes"]})
                    session_log.append({"session": name, "person": plan["person"], "kind": plan.get("kind", "systems"), "case": plan.get("case"), "step": plan.get("step"), "writes": result["writes"]})
                results += done
            failed = model.usage["failed"] - failed_before
            if failed > max(3, 0.03 * (model.usage["calls"] - calls_before)):
                raise SystemExit(f"day {day}: {failed} model calls failed, so the day is not kept; rerun the same command to carry on from day {day}")
            summaries.append({"day": day, "date": f"{day_date:%Y-%m-%d}", "sessions": len(results), "matter_steps": len(steps), "events": len(trace.events), "ledger_writes": ledger.writes,
                              "failed_calls": failed})  # fmt: skip
            print(json.dumps(summaries[-1] | {"model_calls": model.usage["calls"], "elapsed_s": round(time.monotonic() - started)}), flush=True)
            day_date += timedelta(days=1)
            save_state(state_path, day, day_date, ledger, trace, cases, repos, staff, session_log, summaries)
        ordered = sorted(trace.events, key=lambda event: (event["occurred_at"], event["payload"]["source_event_id"]))
        (here / "inputs" / "events.jsonl").write_text("".join(json.dumps(event, ensure_ascii=False) + "\n" for event in ordered))
        (here / "inputs" / "ledger.json").write_text(json.dumps({"records": ledger.records}, ensure_ascii=False, indent=0, default=str) + "\n")
        (here / "inputs" / "sessions.json").write_text(json.dumps(session_log, ensure_ascii=False, indent=0) + "\n")
        report = {"days": summaries, "events": len(trace.events), "sessions": sum(day["sessions"] for day in summaries),
                  "ledger_records": len(ledger.records), "ledger_writes": ledger.writes, "models_this_run": model.by_model,
                  "model_this_run": {**model.usage, "seconds": round(model.usage["seconds"])}, "wall_seconds_this_run": round(time.monotonic() - started)}  # fmt: skip
        (here / "out").mkdir(exist_ok=True)
        (here / "out" / "simulation-report.json").write_text(json.dumps(report, indent=1) + "\n")
        print(json.dumps({k: v for k, v in report.items() if k != "days"}))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", default="simulation")
    parser.add_argument("--days", type=int, default=10)
    parser.add_argument("--first-day", default="2026-11-02")
    parser.add_argument("--services-per-group", type=int, default=3)
    parser.add_argument("--suppliers", type=int, default=60)
    parser.add_argument("--accounts", type=int, default=120)
    parser.add_argument("--planner", default="gpt-6.3-astra", help="the larger model that designs the cast, the matters and each day's other work")
    parser.add_argument("--staff", type=int, default=56)
    parser.add_argument("--matters", type=int, default=40, help="matters planned over the whole period")
    parser.add_argument("--background-per-day", type=int, default=12)
    parser.add_argument("--concurrency", type=int, default=12)
    parser.add_argument("--together", type=int, default=6, help="sessions that run at the same time")
    args = parser.parse_args()
    if "OPENAI_API_KEY" not in os.environ:
        print("OPENAI_API_KEY is not set", file=sys.stderr)
        return 1
    return asyncio.run(main_async(args))


if __name__ == "__main__":
    raise SystemExit(main())
