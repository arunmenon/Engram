Below are six proposed onboarding task cards drafted strictly from the supplied `finance@1.0.0`, `hr@1.0.0`, and `procure@1.0.0` schemas under the authoring contract. No cross-domain caller access is assumed, no tools were used, and no retrieval tests have been run.

---

### Interview A — Finance Staff Member

#### Card 1: “AP only gave me INV-61. Which order should I open?”
- **Proposed ID / Pack Binding:** `finance.ap_matching.find_billed_po` (`finance@1.0.0`; exact pack fingerprint pending)
- **Domain / Capability:** `finance` / Invoice-to-Order Reconciliation (cross-references `procure`)
- **Task vs. Lookup (Disposition):** **Dedicated declared task** (binds to `finance@1.0.0` intent `invoice_order`, weight `BILLED_AGAINST: 5`), with **authorized handoff** required if the Finance caller wants to open/read `procure:PurchaseOrder` details
- **Required Starting Identity:** `finance:VendorInvoice` with complete key `invoice_id` (`INV-\d+`, e.g., `INV-61`)
- **Exact Supported Fields:**
  - `finance` scope only: `VendorInvoice.invoice_id` (plus optional context `VendorInvoice.supplier`, `VendorInvoice.settled_on`, `VendorInvoice.currency`, `VendorInvoice.amount_decimal`) and target key `po_id` on `BILLED_AGAINST`
  - Only with explicit `procure` scope: `procure:PurchaseOrder.po_id`, `PurchaseOrder.supplier`, `PurchaseOrder.issued_on`
- **Source Event / Relationship:** `finance.billed_against.recorded` (v1) → edge `BILLED_AGAINST` (`VendorInvoice` → `procure:PurchaseOrder`); seed `VendorInvoice` from `finance.vendorinvoice.recorded` (v1); target node from `procure.purchaseorder.recorded` (v1, if `procure`-authorized)
- **Missing Evidence:** No assumed `finance` → `procure` caller read authorization (`requires: procure>=1.0` does not grant access); no uniqueness/cardinality rule if multiple `BILLED_AGAINST` edges exist for one invoice; unverified pack fingerprint and Spanner tests
- **Near-Miss / Forbidden Citation:**
  - *Near-miss:* Invoice `INV-61` exists (`finance.vendorinvoice.recorded`) with no `BILLED_AGAINST` edge (must return *no match*, not an error), or starting from supplier name without `INV-\d+`
  - *Forbidden:* Citing `procure:PurchaseOrder` fields (`supplier`, `issued_on`) for a `finance`-only caller; matching a PO by `VendorInvoice.supplier == PurchaseOrder.supplier` without `BILLED_AGAINST`; citing `procure:Approval.po_id`
- **Domain Owner Validation:** Named **Finance** owner (with **Procurement** owner for cross-domain PO access/handoff policy) validates whether returning `po_id` suffices for `finance`-only callers, defines multi-PO invoice handling, and signs off on `finance@1.0.0`

---

#### Card 2: “Was the order delivered in full before we paid the bill?”
- **Proposed ID / Pack Binding:** `finance.payment_controls.verify_full_delivery_before_payment` (`finance@1.0.0` / `procure@1.0.0` — gap)
- **Domain / Capability:** `finance` / Payment Controls & Three-Way Match (cross-references `procure` and an absent Receiving/Fulfillment domain)
- **Task vs. Lookup (Disposition):** **Unsupported** (retained as a visible business job with missing evidence; do not invent a usable task route)
- **Required Starting Identity:** Ambiguous as asked; would require `finance:VendorInvoice.invoice_id` (`INV-\d+`) and/or `procure:PurchaseOrder.po_id` (`PO-\d+`), plus a delivery/goods-receipt key (not modeled)
- **Exact Supported Fields (partial only — cannot answer):**
  - `finance` scope: `VendorInvoice.invoice_id`, `VendorInvoice.settled_on` (`required: false`), `VendorInvoice.amount_decimal`, `VendorInvoice.currency`; edge `BILLED_AGAINST` (`invoice_id` → `po_id`)
  - Only with explicit `procure` scope: `PurchaseOrder.po_id`, `PurchaseOrder.issued_on`
- **Source Event / Relationship:** Partial only: `finance.vendorinvoice.recorded` (`VendorInvoice.settled_on`) and `finance.billed_against.recorded` (`BILLED_AGAINST`). **No delivery/receipt event, node, edge, or field exists.**
- **Missing Evidence:** Goods-receipt/delivery entity, delivery completion timestamp, ordered vs. delivered quantities ("in full"), payment confirmation semantics (`settled_on` is optional and an unconstrained `string`), and cross-domain access across `finance`, `procure`, and fulfillment
- **Near-Miss / Forbidden Citation:**
  - *Near-miss:* Comparing `PurchaseOrder.issued_on` or `Approval.approved_on` against `VendorInvoice.settled_on` as a proxy for delivery before payment
  - *Forbidden:* Citing `PurchaseOrder.issued_on`, `Approval.approved_on`, `VendorInvoice.settled_on`, or uncontracted `additional_fields` as proof of delivery or full delivery
