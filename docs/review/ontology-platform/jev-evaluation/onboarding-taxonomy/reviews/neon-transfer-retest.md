**Bundle:** `sha256:53ec8f65e2b4345e5af62af5b38313779a80f35b35526fc659dc039b9c3ad825`  
**Status:** Proposed onboarding task cards derived strictly from the supplied schemas (no tools invoked; no tests run; no cross-domain caller access assumed).

---

### Interview A — Finance Staff Member

#### 1. `FIN-INV-01` — “AP only gave me INV-61. Which order should I open?”
- **Domain / Capability:** Owning domain `finance` (cross-references `procure`) / Accounts Payable Invoice-to-Order Matching.
- **Task vs. Lookup / Disposition:** **Dedicated task** (`declared task` gated by cross-domain authorization; falls back to `authorized handoff` if caller lacks `procure` / bridge disclosure rights). Not a single-record lookup because `VendorInvoice` does not store `po_id`.
- **Pack Binding:** `finance@1.0.0` (`sha256:f0219044589c908be22cd6accbdc4db9789022e43dde9c1519cdfbedfa03e6e0`) $\rightarrow$ `procure@1.0.0` (`sha256:09e3a1e43f35e54da50eaf91fb40ad42662d1f69f29e09024af1239790ae96cd`).
- **Required Starting Identity:** `finance:VendorInvoice` with complete key `invoice_id` (`INV-61`).
- **Exact Supported Fields (with access restrictions):**
  - `finance:VendorInvoice.invoice_id` (`string`) — *Requires `finance` read grant.*
  - `finance:VendorInvoice.{supplier, settled_on, currency, amount_decimal}` (`string`) — *Requires `finance` read grant (optional context).*
  - Bridge existence `BILLED_AGAINST` — *Protected; requires explicit cross-domain policy permitting Finance callers to see link existence to `procure`.*
  - `procure:PurchaseOrder.po_id` (`string`) — *Protected target ID; requires explicit cross-domain / `procure` disclosure grant (not implied by `finance` grant or pack dependency).*
  - `procure:PurchaseOrder.{supplier, issued_on}` (`string`) — *Protected target attributes; requires explicit `procure` read grant.*
  - Citations (`finance.billed_against.recorded`, `procure.purchaseorder.recorded`) — *Protected for denied callers; suppress link existence, counts, `po_id`, target attributes, and bridge/target citation metadata if unauthorized.*
- **Source Event / Relationship / Intent:** Seed upsert `finance.vendorinvoice.recorded`; outbound edge `BILLED_AGAINST` (`VendorInvoice{invoice_id}` $\rightarrow$ `procure:PurchaseOrder{po_id}`) written by `finance.billed_against.recorded`; target upsert `procure.purchaseorder.recorded`; declared intent `finance:invoice_order` (`weights: {"BILLED_AGAINST": 5}`).
- **Missing Evidence:** Effective cross-domain caller policy (cannot assume Finance can read `procure` or bridge existence); multi-PO cardinality/line-item disambiguation or PO open/closed status; intent keyword mismatch (`invoice_order` keywords `["billed", "invoice"]` do not match this phrasing).
- **Near-Miss / Forbidden Citation:**
  - *Near-miss:* An invoice with no `BILLED_AGAINST` edge (must distinguish no match from denied access), or inferring a PO by matching `VendorInvoice.supplier` to `PurchaseOrder.supplier`.
  - *Forbidden citation:* Any `procure:PurchaseOrder` record, `po_id`, `procure.purchaseorder.recorded`, or `finance.billed_against.recorded` (including edge existence or count) for a caller without explicit cross-domain authorization; never cite `procure.approval.recorded`.
- **Domain Owner Validation:** **Finance owner** (primary) and **Procurement owner** (bridge target) must sign off on cross-domain disclosure of `BILLED_AGAINST` existence, `po_id`, target fields, and citations (vs. handoff), confirm 1:1 vs. 1:N invoice-to-PO policy, and approve expanding `invoice_order` trigger coverage.

---

