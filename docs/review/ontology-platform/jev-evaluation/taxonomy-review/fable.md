# Task-intent catalogue proposal: `procure`, `finance`, `hr`, `security`

**Status of this document:** everything here is *designed* behaviour read from the four supplied pack schemas. Nothing was run, so nothing is *verified*: not traversal direction, detector matching or Spanner results. The Spanner tests are fixture-and-assertion specs, because the supplied schemas do not show graph or table names; the owner must bind them to the real ones.

## Summary

| Pack | Task ID | Status | Seed → path → endpoint | Decision |
|---|---|---|---|---|
| procure | `approval` | Existing declaration | `Approval` (`APR-…`) –`APPROVED_BY`→ `hr:Employee` | Retain ID unchanged |
| procure | `approval`, seeded from a PO | Needs schema change | `PurchaseOrder` → ? → `Approval` (no edge; `Approval.po_id` is only a property) | Extend the same ID once an edge exists |
| procure | `approvals_by_employee` | Proposed, existing data; needs engine confirmation | `hr:Employee` ←`APPROVED_BY`– `Approval` | New ID |
| finance | `invoice_order` | Existing declaration | `VendorInvoice` (`INV-…`) –`BILLED_AGAINST`→ `procure:PurchaseOrder` | Retain; narrow keywords |
| finance | `order_invoices` | Proposed, existing data; needs engine confirmation | `procure:PurchaseOrder` ←`BILLED_AGAINST`– `VendorInvoice` | New ID |
| hr | none | No `intents` declared | `Employee` (`EMP-…`), no edges | Add none; direct lookup only |
| security | `access_holder` | Existing declaration | `AccessGrant` (`GRT-…`) –`GRANTED_TO`→ `hr:Employee` | Retain; narrow keywords |
| security | `employee_access` | Proposed, existing data; needs engine confirmation | `hr:Employee` ←`GRANTED_TO`– `AccessGrant` | New ID |

Jobs I considered and did not turn into tasks:

- **Settlement status of an invoice:** direct lookup of `VendorInvoice.settled_on` plus generic `when`.
- **Employment status:** direct lookup of `Employee.employment_status` and `effective_on`.
- **Invoice-versus-PO supplier comparison:** `invoice_order` plus generic `what`; the path is the same and only answer composition differs.
- **"Who can access resource X":** needs an engine or data change, because `resource` is a property with no `key_patterns` entry and cannot seed.
- **"Who approved the spend behind INV-n":** cross-domain handoff that breaks at PO → Approval until the procure edge exists.

## Points that apply to every card

- **Inbound traversal is unconfirmed.** The three proposed tasks walk an edge against its declared direction from a seed type owned by another pack. The schemas declare `weights` per edge type but say nothing about direction or foreign seeds. Treat them as needing an engine change until confirmed.
- **Endpoint eligibility.** Three edges end in another pack's type (`hr:Employee`, `procure:PurchaseOrder`). If the tenant lacks a grant for the endpoint pack, the designed outcome should be to answer from the source record only and state that the endpoint is not available. It should never substitute an ID copied from a property.
- **Dangling endpoints.** Edge projections key on the payload `employee_id` or `po_id` without requiring the endpoint node to exist. An edge to a missing `Employee` proves the ID only, not status.
- **Generic intents.** `why` is unsupported in all four packs because no rationale property exists. `who_is` on an employee yields only ID, status and date, because there is no name property.
- **Multiple intents.** The pack task picks the path; generic intents pick which properties to cite. Two pack tasks in one question run as two retrievals, each with its own citations.
- **Regex style.** Key patterns mix `[0-9]+` (procure `Approval`, hr) and `\d+` (procure `PurchaseOrder`, finance, security). Standardise on `[0-9]+`; `\d` can match non-ASCII digits in some engines.

## procure

### `approval` (existing declaration; retain)
- **Purpose:** who approved, and when, for a known approval record. **Excludes:** PO attributes, approval rationale, approvals of anything other than purchases.
- **Paraphrases:** "Who signed off APR-501?" / "When was APR-501 approved and by whom?"
- **Near miss:** "Who approved access grant GRT-3001?" hits the keyword `approved` but should return **unsupported**, because security has no approver data.
- **Source and key:** `Approval.approval_id`, pattern `APR-[0-9]+`.
- **Path:** `Approval` –`APPROVED_BY`→ `hr:Employee`, outbound.
- **Proof:** the edge from `procure.approval.recorded` proves the approver; `Approval.approved_on` proves the date; `Approval.po_id` proves which PO as a property only.
- **Absent or ambiguous:** with no `APPROVED_BY` edge, say "approver not recorded". With no APR key, ask for one.
- **Generic interaction:** `when` cites `approved_on`. `who_is` on the approver hands off to hr direct lookup.
- **Positive test:** record APR-501 (po PO-1002, employee EMP-77) and ask "who approved APR-501?". It must cite APR-501 and the edge to EMP-77.
- **Forbidden-citation test:** also record APR-502 (po PO-1002, employee EMP-78). The answer for APR-501 must not cite APR-502 or EMP-78, since a shared `po_id` is not a path.

