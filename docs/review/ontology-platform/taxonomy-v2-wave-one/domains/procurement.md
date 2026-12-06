# Procurement

**Accountable domain:** Procurement

**Proposed ontology families:** Sourcing, supplier governance, purchasing and receiving

Owns purchasing decisions and supplier lifecycle. Security assesses risk; Legal approves legal terms; Finance executes disbursement.

### Intake and Sourcing

**Included work:** Purchase request intake, Vendor selection, Emergency purchase (exceptional), Approval authority and delegation

**Accountable roles and proposed sources:**
- Role/system: requester and buyer; intake or procure-to-pay tool. Lifecycle: request → triage → sourcing → selection → approval.
- Procurement approvals owner; Approval policy and delegation register; delegate → approve → expire → audit

**Adjacent ownership boundary:** Owns purchasing decisions and supplier lifecycle. Security assesses risk; Legal approves legal terms; Finance executes disbursement.

#### Purchase request intake

**Purchase request intake** — request ↔ requester, cost centre, budget line, category, approver chain. 

Candidate accountable role: requester and buyer

- **TASK-F2.1.1** · route a new software request
  - route a new software request [amount, category, data handled, budget availability]. Now: current approval status. As-of: the approval matrix in force when the request was approved. Proposed records: request ↔ requester, cost centre, budget line, category, approver chain.
- **TASK-N2.1.1** · Triage new software/service request and confirm funded budget line
  - Triage new software/service request and confirm funded budget line (*Facts:* estimated TCV, department code, business justification, duplicate-tool check; *Current vs PIT:* Current=remaining departmental budget and live approval chain; PIT=budget availability and approver role authority at the moment of request sign-off). Proposed records: `PurchaseRequest -> CostCenter -> BudgetOwner -> ApprovalWorkflow`.
- **PRC-PO-01** · Purchase request status & bottleneck lookup
  - Where is my purchase request stuck—budget, security, legal, or executive approval? Earlier evidence requirement: No requisition node, intake gate, or pending approval workflow exists in procure; only post-facto procure.approval.recorded (Approval: approval_id, po_id, approved_on; APPROVED_BY->hr:Employee) and procure.purchaseorder.recorded (PurchaseOrder: po_id, supplier, issued_on) are declared.

#### Vendor selection

**Vendor selection** — sourcing event ↔ candidates, quotes, evaluation scores, decision. 

Candidate accountable role: requester and buyer

- **TASK-F2.1.2** · compare three quotes
  - compare three quotes [requirements, pricing, terms, risk rating]. Now: the open evaluation. As-of: the quotes and scores at decision time, for audit. Proposed records: sourcing event ↔ candidates, quotes, evaluation scores, decision.
- **TASK-N2.1.2** · Run multi-vendor RFP or approve urgent sole-source exception
  - Run multi-vendor RFP or approve urgent sole-source exception (*Facts:* bid quotes, SLA/feature matrix, TCO comparison, waiver rationale and VP/CFO sign-off; *Current vs PIT:* Current=active preferred vendor shortlist; PIT=competing bids and market benchmarks evaluated at selection date). Proposed records: `SourcingEvent -> VendorBid -> BenchmarkData -> WaiverApproval`.
- **PRC-PO-12** · Duplicate tool / category overlap check
  - Do we already have an approved vendor for this capability before onboarding another? Earlier evidence requirement: No approved vendor catalog, spend category, or capability taxonomy exists in procure or any other pack; procure.purchaseorder.recorded and finance.vendorinvoice.recorded only record supplier as an unstructured string property on individual transactions.

#### Emergency purchase (exceptional)

**Emergency purchase (exceptional)** — request ↔ exception reason, approver, after-the-fact PO. 

Candidate accountable role: requester and buyer

- **TASK-F2.1.3** · regularise a purchase made without a PO
  - regularise a purchase made without a PO [invoice, justification, approver, budget]. Now: unregularised exceptions. As-of: who had authority to grant the exception on that date. Proposed records: request ↔ exception reason, approver, after-the-fact PO.
  - Process post-facto PO for unapproved executive/incident purchase and log compliance exception (*Facts:* incident/business justification, actual spend incurred, retroactive approver, repeat-offender flag; *Current vs PIT:* Current=vendor AP payment status; PIT=policy violation state at invoice receipt vs post-remediation approval state). Proposed records: `EmergencyException -> VendorInvoice -> RetroPO -> PolicyViolation -> AuditLog`.