#### 2. `FIN-PAY-02` — “Was the order delivered in full before we paid the bill?”
- **Domain / Capability:** Owning domain `finance` (cross-references `procure` and an unmodeled Receiving/Fulfillment domain) / Pre-Payment Compliance & Three-Way Match.
- **Task vs. Lookup / Disposition:** **Dedicated task — `unsupported`** (retain in catalogue as a real business job with missing evidence; do not publish as usable).
- **Pack Binding:** Checked `finance@1.0.0` (`sha256:f0219044589c908be22cd6accbdc4db9789022e43dde9c1519cdfbedfa03e6e0`) and `procure@1.0.0` (`sha256:09e3a1e43f35e54da50eaf91fb40ad42662d1f69f29e09024af1239790ae96cd`).
- **Required Starting Identity:** `finance:VendorInvoice` with complete key `invoice_id` (starting from `procure:PurchaseOrder{po_id}` would also require a separate verified route since `BILLED_AGAINST` is outbound from `VendorInvoice`).
- **Exact Supported Fields (partial; insufficient to answer):**
  - `finance:VendorInvoice.{invoice_id, settled_on}` (`string`) — *Requires `finance` read grant (records a settlement date string only; no payment history or partial-payment breakdown).*
  - `BILLED_AGAINST` existence, `procure:PurchaseOrder.{po_id, issued_on}` (`string`), and `procure` citations — *Protected; requires explicit cross-domain `finance` + `procure` disclosure grant. `issued_on` is PO issuance, not delivery.*
- **Source Event / Relationship:** Partial only: `finance.vendorinvoice.recorded`, `finance.billed_against.recorded` (`BILLED_AGAINST`), `procure.purchaseorder.recorded`. **No delivery/goods-receipt node, edge, or writer event exists in any supplied pack.**
- **Missing Evidence:** Goods-receipt / delivery records, `delivered_on` timestamp, ordered vs. received quantities ("in full" proof), partial-delivery/return status, authoritative payment-disbursement event history vs. mutable `settled_on`, and cross-domain access policy.
- **Near-Miss / Forbidden Citation:**
  - *Near-miss:* Comparing `PurchaseOrder.issued_on` or `Approval.approved_on` against `VendorInvoice.settled_on` as a stand-in for delivery date.
  - *Forbidden citation:* Never cite `procure.purchaseorder.recorded` (`issued_on`), `procure.approval.recorded` (`approved_on`), or `sales:FULFILLED_BY_RELEASE` / `pdlc:Release` (software release delivery) as evidence of order delivery; for callers without `procure` permission, suppress `BILLED_AGAINST` existence, counts, `po_id`, and `procure` citation metadata.
- **Domain Owner Validation:** **Finance owner** and **Procurement / Receiving owner** must confirm whether delivery/goods-receipt entities and payment-event history should be added to a pack (and who owns them), define "delivered in full" and date-comparison rules, or confirm this job remains unsupported/out of scope.

---

#### 3. `FIN-INV-03` — “What currency is on that invoice?”
- **Domain / Capability:** Owning domain `finance` / Invoice Record Reference.
- **Task vs. Lookup / Disposition:** **Direct record lookup** (not a dedicated task/intent; falls back to `clarification` if `"that invoice"` lacks an explicit `invoice_id`).
- **Pack Binding:** `finance@1.0.0` (`sha256:f0219044589c908be22cd6accbdc4db9789022e43dde9c1519cdfbedfa03e6e0`).
- **Required Starting Identity:** `finance:VendorInvoice` with complete key `invoice_id` (e.g., `INV-61` resolved explicitly, not guessed from ambiguous context).
- **Exact Supported Fields (with access restrictions):**
  - `finance:VendorInvoice.invoice_id` (`string`) — *Requires `finance` read grant.*
  - `finance:VendorInvoice.currency` (`string`) — *Requires `finance` read grant.*
  - (Optional same-node context: `supplier`, `amount_decimal`, `settled_on` — *same `finance` read grant; no cross-domain bridge.*)
- **Source Event / Relationship:** Node upsert `finance.vendorinvoice.recorded` on `VendorInvoice`. No edge traversal and no intent required.
- **Missing Evidence:** Referent resolution for `"that invoice"` if `invoice_id` is omitted; no ISO-4217 enum constraint, no distinction between billed vs. settlement/FX currency, and no amendment/version history if an invoice record was overwritten.
- **Near-Miss / Forbidden Citation:**
  - *Near-miss:* Missing `invoice_id` or blank `currency` (must ask for clarification or return no match rather than inferring currency from `supplier` or another invoice for the same vendor).
  - *Forbidden citation:* Never cite a different `VendorInvoice`, `procure:PurchaseOrder` (cross-domain and has no currency field), or `sales:R01Deal` (`amount_usd` / `final_amount_usd`).
- **Domain Owner Validation:** **Finance owner** must confirm `VendorInvoice.currency` is the authoritative invoice currency (vs. settlement currency), whether historical currency corrections matter, and sign off on keeping this a direct lookup.

---

### Interview B — HR Partner