### `approval` seeded from a PO (needs schema change)
- **Purpose:** "Who approved PO-1002?" is the most ordinary phrasing of this job, and the declared description ("who approved a purchase") implies it.
- **Gap:** no edge links `Approval` and `PurchaseOrder`.
- **Recommendation:** add an edge `Approval` → `PurchaseOrder`, projected from the existing `po_id` payload field. This needs no new data, only reprojection. Keep the ID `approval`.
- **Until then:** ask for the APR key or return unsupported. "No approval found" must never be reported as "not approved".
- **Paraphrases:** "Who approved PO-1002?" / "Has PO-1002 been signed off, and by whom?"
- **Near miss:** "Who is the supplier on PO-1002?" is a direct lookup.
- **Positive test (after the change):** PO-1002 must cite APR-501, the new edge and EMP-77.
- **Forbidden-citation test (today):** asking about PO-1002 must not cite any `Approval` reached by property match.

### `approvals_by_employee` (proposed, existing data; needs engine confirmation)
- **Purpose:** list approvals recorded for an employee, for audit or separation-of-duties checks. **Excludes:** approval authority or limits, which are not modelled.
- **Paraphrases:** "What has EMP-77 approved?" / "List sign-offs by EMP-77 this quarter."
- **Near miss:** "Is EMP-77 still employed?" is an hr direct lookup.
- **Source and key:** `hr:Employee.employee_id`, pattern `EMP-[0-9]+`.
- **Path:** `hr:Employee` ←`APPROVED_BY`– `Approval`, inbound; endpoint `Approval`.
- **Proof:** each cited `Approval` and its edge. The list is "recorded approvals", not a guarantee of completeness.
- **Absent or ambiguous:** with no edges, say "none recorded". A person's name without an ID needs clarification.
- **Generic interaction:** `when` filters on `approved_on`. It can be paired with `employee_access` as two separate retrievals.
- **Positive test:** EMP-77 must cite APR-501.
- **Forbidden-citation test:** EMP-77 must not cite APR-502, which belongs to EMP-78.

## finance

### `invoice_order` (existing declaration; retain)
- **Purpose:** which PO an invoice bills. **Excludes:** payment status, amounts, approver.
- **Keyword change:** `invoice` will fire on every invoice question, including plain lookups. Drop it and keep `billed`, adding phrases such as "billed against" or "purchase order for".
- **Paraphrases:** "Which PO is INV-9001 billed against?" / "What order does INV-9001 relate to?"
- **Near miss:** "Has INV-9001 been settled?" is a direct lookup of `settled_on`. If the field is absent, say "no settlement recorded", not "unpaid", because the field is optional.
- **Source and key:** `VendorInvoice.invoice_id`, pattern `INV-\d+`.
- **Path:** `VendorInvoice` –`BILLED_AGAINST`→ `procure:PurchaseOrder`, outbound.
- **Proof:** the edge from `finance.billed_against.recorded`. This is a separate event from the invoice, so an invoice can exist with no edge.
- **Absent or ambiguous:** with no edge, say "no PO linkage recorded". With several edges, list them all and do not pick one.
- **Generic interaction:** `what` on a supplier mismatch cites `supplier` on both ends. "Who approved it" is a handoff to procure and is currently blocked at PO → Approval.
- **Positive test:** record INV-9001 with an edge to PO-1002. It must cite both and the edge.
- **Forbidden-citation test:** record INV-9002 with the same supplier ("Acme Synthetic") and no edge. It must not cite PO-1002.

### `order_invoices` (proposed, existing data; needs engine confirmation)
- **Purpose:** invoices recorded against a PO. **Excludes:** totals versus PO value, since `PurchaseOrder` has no amount.
- **Paraphrases:** "Which invoices came in against PO-1002?" / "Has PO-1002 been billed yet?"
- **Near miss:** "When was PO-1002 issued?" is a procure direct lookup.
- **Source and key:** `procure:PurchaseOrder.po_id`, pattern `PO-\d+`. This type is not in finance's `seed_types`.
- **Path:** `procure:PurchaseOrder` ←`BILLED_AGAINST`– `VendorInvoice`, inbound.
- **Proof:** each edge plus the invoice record.
- **Absent or ambiguous:** say "no invoices recorded", not "unbilled".
- **Generic interaction:** `when` cites `settled_on`. Summing `amount_decimal` is only valid within a single `currency`.
- **Positive test:** PO-1002 must cite INV-9001.
- **Forbidden-citation test:** PO-1002 must not cite INV-9002.