- **PRC-PO-08** · Retroactive / shadow-IT maverick spend triage
  - A team committed spend without a PO—who informally agreed, and do we issue a retroactive PO or escalate? Earlier evidence requirement: Partial non-PO invoice check only: finance.vendorinvoice.recorded projects VendorInvoice(invoice_id, supplier, settled_on, currency, amount_decimal) (pattern INV-\d+) and finance.billed_against.recorded projects BILLED_AGAINST->procure:PurchaseOrder (intent finance:invoice_order) to check whether a given invoice is linked to a PO.

#### Approval authority and delegation

**Approval authority and delegation** — PO or contract amendment → approval → signer → effective delegation, scope, spend limit and currency 

Candidate accountable role: Procurement approvals owner

- **HR-EMP-09b** · Active approval-delegate lookup
  - Who is covering this person's purchase approvals until they return? Earlier evidence requirement: Configured delegation rules in downstream approval workflows
- **PRC-PO-02a** · Required PO approval matrix lookup
  - Which roles are required to approve this order at its amount? Earlier evidence requirement: Approval policy table keyed by amount, category, and cost center
- **PRC-PO-06** · Split-requisition threshold bypass check
  - Were multiple smaller requisitions to the same vendor submitted close together to avoid executive or security review? Earlier evidence requirement: No requisition entity, submission date, requisition/PO amount, or review threshold rule exists; procure.purchaseorder.recorded only records PurchaseOrder(po_id, supplier, issued_on), and finance.vendorinvoice.recorded records post-billing VendorInvoice(invoice_id, supplier, settled_on, currency, amount_decimal).
- **PRC-PO-11a** · Historical vendor spend approver audit
  - Who approved our purchases from this vendor during the quarter? Earlier evidence requirement: Multi-period PO/requisition approval logs for a vendor
- **PRC-PO-13** · Single PO approval provenance
  - Who approved PO-42, when, and at what approved amount? Earlier evidence requirement: PO approval record approver identity approval timestamp approved PO amount
- **PRC-PO-14** · Historical approval authority
  - Was the person who approved this order authorized for that amount on the approval date? Earlier evidence requirement: The dated approval, amount and currency, applicable policy revision and delegation in force at that instant.
- **TASK-C04** · Who held signing authority for this amendment on its effective date?
  - Who held signing authority for this amendment on its effective date? Proposed records: PO or contract amendment → approval → signer → effective delegation, scope, spend limit and currency

### Vendor Management

**Included work:** Vendor onboarding, Vendor risk assessment (shared with Security), Vendor performance and offboarding

**Accountable roles and proposed sources:**
- Role/system: vendor manager; vendor master in ERP plus risk register. Lifecycle: onboard → assess → active → review → offboard.

**Adjacent ownership boundary:** Owns purchasing decisions and supplier lifecycle. Security assesses risk; Legal approves legal terms; Finance executes disbursement.

#### Vendor onboarding

**Vendor onboarding** — vendor ↔ legal entity, tax ID, bank details, contacts, owner. 

Candidate accountable role: vendor manager

- **FIN-AP-10** · Vendor bank-detail change verification
  - verify a bank-detail change [request source, callback confirmation, previous details]. Now: active vendor data. As-of: vendor data at the time of a past payment. Proposed records: vendor ↔ legal entity, tax ID, bank details, contacts, owner.
  - Was this vendor's remittance-account change verified out-of-band before releasing funds? Earlier evidence requirement: No vendor master, bank-account change, out-of-band verification, or payment-release gating event/node/edge exists in finance, procure, or security; security only models security.accessgrant.recorded (AccessGrant.grant_id, resource, granted_on, revoked_on) and security.granted_to.recorded (GRANTED_TO -> hr:Employee, intent access_holder).
- **TASK-N2.3.1** · Audit vendor master for parent-child consolidation and verified tax/banking records
  - Audit vendor master for parent-child consolidation and verified tax/banking records (*Facts:* legal entity name, TIN/VAT, verified banking callback log, trailing 12-month spend; *Current vs PIT:* Current=active approved remittance details; PIT=historical vendor entity and tax status valid during prior tax/1099 reporting year). Proposed records: `VendorMaster -> ParentSubsidiary -> TaxID/W9 -> BankVerification -> AnnualSpend`.

#### Vendor risk assessment (shared with Security)

**Vendor risk assessment (shared with Security)** — vendor ↔ assessment, data categories, findings, review date. 

Candidate accountable role: vendor manager

- **TASK-F2.2.2** · decide whether a vendor needs reassessment
  - decide whether a vendor needs reassessment [last review date, scope change, data handled]. Now: current risk rating. As-of: the rating when the contract was signed. Proposed records: vendor ↔ assessment, data categories, findings, review date.