#### 4. `HR-EMP-01` — “What employment status is recorded for EMP-71 now?”
- **Domain / Capability:** Owning domain `hr` / Employee Record Lookup.
- **Task vs. Lookup / Disposition:** **Direct record lookup** (single-record read; not a dedicated task).
- **Pack Binding:** `hr@1.0.0` (`sha256:d17f04abc0a6a9c4e526f85b5587699ba711860588dd96e5ca4645d4e8f2363b`).
- **Required Starting Identity:** `hr:Employee` with complete key `employee_id` (`EMP-71`).
- **Exact Supported Fields (with access restrictions):**
  - `hr:Employee.employee_id` (`string`) — *Requires `hr` read grant (scoped per HR policy).*
  - `hr:Employee.employment_status` (`string`) — *Requires `hr` read grant.*
  - `hr:Employee.effective_on` (`string`) — *Requires `hr` read grant (must accompany `employment_status` to ground recorded state vs. real-time "now").*
- **Source Event / Relationship:** Node upsert `hr.employment.recorded` on `Employee`. No edges or intents (`hr` declares `edges: {}`, `intents: {}`).
- **Missing Evidence:** Un-ingested changes occurring after the latest `hr.employment.recorded` event; no schema enum defining valid `employment_status` values; no secondary identifier (such as employee name) to cross-check `EMP-71`.
- **Near-Miss / Forbidden Citation:**
  - *Near-miss:* Non-existent `employee_id` (distinguish no match from denied access), prefix/ID confusion (e.g., `EMP-710`), or omitting `effective_on` when the record is stale or future-dated.
  - *Forbidden citation:* Never cite `security:AccessGrant` (`security.granted_to.recorded`, `revoked_on`), `procure:Approval` (`procure.approval.recorded`), or `core:Entity` as proxy proof of current HR employment status.
- **Domain Owner Validation:** **HR owner** must confirm `Employee.employment_status` + `effective_on` from `hr.employment.recorded` is authoritative for "recorded now", define the canonical status vocabulary, confirm population-level HR caller scoping, and approve direct-lookup disposition.

---

#### 5. `HR-EMP-02` — “Was that person employed continuously from March through October?”
- **Domain / Capability:** Owning domain `hr` / Employment History & Tenure Continuity.
- **Task vs. Lookup / Disposition:** **Dedicated task — `unsupported`** (retain in catalogue as a discovered job with missing evidence; inventing a task ID cannot supply missing history).
- **Pack Binding:** `hr@1.0.0` (`sha256:d17f04abc0a6a9c4e526f85b5587699ba711860588dd96e5ca4645d4e8f2363b`).
- **Required Starting Identity:** `hr:Employee` with complete key `employee_id` (explicit ID required for `"that person"`) plus explicit calendar year and boundary dates for "March through October".
- **Exact Supported Fields (insufficient to answer):**
  - `hr:Employee.{employee_id, employment_status, effective_on}` (`string`) — *Requires `hr` read grant; captures only a single upserted current-state snapshot, not a historical timeline.*
- **Source Event / Relationship:** Only `hr.employment.recorded` upserting `Employee`. No temporal/history nodes, no status-transition log bound to retrieval, and no `hr` edges or intents.
- **Missing Evidence:** Event-time history of employment intervals (`start_date`, `end_date`, terminations/rehires, leaves of absence); year specification for March–October; business policy defining whether leaves or status changes break "continuous" employment.
- **Near-Miss / Forbidden Citation:**
  - *Near-miss:* Answering "yes" because current `employment_status` is active and `effective_on` predates March (current state cannot rule out an intervening termination/rehire or break).
  - *Forbidden citation:* Never cite a single `hr.employment.recorded` snapshot as proof of continuity across the interval; never cite `security:AccessGrant` (`granted_on`/`revoked_on`) or `procure:Approval` (`approved_on`) across domains as proxy evidence of employment tenure.
- **Domain Owner Validation:** **HR owner** must decide whether to add immutable employment-interval/status-history modeling to `hr` (and define the continuity policy for leaves/rehires) or confirm historical continuity checks stay in the HRIS system of record.

---