## hr

No intents exist and none are proposed. `Employee` has no edges, so every hr question is a direct lookup on `EMP-[0-9]+`, combined with generic `what` or `when`.

- **Supported:** "What is EMP-77's employment status?" / "Since when has that status applied?", citing `employment_status` and `effective_on`.
- **Near miss:** "What did EMP-77 approve?" is a handoff to procure `approvals_by_employee`.
- **Clarification:** a person's name without an ID.
- **Unsupported:** manager, department and status history. The projection upserts, so only the latest status is designed to be visible.
- **Positive test:** record EMP-77 as active, effective 2026-01-05. The answer must cite the `Employee` record.
- **Forbidden-citation test:** it must not cite APR-501 or GRT-3001 as evidence of employment status.

## security

### `access_holder` (existing declaration; retain)
- **Purpose:** which employee holds a given grant. **Excludes:** who authorised it, and whether the resource was actually used.
- **Keyword change:** `access` and `granted` are broad, and "granted" also appears in approval phrasing. Prefer phrases such as "granted to" or "holder".
- **Paraphrases:** "Who holds GRT-3001?" / "Which employee was GRT-3001 granted to?"
- **Near miss:** "When was GRT-3001 revoked?" is a direct lookup of `revoked_on`.
- **Source and key:** `AccessGrant.grant_id`, pattern `GRT-\d+`.
- **Path:** `AccessGrant` –`GRANTED_TO`→ `hr:Employee`, outbound.
- **Proof:** the edge from `security.granted_to.recorded`, which is a separate event from the grant.
- **Absent or ambiguous:** with no edge, say "holder not recorded". If `revoked_on` is absent, say "no revocation recorded", not "active".
- **Generic interaction:** "Is the holder still employed?" adds the endpoint's `employment_status`, with both records cited.
- **Positive test:** record GRT-3001 with an edge to EMP-77. It must cite the grant, the edge and EMP-77.
- **Forbidden-citation test:** record GRT-3002 on the same resource with no edge. It must not cite EMP-77.

### `employee_access` (proposed, existing data; needs engine confirmation)
- **Purpose:** grants recorded for an employee, for offboarding or access review. **Excludes:** entitlement by role or group, which is not modelled.
- **Paraphrases:** "What access does EMP-77 have?" / "Does EMP-77 still hold any unrevoked grants?"
- **Near miss:** "Who can access the payroll-sandbox resource?" is unsupported because `resource` cannot seed.
- **Source and key:** `hr:Employee.employee_id`.
- **Path:** `hr:Employee` ←`GRANTED_TO`– `AccessGrant`, inbound.
- **Proof:** each edge plus the grant's `granted_on` and `revoked_on`.
- **Absent or ambiguous:** say "none recorded"; never say "has no access".
- **Generic interaction:** `when` filters on the grant dates. With an hr status lookup, it supports "terminated but unrevoked" checks, citing both records.
- **Positive test:** EMP-77 must cite GRT-3001.
- **Forbidden-citation test:** EMP-77 must not cite GRT-3002.

## Overlap, ownership and versioning

- **Overlap:**
  - `hr:Employee` is the shared endpoint for procure and security. The reverse tasks should live in the pack that owns the edge, not in hr.
  - `PurchaseOrder` sits between finance and procure. `order_invoices` belongs to finance because finance owns `BILLED_AGAINST`.
  - `supplier` is duplicated on `VendorInvoice` and `PurchaseOrder` with no shared supplier node. It must never be used as a join.
- **Owner:** all four packs declare `owner: decision-evaluation`. Keep that team as catalogue owner. The engine owner should sign off the inbound-traversal and foreign-seed question before the three proposed IDs ship.
- **Versioning:**
  - Keyword narrowing is a patch (1.0.1).
  - A new intent ID or a new edge is a minor (1.1.0).
  - Renaming or removing `approval`, `invoice_order` or `access_holder` is a major and should be avoided.
  - If procure adds the Approval → PurchaseOrder edge in 1.1 and finance uses the invoice-to-approver chain, raise finance to `procure>=1.1`.