- **Domain Owner Validation:** Named **Finance** owner (with **Procurement** / Receiving owners) confirms owning domain for delivery/receipt proof, clarifies whether `VendorInvoice.settled_on` equals payment date, and approves keeping this job `unsupported` until delivery schema/events exist

---

#### Card 3: “What currency is on that invoice?”
- **Proposed ID / Pack Binding:** `finance.invoice_records.lookup_invoice_currency` (`finance@1.0.0`; exact pack fingerprint pending)
- **Domain / Capability:** `finance` / Invoice Record Inspection
- **Task vs. Lookup (Disposition):** **Direct record lookup** (single-node field read; no traversal or dedicated intent needed), preceded by **clarification** when "that invoice" lacks an explicit `invoice_id`
- **Required Starting Identity:** `finance:VendorInvoice` with complete key `invoice_id` (`INV-\d+`; must resolve "that invoice" to a concrete key)
- **Exact Supported Fields:** `VendorInvoice.invoice_id`, `VendorInvoice.currency` (sibling fields on the same node: `supplier`, `settled_on`, `amount_decimal`)
- **Source Event / Relationship:** `finance.vendorinvoice.recorded` (v1) → upserts `VendorInvoice` (`currency`). No edge traversal.
- **Missing Evidence:** Explicit `invoice_id` is omitted in the phrasing ("that invoice"); `currency` is an unconstrained `string` (no ISO-4217 constraint); upsert projection overwrites prior revisions (no invoice amendment history)
- **Near-Miss / Forbidden Citation:**
  - *Near-miss:* Asking "What currency is on PO-61?" (`PurchaseOrder` has no `currency` field) or asking for post-FX settlement currency (not modeled)
  - *Forbidden:* Guessing which `VendorInvoice` "that invoice" refers to without a bound `invoice_id`; citing `PurchaseOrder` fields or inferring currency from `VendorInvoice.amount_decimal`
- **Domain Owner Validation:** Named **Finance** owner confirms `VendorInvoice.currency` is the authoritative billed currency (not settlement FX currency), validates expected currency code format, and agrees to keep this a direct record lookup

---

### Interview B — HR Partner

#### Card 4: “What employment status is recorded for EMP-71 now?”
- **Proposed ID / Pack Binding:** `hr.employee_records.lookup_recorded_status` (`hr@1.0.0`; exact pack fingerprint pending)
- **Domain / Capability:** `hr` / Employee Core Records
- **Task vs. Lookup (Disposition):** **Direct record lookup** (single `Employee` node; no edges or retrieval intents exist or are needed in `hr@1.0.0`)
- **Required Starting Identity:** `hr:Employee` with complete key `employee_id` (`EMP-[0-9]+`, e.g., `EMP-71`)
- **Exact Supported Fields:** `Employee.employee_id`, `Employee.employment_status`, `Employee.effective_on` (return `effective_on` alongside status to qualify *as of when* it was recorded)
- **Source Event / Relationship:** `hr.employment.recorded` (v1) → upserts `Employee` (`employment_status`, `effective_on`). No edges.
- **Missing Evidence:** **Event time vs. current state:** upsert reflects only the latest ingested `hr.employment.recorded` event (`effective_on` may be stale or future-dated relative to "now"); no controlled status enum in schema; pack fingerprint and Spanner tests pending
- **Near-Miss / Forbidden Citation:**
  - *Near-miss:* Asking "Was EMP-71 active on a past date?" (historical status unsupported) or "Who manages EMP-71?" (reporting lines absent)
  - *Forbidden:* Claiming `Employee.employment_status` proves live HRIS status beyond the latest recorded `effective_on` or proves historical status on another date; citing `procure:Approval` / `APPROVED_BY` to infer status
- **Domain Owner Validation:** Named **HR** owner validates valid `employment_status` values, confirms ingestion freshness and future-dated `effective_on` semantics for "recorded now", and signs off on direct record lookup in `hr@1.0.0`

---

#### Card 5: “Was that person employed continuously from March through October?”
- **Proposed ID / Pack Binding:** `hr.employment_history.verify_continuous_employment` (`hr@1.0.0` — gap)
- **Domain / Capability:** `hr` / Employment History & Tenure Verification
- **Task vs. Lookup (Disposition):** **Unsupported** (retained as a visible business job with missing evidence; do not invent a task ID to imply historical proof)
- **Required Starting Identity:** `hr:Employee.employee_id` (`EMP-[0-9]+`, currently deictic "that person") plus a fully specified date range with year(s) and boundary rules ("March through October" lacks a year)
- **Exact Supported Fields (insufficient to answer):** Current upserted snapshot only: `Employee.employee_id`, `Employee.employment_status`, `Employee.effective_on`
- **Source Event / Relationship:** `hr.employment.recorded` (v1) upserts `Employee` by `employee_id`, overwriting earlier states. No employment-period nodes, history edges, or range-query intents exist.
- **Missing Evidence:** Append-only employment history (status transitions, hire/termination/rehire dates, leave intervals), HR policy defining "continuous employment" (e.g., treatment of leaves/gaps), explicit calendar year, and explicit `employee_id`
- **Near-Miss / Forbidden Citation:**
  - *Near-miss:* Seeing `employment_status = "active"` with `effective_on` before March and inferring continuous employment through October
  - *Forbidden:* Citing current upserted `Employee.employment_status` / `Employee.effective_on` as proof of uninterrupted tenure across a date window; citing `procure:Approval.approved_on` activity as proof of continuous employment