- **TASK-N2.1.3** · Route vendor data-access scope to Security and Legal prior to commercial award
  - Route vendor data-access scope to Security and Legal prior to commercial award (*Facts:* data types shared, sub-processor status, hosting region, integration method; *Current vs PIT:* Current=vendor's live risk tier and active sub-processor listing; PIT=data scope and risk disposition approved at initial onboarding). Proposed records: `PurchaseRequest -> Vendor -> DataClassification -> SecurityReview -> DPA`.
- **PRC-PO-03** · Vendor compliance prerequisite check
  - Before issuing a PO to this vendor, have security review, DPA/legal terms, and tax onboarding cleared? Earlier evidence requirement: No vendor compliance entity or clearance events exist across the eight packs; procure.purchaseorder.recorded only stores PurchaseOrder(po_id, supplier, issued_on), and security.accessgrant.recorded/security.granted_to.recorded only model employee AccessGrant(grant_id, resource, granted_on, revoked_on)-[GRANTED_TO]->hr:Employee.

#### Vendor performance and offboarding

**Vendor performance and offboarding** — vendor ↔ service-level results, issues, contract, access grants. 

Candidate accountable role: vendor manager

Single-task capability; further task discrimination is untested.

- **TASK-F2.2.3** · offboard a vendor
  - offboard a vendor [open POs, access to revoke, data-return obligations]. Now: open obligations. As-of: service-level performance over the last contract term. Proposed records: vendor ↔ service-level results, issues, contract, access grants.
  - Execute vendor offboarding checklist following contract termination or insolvency (*Facts:* notice delivery proof, certificate of destruction, revoked OAuth/API tokens, final credit/invoice; *Current vs PIT:* Current=decommissioned vendor status and zero active integrations; PIT=data custody and active access state prior to termination effective date). Proposed records: `Vendor -> TerminationNotice -> DataDeletionCert -> APIKey/SSOIntegration -> FinalInvoice`.

### Contracts and Renewals

**Included work:** Contract record management, Renewal management, Licence and subscription tracking (shared with IT/Security)

**Accountable roles and proposed sources:**
- Role/system: contract manager; contract repository. Lifecycle: draft → negotiate → sign → active → amend → renew or terminate.

**Adjacent ownership boundary:** Owns purchasing decisions and supplier lifecycle. Security assesses risk; Legal approves legal terms; Finance executes disbursement.

#### Contract record management

**Contract record management** — contract ↔ vendor, amendments, term, notice period, owner, price schedule. 

Candidate accountable role: contract manager

- **TASK-F2.3.1** · answer what cancellation notice applies
  - answer what cancellation notice applies [contract, latest amendment, notice clause]. Now: terms after all amendments. As-of: terms in force on a disputed date. Proposed records: contract ↔ vendor, amendments, term, notice period, owner, price schedule.
- **PRC-PO-11b** · Historical vendor contract version lineage
  - Which version of the vendor contract applied when this order was placed? Earlier evidence requirement: Executed contract versions and amendment dates for vendor

#### Renewal management

**Renewal management** — contract ↔ renewal date, notice deadline, usage, business owner. 

Candidate accountable role: contract manager

- **TASK-F2.3.2** · prepare a renewal decision
  - prepare a renewal decision [usage, price change, alternatives, notice deadline]. Now: upcoming deadlines. As-of: licences held and used at the last renewal. Proposed records: contract ↔ renewal date, notice deadline, usage, business owner.
- **TASK-N2.2.2** · Review renewals 90–120 days before notice cutoff and issue non-renewal or renegotiation notice
  - Review renewals 90–120 days before notice cutoff and issue non-renewal or renegotiation notice (*Facts:* opt-out deadline, historical spend growth, usage metrics, uplift caps; *Current vs PIT:* Current=upcoming notice deadlines and current owner; PIT=historical price uplifts and prior-term committed quantities across renewal cycles). Proposed records: `Contract -> RenewalEvent -> OptOutDeadline -> SpendHistory -> BusinessOwner`.
- **PRC-PO-09** · Auto-renewal & opt-out notice tracking
  - Which SaaS contracts enter their cancellation notice window in the next 60 days, and who owns the renew/downsize/cancel decision? Earlier evidence requirement: No contract, SaaS subscription, auto-renewal, cancellation notice window, or decision-owner schema exists in procure or any other pack; procure only declares PurchaseOrder(po_id, supplier, issued_on) and Approval(approval_id, po_id, approved_on).

#### Licence and subscription tracking (shared with IT/Security)

**Licence and subscription tracking (shared with IT/Security)** — licence ↔ contract, assigned user, last use. 

Candidate accountable role: contract manager

Single-task capability; further task discrimination is untested.

- **TASK-F2.3.3** · reclaim unused seats
  - reclaim unused seats [assignments, last-use dates, employment status]. Now: current assignments. As-of: seat count on the true-up date. Proposed records: licence ↔ contract, assigned user, last use.
  - Reclaim inactive seats and consolidate corporate-card tool spend under enterprise agreement (*Facts:* active seat count vs SSO login activity, contract seat floor, expense-card charges; *Current vs PIT:* Current=live assigned vs active seats today; PIT=seat utilization snapshot at prior renewal or quarterly true-up date). Proposed records: `SaaSApp -> LicensePool -> AssignedUser(HRIS/IdP) -> UsageTelemetry -> CardExpense`.

### Purchase Orders and Receiving

**Included work:** PO issuance and change, Receipt confirmation

**Accountable roles and proposed sources:**
- Role/system: buyer; ERP purchasing. Lifecycle: PO created → approved → sent → received → invoiced → closed.

**Adjacent ownership boundary:** Owns purchasing decisions and supplier lifecycle. Security assesses risk; Legal approves legal terms; Finance executes disbursement.

#### PO issuance and change

**PO issuance and change** — PO ↔ request, vendor, lines, approver, change history. 

Candidate accountable role: buyer

- **TASK-F2.4.1** · raise a change order
  - raise a change order [original PO, new amount, reason, re-approval threshold]. Now: open commitment. As-of: the PO version at invoice receipt. Proposed records: PO ↔ request, vendor, lines, approver, change history.
- **TASK-N2.2.1** · Finalize order form terms and issue matching ERP purchase order
  - Finalize order form terms and issue matching ERP purchase order (*Facts:* negotiated unit pricing, liability caps, auto-renewal notice window, billing schedule; *Current vs PIT:* Current=open PO remaining commitment; PIT=exact executed contract text and negotiated rate card on signature date). Proposed records: `Contract/MSA/OrderForm -> PurchaseOrder -> Vendor -> PaymentTerms`.
- **PRC-PO-04** · Open PO commitment & burn-down view
  - How much budget remains on our blanket PO with vendor X, and will current burn exhaust it before quarter-end? Earlier evidence requirement: Partial billing evidence only: procure.purchaseorder.recorded projects PurchaseOrder(po_id, supplier, issued_on) (pattern PO-\d+), and finance.vendorinvoice.recorded/finance.billed_against.recorded project VendorInvoice(invoice_id, supplier, settled_on, currency, amount_decimal)-[BILLED_AGAINST]->procure:PurchaseOrder (intent finance:invoice_order).
- **PRC-PO-05** · PO change order & amendment lineage
  - How did this PO's value, scope, or dates change since original approval, and was the delta re-approved? Earlier evidence requirement: Partial static record only: procure.purchaseorder.recorded upserts PurchaseOrder(po_id, supplier, issued_on), and procure.approval.recorded upserts Approval(approval_id, po_id, approved_on) with APPROVED_BY->hr:Employee (intent procure:approval); no amendment, value, scope, or version-lineage schema exists.
- **PRC-PO-10** · Stale open PO & encumbrance cleanup
  - Which old POs still tie up open budget even though work ended or the vendor stopped billing? Earlier evidence requirement: Partial age and billing links only: procure.purchaseorder.recorded stores PurchaseOrder(po_id, supplier, issued_on), and finance.billed_against.recorded links VendorInvoice(settled_on)-[BILLED_AGAINST]->procure:PurchaseOrder; no PO open/closed lifecycle, budget encumbrance, or work-ended schema exists.
- **PRC-PO-11c** · Historical PO unit-rate pricing audit
  - What unit price was approved for this order line at the time? Earlier evidence requirement: PO line-item unit prices and quantities across periods

#### Receipt confirmation

**Receipt confirmation** — receipt ↔ PO line, receiver, date, quantity or milestone. 

Candidate accountable role: buyer

Single-task capability; further task discrimination is untested.

- **PRC-PO-07** · Goods/service receipt confirmation
  - confirm a services milestone [statement of work, deliverable evidence, acceptor]. Now: unreceived lines. As-of: what had been received at period end, for accruals. Proposed records: receipt ↔ PO line, receiver, date, quantity or milestone.
  - Did the business owner confirm deliverables or seat counts were received so AP can release payment? Earlier evidence requirement: No receipt-confirmation, deliverable, seat-count, business-owner, or AP payment-hold schema exists in procure or finance; finance.vendorinvoice.recorded/finance.billed_against.recorded only store VendorInvoice(invoice_id, supplier, settled_on, currency, amount_decimal)-[BILLED_AGAINST]->procure:PurchaseOrder (intent finance:invoice_order).