#### 6. `PROC-APR-01` (cross-referenced by `hr`) — “I have an approval reference APR-51, is the signer active today?”
- **Domain / Capability:** Owning domain `procure` (owns `Approval` seed and `APPROVED_BY` bridge; cross-references `hr` for `Employee` status) / Approval Signer Verification (Cross-Domain).
- **Task vs. Lookup / Disposition:** **Dedicated task — `authorized handoff`** (or dual-domain gated `declared task` only for callers explicitly authorized in both `procure` and `hr` with bridge disclosure policy; **not usable directly by an HR-only caller**).
- **Pack Binding:** `procure@1.0.0` (`sha256:09e3a1e43f35e54da50eaf91fb40ad42662d1f69f29e09024af1239790ae96cd`) $\rightarrow$ `hr@1.0.0` (`sha256:d17f04abc0a6a9c4e526f85b5587699ba711860588dd96e5ca4645d4e8f2363b`).
- **Required Starting Identity:** `procure:Approval` with complete key `approval_id` (`APR-51`). Must confirm `procure:Approval` rather than `pdlc:DesignApproval` (which also keys on `approval_id`).
- **Exact Supported Fields (with field-level cross-domain restrictions):**
  - `procure:Approval.approval_id` (`string`) — *Protected seed; requires explicit `procure` read grant (an `hr` grant does **not** grant access).*
  - `procure:Approval.{po_id, approved_on}` (`string`) — *Requires `procure` read grant; keep redacted for HR callers unless expressly permitted.*
  - Bridge existence `procure:APPROVED_BY` — *Protected; requires explicit cross-domain disclosure policy.*
  - Target ID `hr:Employee.employee_id` (`string`) — *Protected across the bridge; revealing which `employee_id` signed `APR-51` requires explicit `procure` + bridge disclosure policy.*
  - `hr:Employee.{employment_status, effective_on}` (`string`) — *Requires `hr` read grant, AND cannot be disclosed in response to `APR-51` unless the caller is also authorized to traverse `procure:Approval` and `APPROVED_BY` (otherwise Procurement must resolve `employee_id` and hand off to HR).*
  - Citations (`procure.approval.recorded`, `hr.employment.recorded`) — *For an HR-only caller denied `procure` / bridge access, exclude all identifying counts, `approval_id`/`po_id`/`employee_id` linkage, derived status attributes, and `procure.approval.recorded` citation metadata.*
- **Source Event / Relationship / Intent:** `procure.approval.recorded` (upserts `procure:Approval` and writes outbound edge `APPROVED_BY` from `Approval{approval_id}` $\rightarrow$ `hr:Employee{employee_id}`); target upsert `hr.employment.recorded`; declared intent `procure:approval` (`keywords: ["approved", "approval", "approver"]`, `weights: {"APPROVED_BY": 5}`) covers the first leg only.
- **Missing Evidence:** Cross-domain authorization policy for an HR caller to read `procure:Approval` and `APPROVED_BY`; formal mapping of `employment_status` values to "active"; freshness guarantee for "today" beyond `effective_on`; disambiguation rule separating `procure:Approval` from `pdlc:DesignApproval` (`approval_id`). Also note: current `employment_status` does **not** prove historical signing authority on `Approval.approved_on`.
- **Near-Miss / Forbidden Citation:**
  - *Near-miss:* Resolving `APR-51` against `pdlc:DesignApproval` (`approval_id`, `reviewer`) instead of `procure:Approval`; returning "no match" instead of denied/handoff when an HR caller lacks `procure` permission; conflating "active today" with "was eligible on `approved_on`".
  - *Forbidden citation:* For a caller without explicit `procure` + bridge authorization, **any** citation to `procure.approval.recorded`, `procure:Approval` (`po_id`, `approved_on`), `APPROVED_BY` existence/count, or the bridged `hr:Employee` (`employee_id`, `employment_status`, `effective_on`, `hr.employment.recorded`); never cite `pdlc.design.approval_recorded` or `security.granted_to.recorded`.
- **Domain Owner Validation:** **Procurement owner** (owning domain for `Approval`/`APPROVED_BY`) and **HR owner** (target domain for `Employee`) must decide between scoped dual-domain access (with `po_id`/`approved_on` redaction rules) vs. an **authorized handoff** (Procurement provides `employee_id`, HR runs `HR-EMP-01`), confirm `approval_id` namespace disambiguation from `pdlc:DesignApproval`, and define which `employment_status` values count as "active".

---

### Bidirectional Review & Validation Denominators
- **Scope reviewed:** `6` distinct discovered jobs across `2` operator interviews (`0/6` signed off by named domain owners).
- **Schema bindings validated (static, supplied bundle only):** `6/6` mapped (`2` direct lookups: `FIN-INV-03`, `HR-EMP-01`; `1` declared task pending cross-domain policy: `FIN-INV-01`; `1` cross-domain authorized handoff / gated task: `PROC-APR-01`; `2` unsupported: `FIN-PAY-02`, `HR-EMP-02`).
- **Retrieval tested on hosted Spanner:** `0/6` (no tests run; positive, near-miss, and cross-domain denial tests are required before publishing any card as usable).
- **Existing intent reverse-check (in interviewed domains):**
  - `finance:invoice_order` $\rightarrow$ supports `FIN-INV-01` (subject to cross-domain policy and keyword coverage review).
  - `procure:approval` $\rightarrow$ supports only the `Approval --APPROVED_BY--> Employee` leg of `PROC-APR-01` (gated by `procure` + cross-domain policy).
  - `hr` intents $\rightarrow$ none declared (`{}`), matching `HR-EMP-01` (direct lookup) and `HR-EMP-02` (missing history schema).