- **Domain Owner Validation:** Named **HR** owner defines continuity policy, decides whether employment history/intervals will be added in a future `hr` pack version, and signs off on keeping this job `unsupported` in `hr@1.0.0`

---

#### Card 6: “I have an approval reference APR-51, is the signer active today?”
- **Proposed ID / Pack Binding:** `procure.approval_verification.check_approver_current_status` (`procure@1.0.0` + `hr@1.0.0`; exact pack fingerprints pending)
- **Domain / Capability:** Cross-domain — `procure` / Approval Attribution (owns `APR-51` → signer) + `hr` / Employee Core Records (owns signer's recorded status)
- **Task vs. Lookup (Disposition):** **Authorized handoff** for an HR-only caller (lacks `procure` access to `APR-51`); **dedicated cross-domain task** only if a caller explicitly holds both `procure` and `hr` scopes (chaining `procure@1.0.0` intent `approval` via `APPROVED_BY` with an `hr@1.0.0` `Employee` lookup)
- **Required Starting Identity:** `procure:Approval` with complete key `approval_id` (`APR-[0-9]+`, e.g., `APR-51`)
- **Exact Supported Fields:**
  - `procure` scope only: `Approval.approval_id`, `Approval.po_id`, `Approval.approved_on`, and `APPROVED_BY` target key `employee_id`
  - `hr` scope only: `Employee.employee_id`, `Employee.employment_status`, `Employee.effective_on`
- **Source Event / Relationship:** `procure.approval.recorded` (v1) → upserts `Approval` and edge `APPROVED_BY` (`Approval` → `hr:Employee`); `hr.employment.recorded` (v1) → upserts `Employee` (`employment_status`, `effective_on`)
- **Missing Evidence:**
  - **Cross-domain authorization:** An HR partner cannot be assumed to have `procure` access to `Approval` / `APPROVED_BY` (and `procure`'s `requires: hr>=1.0` grants neither direction of caller access)
  - **Event time vs. "today" & vocabulary:** `Employee.employment_status` is an unconstrained string as of `Employee.effective_on` (not guaranteed live truth "today", and "active" is not formally mapped)
  - **Historical eligibility gap:** Cannot establish whether the signer was active or authorized on `Approval.approved_on`
- **Near-Miss / Forbidden Citation:**
  - *Near-miss:* Asking "Was the signer of APR-51 active when they signed it?" (historical eligibility unsupported) or starting from `PO-51` (`po_id` has no verified lookup route to `Approval` in `procure@1.0.0`)
  - *Forbidden:* Returning `procure:Approval` or `APPROVED_BY` (`employee_id`, `po_id`, `approved_on`) to an HR-only caller lacking `procure` scope (must report *denied access*, not leak target IDs); citing current `Employee.employment_status` as proof of eligibility on `Approval.approved_on`
- **Domain Owner Validation:** Both named **Procurement** and **HR** owners must approve cross-domain caller scope or handoff protocol (whether HR can resolve `APR-*` directly or via Procurement handoff), define which `employment_status` values qualify as "active", and confirm the distinction between current status vs. historical signing eligibility

---

### Bidirectional Review & Denominator Summary (Authoring Contract §4)

- **Existing pack intent coverage:**
  - `finance@1.0.0` → `invoice_order` (`BILLED_AGAINST: 5`): **Mapped** to Card 1 (subject to `procure` scope/handoff policy for PO details).
  - `procure@1.0.0` → `approval` (`APPROVED_BY: 5`): **Partially mapped** to the `procure` leg of Card 6 (requires cross-domain handoff/dual scope; standalone Procurement job *"Who approved APR-XX and when?"* was not directly interviewed here).
  - `hr@1.0.0`: **No declared intents** (consistent with Card 4 as a direct lookup and Card 5 as unsupported).
- **Separate counts / denominators:**
  - **Distinct jobs discovered:** 6 (2 direct lookups [Cards 3, 4]; 1 declared task with cross-domain caveat [Card 1]; 1 cross-domain authorized handoff / dual-scope task [Card 6]; 2 unsupported gaps [Cards 2, 5]) — 0 merged paraphrases, 0 alternate key routes yet.
  - **Scope reviewed by named domain owners:** 0 / 6 (synthetic interview draft awaiting named Finance, HR, and Procurement owner sign-off).
  - **Bindings validated (with exact pack fingerprints & caller scopes):** 0 / 6.
  - **Retrieval tested on hosted Spanner (positive + near-miss + forbidden evidence):** 0 / 6 (no tools / no tests run).
