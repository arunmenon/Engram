# Procurement

**Candidate business owner:** Procurement

**Proposed ontology families:** Sourcing, supplier governance, purchasing and receiving

Owns purchasing decisions and supplier lifecycle. Security assesses risk; Legal approves legal terms; Finance executes disbursement.

Proposed records and relationships. Tenant-pack verification belongs to Wave 2.

**Owner:** Head of Procurement (reports to CFO or COO). **Adjacent families:** Finance (payables, budget), Security (vendor risk), Legal (contracts), Software Delivery (tooling and cloud spend), HR (contractors).
**Owner:** Head of Procurement (reporting to CFO/COO) | **Adjacent Families:** Finance, Security, Legal, Software Delivery, Human Resources

## Intake and Sourcing

### Purchase request intake

*Role/system:* requester and buyer; intake or procure-to-pay tool. *Lifecycle:* request → triage → sourcing → selection → approval.

**Proposed records and links** — request ↔ requester, cost centre, budget line, category, approver chain.

- **F2.1.1** · route a new software request. [F2.1.1](../discovery/fable.md#L61)
  - [amount, category, data handled, budget availability]. Now: current approval status. As-of: the approval matrix in force when the request was approved.
- **N2.1.1** · Triage new software/service request and confirm funded budget line. [N2.1.1](../discovery/neon.md#L46)
  - (*Facts:* estimated TCV, department code, business justification, duplicate-tool check; *Current vs PIT:* Current=remaining departmental budget and live approval chain; PIT=budget availability and approver role authority at the moment of request sign-off).
  - Additional proposed evidence: `PurchaseRequest -> CostCenter -> BudgetOwner -> ApprovalWorkflow`.
- **HR-EMP-09b** · Who is covering this person's purchase approvals until they return? (preserved legacy wording).
  - Required evidence: Configured delegation rules in downstream approval workflows
- **PRC-PO-01** · Where is my purchase request stuck—budget, security, legal, or executive approval? (preserved legacy wording).
  - Required evidence: No requisition node, intake gate, or pending approval workflow exists in procure; only post-facto procure.approval.recorded (Approval: approval_id, po_id, approved_on; APPROVED_BY->hr:Employee) and procure.purchaseorder.recorded (PurchaseOrder: po_id, supplier, issued_on) are declared.
- **PRC-PO-02a** · Which roles are required to approve this order at its amount? (preserved legacy wording).
  - Required evidence: Approval policy table keyed by amount, category, and cost center
- **PRC-PO-06** · Were multiple smaller requisitions to the same vendor submitted close together to avoid executive or security review? (preserved legacy wording).
  - Required evidence: No requisition entity, submission date, requisition/PO amount, or review threshold rule exists; procure.purchaseorder.recorded only records PurchaseOrder(po_id, supplier, issued_on), and finance.vendorinvoice.recorded records post-billing VendorInvoice(invoice_id, supplier, settled_on, currency, amount_decimal).
- **PRC-PO-11a** · Who approved our purchases from this vendor during the quarter? (preserved legacy wording).
  - Required evidence: Multi-period PO/requisition approval logs for a vendor
- **PRC-PO-13** · Who approved PO-42, when, and at what approved amount? (preserved legacy wording).
  - Required evidence: PO approval record approver identity approval timestamp approved PO amount
- **PRC-PO-14** · Was the person who approved this order authorized for that amount on the approval date? (preserved legacy wording).
  - Required evidence: The dated approval, amount and currency, applicable policy revision and delegation in force at that instant.

### Vendor selection

*Role/system:* requester and buyer; intake or procure-to-pay tool. *Lifecycle:* request → triage → sourcing → selection → approval.

**Proposed records and links** — sourcing event ↔ candidates, quotes, evaluation scores, decision.

- **F2.1.2** · compare three quotes. [F2.1.2](../discovery/fable.md#L62)
  - [requirements, pricing, terms, risk rating]. Now: the open evaluation. As-of: the quotes and scores at decision time, for audit.
- **N2.1.2** · Run multi-vendor RFP or approve urgent sole-source exception. [N2.1.2](../discovery/neon.md#L47)
  - (*Facts:* bid quotes, SLA/feature matrix, TCO comparison, waiver rationale and VP/CFO sign-off; *Current vs PIT:* Current=active preferred vendor shortlist; PIT=competing bids and market benchmarks evaluated at selection date).
  - Additional proposed evidence: `SourcingEvent -> VendorBid -> BenchmarkData -> WaiverApproval`.

### Emergency purchase (exceptional)

*Role/system:* requester and buyer; intake or procure-to-pay tool. *Lifecycle:* request → triage → sourcing → selection → approval.

**Proposed records and links** — request ↔ exception reason, approver, after-the-fact PO.

- **F2.1.3** · regularise a purchase made without a PO. [F2.1.3](../discovery/fable.md#L63)
  - [invoice, justification, approver, budget]. Now: unregularised exceptions. As-of: who had authority to grant the exception on that date.
  - Same job, additional example: Process post-facto PO for unapproved executive/incident purchase and log compliance exception. [N2.2.3](../discovery/neon.md#L55)
  - (*Facts:* incident/business justification, actual spend incurred, retroactive approver, repeat-offender flag; *Current vs PIT:* Current=vendor AP payment status; PIT=policy violation state at invoice receipt vs post-remediation approval state).
  - Additional proposed evidence: `EmergencyException -> VendorInvoice -> RetroPO -> PolicyViolation -> AuditLog`.
- **PRC-PO-08** · A team committed spend without a PO—who informally agreed, and do we issue a retroactive PO or escalate? (preserved legacy wording).
  - Required evidence: Partial non-PO invoice check only: finance.vendorinvoice.recorded projects VendorInvoice(invoice_id, supplier, settled_on, currency, amount_decimal) (pattern INV-\d+) and finance.billed_against.recorded projects BILLED_AGAINST->procure:PurchaseOrder (intent finance:invoice_order) to check whether a given invoice is linked to a PO.

## Vendor Management

### Vendor onboarding

*Role/system:* vendor manager; vendor master in ERP plus risk register. *Lifecycle:* onboard → assess → active → review → offboard.

**Proposed records and links** — vendor ↔ legal entity, tax ID, bank details, contacts, owner.

- **FIN-AP-10** · verify a bank-detail change. [F2.2.1](../discovery/fable.md#L68)
  - [request source, callback confirmation, previous details]. Now: active vendor data. As-of: vendor data at the time of a past payment.
- **FIN-AP-10** · Was this vendor's remittance-account change verified out-of-band before releasing funds? (preserved legacy wording).
  - Required evidence: No vendor master, bank-account change, out-of-band verification, or payment-release gating event/node/edge exists in finance, procure, or security; security only models security.accessgrant.recorded (AccessGrant.grant_id, resource, granted_on, revoked_on) and security.granted_to.recorded (GRANTED_TO -> hr:Employee, intent access_holder).
- **N2.3.1** · Audit vendor master for parent-child consolidation and verified tax/banking records. [N2.3.1](../discovery/neon.md#L60)
  - (*Facts:* legal entity name, TIN/VAT, verified banking callback log, trailing 12-month spend; *Current vs PIT:* Current=active approved remittance details; PIT=historical vendor entity and tax status valid during prior tax/1099 reporting year).
  - Additional proposed evidence: `VendorMaster -> ParentSubsidiary -> TaxID/W9 -> BankVerification -> AnnualSpend`.

### Vendor risk assessment (shared with Security)

*Role/system:* vendor manager; vendor master in ERP plus risk register. *Lifecycle:* onboard → assess → active → review → offboard.

**Proposed records and links** — vendor ↔ assessment, data categories, findings, review date.

- **F2.2.2** · decide whether a vendor needs reassessment. [F2.2.2](../discovery/fable.md#L69)
  - [last review date, scope change, data handled]. Now: current risk rating. As-of: the rating when the contract was signed.
- **N2.1.3** · Route vendor data-access scope to Security and Legal prior to commercial award. [N2.1.3](../discovery/neon.md#L48)
  - (*Facts:* data types shared, sub-processor status, hosting region, integration method; *Current vs PIT:* Current=vendor's live risk tier and active sub-processor listing; PIT=data scope and risk disposition approved at initial onboarding).
  - Additional proposed evidence: `PurchaseRequest -> Vendor -> DataClassification -> SecurityReview -> DPA`.
- **PRC-PO-03** · Before issuing a PO to this vendor, have security review, DPA/legal terms, and tax onboarding cleared? (preserved legacy wording).
  - Required evidence: No vendor compliance entity or clearance events exist across the eight packs; procure.purchaseorder.recorded only stores PurchaseOrder(po_id, supplier, issued_on), and security.accessgrant.recorded/security.granted_to.recorded only model employee AccessGrant(grant_id, resource, granted_on, revoked_on)-[GRANTED_TO]->hr:Employee.

### Vendor performance and offboarding

*Role/system:* vendor manager; vendor master in ERP plus risk register. *Lifecycle:* onboard → assess → active → review → offboard.

**Proposed records and links** — vendor ↔ service-level results, issues, contract, access grants.

- **F2.2.3** · offboard a vendor. [F2.2.3](../discovery/fable.md#L70)
  - [open POs, access to revoke, data-return obligations]. Now: open obligations. As-of: service-level performance over the last contract term.
  - Same job, additional example: Execute vendor offboarding checklist following contract termination or insolvency. [N2.3.3](../discovery/neon.md#L62)
  - (*Facts:* notice delivery proof, certificate of destruction, revoked OAuth/API tokens, final credit/invoice; *Current vs PIT:* Current=decommissioned vendor status and zero active integrations; PIT=data custody and active access state prior to termination effective date).
  - Additional proposed evidence: `Vendor -> TerminationNotice -> DataDeletionCert -> APIKey/SSOIntegration -> FinalInvoice`.

## Contracts and Renewals

### Contract record management

*Role/system:* contract manager; contract repository. *Lifecycle:* draft → negotiate → sign → active → amend → renew or terminate.

**Proposed records and links** — contract ↔ vendor, amendments, term, notice period, owner, price schedule.

- **F2.3.1** · answer what cancellation notice applies. [F2.3.1](../discovery/fable.md#L75)
  - [contract, latest amendment, notice clause]. Now: terms after all amendments. As-of: terms in force on a disputed date.
- **PRC-PO-11b** · Which version of the vendor contract applied when this order was placed? (preserved legacy wording).
  - Required evidence: Executed contract versions and amendment dates for vendor

### Renewal management

*Role/system:* contract manager; contract repository. *Lifecycle:* draft → negotiate → sign → active → amend → renew or terminate.

**Proposed records and links** — contract ↔ renewal date, notice deadline, usage, business owner.

- **F2.3.2** · prepare a renewal decision. [F2.3.2](../discovery/fable.md#L76)
  - [usage, price change, alternatives, notice deadline]. Now: upcoming deadlines. As-of: licences held and used at the last renewal.
- **N2.2.2** · Review renewals 90–120 days before notice cutoff and issue non-renewal or renegotiation notice. [N2.2.2](../discovery/neon.md#L54)
  - (*Facts:* opt-out deadline, historical spend growth, usage metrics, uplift caps; *Current vs PIT:* Current=upcoming notice deadlines and current owner; PIT=historical price uplifts and prior-term committed quantities across renewal cycles).
  - Additional proposed evidence: `Contract -> RenewalEvent -> OptOutDeadline -> SpendHistory -> BusinessOwner`.
- **PRC-PO-09** · Which SaaS contracts enter their cancellation notice window in the next 60 days, and who owns the renew/downsize/cancel decision? (preserved legacy wording).
  - Required evidence: No contract, SaaS subscription, auto-renewal, cancellation notice window, or decision-owner schema exists in procure or any other pack; procure only declares PurchaseOrder(po_id, supplier, issued_on) and Approval(approval_id, po_id, approved_on).

### Licence and subscription tracking (shared with IT/Security)

*Role/system:* contract manager; contract repository. *Lifecycle:* draft → negotiate → sign → active → amend → renew or terminate.

**Proposed records and links** — licence ↔ contract, assigned user, last use.

- **F2.3.3** · reclaim unused seats. [F2.3.3](../discovery/fable.md#L77)
  - [assignments, last-use dates, employment status]. Now: current assignments. As-of: seat count on the true-up date.
  - Same job, additional example: Reclaim inactive seats and consolidate corporate-card tool spend under enterprise agreement. [N2.3.2](../discovery/neon.md#L61)
  - (*Facts:* active seat count vs SSO login activity, contract seat floor, expense-card charges; *Current vs PIT:* Current=live assigned vs active seats today; PIT=seat utilization snapshot at prior renewal or quarterly true-up date).
  - Additional proposed evidence: `SaaSApp -> LicensePool -> AssignedUser(HRIS/IdP) -> UsageTelemetry -> CardExpense`.
- **PRC-PO-12** · Do we already have an approved vendor for this capability before onboarding another? (preserved legacy wording).
  - Required evidence: No approved vendor catalog, spend category, or capability taxonomy exists in procure or any other pack; procure.purchaseorder.recorded and finance.vendorinvoice.recorded only record supplier as an unstructured string property on individual transactions.

## Purchase Orders and Receiving

### PO issuance and change

*Role/system:* buyer; ERP purchasing. *Lifecycle:* PO created → approved → sent → received → invoiced → closed.

**Proposed records and links** — PO ↔ request, vendor, lines, approver, change history.

- **F2.4.1** · raise a change order. [F2.4.1](../discovery/fable.md#L82)
  - [original PO, new amount, reason, re-approval threshold]. Now: open commitment. As-of: the PO version at invoice receipt.
- **N2.2.1** · Finalize order form terms and issue matching ERP purchase order. [N2.2.1](../discovery/neon.md#L53)
  - (*Facts:* negotiated unit pricing, liability caps, auto-renewal notice window, billing schedule; *Current vs PIT:* Current=open PO remaining commitment; PIT=exact executed contract text and negotiated rate card on signature date).
  - Additional proposed evidence: `Contract/MSA/OrderForm -> PurchaseOrder -> Vendor -> PaymentTerms`.
- **PRC-PO-04** · How much budget remains on our blanket PO with vendor X, and will current burn exhaust it before quarter-end? (preserved legacy wording).
  - Required evidence: Partial billing evidence only: procure.purchaseorder.recorded projects PurchaseOrder(po_id, supplier, issued_on) (pattern PO-\d+), and finance.vendorinvoice.recorded/finance.billed_against.recorded project VendorInvoice(invoice_id, supplier, settled_on, currency, amount_decimal)-[BILLED_AGAINST]->procure:PurchaseOrder (intent finance:invoice_order).
- **PRC-PO-05** · How did this PO's value, scope, or dates change since original approval, and was the delta re-approved? (preserved legacy wording).
  - Required evidence: Partial static record only: procure.purchaseorder.recorded upserts PurchaseOrder(po_id, supplier, issued_on), and procure.approval.recorded upserts Approval(approval_id, po_id, approved_on) with APPROVED_BY->hr:Employee (intent procure:approval); no amendment, value, scope, or version-lineage schema exists.
- **PRC-PO-10** · Which old POs still tie up open budget even though work ended or the vendor stopped billing? (preserved legacy wording).
  - Required evidence: Partial age and billing links only: procure.purchaseorder.recorded stores PurchaseOrder(po_id, supplier, issued_on), and finance.billed_against.recorded links VendorInvoice(settled_on)-[BILLED_AGAINST]->procure:PurchaseOrder; no PO open/closed lifecycle, budget encumbrance, or work-ended schema exists.
- **PRC-PO-11c** · What unit price was approved for this order line at the time? (preserved legacy wording).
  - Required evidence: PO line-item unit prices and quantities across periods

### Receipt confirmation

*Role/system:* buyer; ERP purchasing. *Lifecycle:* PO created → approved → sent → received → invoiced → closed.

**Proposed records and links** — receipt ↔ PO line, receiver, date, quantity or milestone.

- **F2.4.2** · confirm a services milestone. [F2.4.2](../discovery/fable.md#L83)
  - [statement of work, deliverable evidence, acceptor]. Now: unreceived lines. As-of: what had been received at period end, for accruals.
- **PRC-PO-07** · Did the business owner confirm deliverables or seat counts were received so AP can release payment? (preserved legacy wording).
  - Required evidence: No receipt-confirmation, deliverable, seat-count, business-owner, or AP payment-hold schema exists in procure or finance; finance.vendorinvoice.recorded/finance.billed_against.recorded only store VendorInvoice(invoice_id, supplier, settled_on, currency, amount_decimal)-[BILLED_AGAINST]->procure:PurchaseOrder (intent finance:invoice_order).

