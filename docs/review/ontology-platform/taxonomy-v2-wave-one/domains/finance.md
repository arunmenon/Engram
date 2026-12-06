# Finance

**Candidate business owner:** Finance

**Proposed ontology families:** Accounting, billing, treasury and planning

Owns financial recognition and settlement. Sales supplies accepted commercial terms; Procurement supplies orders and receipts; HR supplies approved pay inputs.

Proposed records and relationships. Tenant-pack verification belongs to Wave 2.

**Owner:** CFO (Controller for accounting; VP FP&A for planning). **Adjacent families:** Sales (bookings, contracts), Procurement (POs, vendors), HR (payroll, headcount), Customer Support (credits), Legal (contract terms).
**Owner:** VP of Finance / Controller (under CFO) | **Adjacent Families:** Sales, Procurement, Human Resources, Customer Support, Software Delivery

## General Ledger and Close

### Journal posting

*Role/system:* Controller; ERP general ledger. *Lifecycle:* period open → journal → reconcile → review → close → lock → reopen (exception).

**Proposed records and links** — journal entry ↔ account, entity, cost centre, preparer, approver, supporting document.

- **F1.1.1** · post an accrual for an unbilled vendor service. [F1.1.1](../discovery/fable.md#L16)
  - [amount, period, cost centre, evidence, approver]. Now: the ledger balance including unposted drafts. As-of: the balance as it stood at period lock, excluding later adjustments.
- **FIN-AP-02** · Is this bill coded to the right expense account, department, and service period before approval? (preserved legacy wording).
  - Required evidence: No event, node, edge, or field in finance or hr records GL/expense accounts, cost centers, departments, service periods, or invoice pre-approval states; existing symbols finance.vendorinvoice.recorded (VendorInvoice) and hr.employment.recorded (Employee.employee_id, employment_status, effective_on) omit all coding and org fields.
- **FIN-AP-11** · Which services were consumed this month under active POs or recurring contracts where no invoice arrived yet? (preserved legacy wording).
  - Required evidence: No service-consumption/receipt, active PO status/balance, recurring contract, or unbilled-accrual event/node/plugin exists in finance or procure; existing symbols are limited to procure.purchaseorder.recorded (PurchaseOrder.po_id, supplier, issued_on) and finance.billed_against.recorded (BILLED_AGAINST: VendorInvoice -> procure:PurchaseOrder).

### Account reconciliation

*Role/system:* Controller; ERP general ledger. *Lifecycle:* period open → journal → reconcile → review → close → lock → reopen (exception).

**Proposed records and links** — account ↔ subledger balance, bank statement, reconciling items, sign-off.

- **F1.1.2** · reconcile cash to the bank statement. [F1.1.2](../discovery/fable.md#L17)
  - [statement, ledger balance, outstanding items]. Now: open reconciling items today. As-of: the reconciliation as certified at period end.

### Period close and lock

*Role/system:* Controller; ERP general ledger. *Lifecycle:* period open → journal → reconcile → review → close → lock → reopen (exception).

**Proposed records and links** — close task ↔ owner, dependency, period, status.

- **F1.1.3** · confirm close readiness. [F1.1.3](../discovery/fable.md#L18)
  - [open tasks, unreconciled accounts, pending approvals]. Now: live checklist status. As-of: which tasks were complete when the lock was applied.

### Prior-period adjustment (exceptional)

*Role/system:* Controller; ERP general ledger. *Lifecycle:* period open → journal → reconcile → review → close → lock → reopen (exception).

**Proposed records and links** — adjustment ↔ original entry, reason, approver, restated report.

- **F1.1.4** · correct a misclassified expense from a closed quarter. [F1.1.4](../discovery/fable.md#L19)
  - [original entry, corrected coding, materiality, approval]. Now: the restated figure. As-of: the figure as originally reported, which must stay retrievable.
- **N1.2.2** · Execute close checklist and post material prior-period adjustment. [N1.2.2](../discovery/neon.md#L21)
  - (*Facts:* subledger totals, accruals, cutoff timestamps, materiality threshold, controller sign-off; *Current vs PIT:* Current=open-period live GL balance; PIT=locked trial balance as of period close vs restated historical comparative balance).
  - Additional proposed evidence: `CloseTask -> SubledgerBalance -> GLAccount -> ReconcilingItem -> AdjustingJE`.
- **FIN-AP-12c** · Which adjustments changed March payables after we closed the books? (preserved legacy wording).
  - Required evidence: Audit log of AP ledger edits/reversals recorded after period close

### Payroll, Commission & Equity Expense Accruals

**Role / Source System:** AP Lead & Accounting Manager / AP Automation + ERP | **Lifecycle:** `Accrued/Invoiced -> Matched -> Approved -> Disbursed -> Reconciled`

**Proposed records and links** — `PayrollRun/CommissionStatement/EquityGrant -> AmortizationSchedule -> GLJournal`.

- **N1.4.2** · Book monthly payroll, bonus, commission amortization, and SBC journals. [N1.4.2](../discovery/neon.md#L35)
  - (*Facts:* gross-to-net register, cost-center splits, vesting events, 409A fair value, amortization period; *Current vs PIT:* Current=unamortized commission asset and active employee cost center; PIT=employee cost center and 409A valuation effective on grant or payroll period date).

### Internal-Use Software Capitalization (ASC 350-40)

**Role / Source System:** AP Lead & Accounting Manager / AP Automation + ERP | **Lifecycle:** `Accrued/Invoiced -> Matched -> Approved -> Disbursed -> Reconciled`

**Proposed records and links** — `Epic/Project -> DevPhase -> EngineeringEffortEstimate -> CapitalizedAsset -> Amortization`.

- **N1.4.3** · Classify quarterly R&D projects into preliminary, application-development, or maintenance phases. [N1.4.3](../discovery/neon.md#L36)
  - (*Facts:* project stage dates, eligible engineer allocations, release go-live date; *Current vs PIT:* Current=net book value of capitalized software; PIT=project lifecycle stage and engineering allocation during the specific development quarter).

## Order-to-Cash

### Invoicing

*Role/system:* Billing operations and revenue accountant; billing system plus ERP receivables. *Lifecycle:* contract → invoice → payment → recognition → renewal, credit or write-off.

**Proposed records and links** — invoice ↔ customer, contract, subscription, price, tax, billing contact.

- **F1.2.1** · issue a mid-term upgrade invoice. [F1.2.1](../discovery/fable.md#L24)
  - [contract amendment, effective date, proration rule, price]. Now: the subscription's current price. As-of: the price and terms in force on the invoice date.
- **N1.1.1** · Generate monthly/annual invoice batch. [N1.1.1](../discovery/neon.md#L13)
  - (*Facts:* active entitlements, tier rates, proration rules, usage totals, tax jurisdiction; *Current vs PIT:* Current=active subscription & live tax profile; PIT=contracted rate card and metered usage frozen at billing period cutoff).
  - Additional proposed evidence: `Account -> Subscription -> OrderForm -> UsageEvent -> Invoice`.

### Revenue recognition

*Role/system:* Billing operations and revenue accountant; billing system plus ERP receivables. *Lifecycle:* contract → invoice → payment → recognition → renewal, credit or write-off.

**Proposed records and links** — contract ↔ performance obligation, schedule, deferred balance, invoice.

- **F1.2.2** · rebuild a schedule after a contract modification. [F1.2.2](../discovery/fable.md#L25)
  - [old schedule, modification date, new term and value]. Now: remaining deferred revenue. As-of: revenue recognised through a given period under the schedule then in force.
- **N1.2.1** · Allocate transaction price and post monthly rev-rec journals. [N1.2.1](../discovery/neon.md#L20)
  - (*Facts:* standalone selling prices, contract start/end dates, service delivery milestones, modification type; *Current vs PIT:* Current=remaining deferred revenue liability; PIT=recognized revenue and SSP allocation effective as of the contract execution or modification date).
  - Additional proposed evidence: `Contract -> PerformanceObligation -> SSPAllocation -> RevSchedule -> JournalEntry`.

### Collections and dunning

*Role/system:* Billing operations and revenue accountant; billing system plus ERP receivables. *Lifecycle:* contract → invoice → payment → recognition → renewal, credit or write-off.

**Proposed records and links** — invoice ↔ payment, due date, dunning step, dispute, account owner.

- **F1.2.3** · decide whether to escalate an overdue account. [F1.2.3](../discovery/fable.md#L26)
  - [aging, open disputes, promised-pay date, open support cases]. Now: today's open balance. As-of: aging at month end, ignoring payments received afterwards.
- **N1.1.2** · Reconcile incoming wires and trigger aged-invoice dunning. [N1.1.2](../discovery/neon.md#L14)
  - (*Facts:* open invoice balances, payment terms, payment receipts, remittance references; *Current vs PIT:* Current=live unpaid balance and dunning stage; PIT=AR aging bucket composition as of month-end close date).
  - Additional proposed evidence: `Invoice -> Payment/Remittance -> BankTransaction -> DunningNotice`.

### Credits, refunds and write-offs (exceptional; shared with Support)

*Role/system:* Billing operations and revenue accountant; billing system plus ERP receivables. *Lifecycle:* contract → invoice → payment → recognition → renewal, credit or write-off.

**Proposed records and links** — credit memo ↔ invoice, reason, originating case or incident, approver.

- **F1.2.4** · issue a service credit after an outage. [F1.2.4](../discovery/fable.md#L27)
  - [contract credit terms, incident duration, affected invoice, approval]. Now: unapplied credit balance. As-of: the credit terms in the contract version valid during the outage.
  - Same job, additional example: Issue disputed or SLA-breach credit memo. [N1.1.3](../discovery/neon.md#L15)
  - (*Facts:* original invoice lines, verified outage/contract clause, approval tier, tax impact; *Current vs PIT:* Current=remaining collectible AR balance; PIT=original billed amount and revenue period affected at invoice issuance).
  - Additional proposed evidence: `DisputeCase -> CreditMemo -> Invoice -> SLAEvent/SupportTicket -> Approval`.

## Accounts Payable and Expenses

### Invoice matching (shared with Procurement)

*Role/system:* AP lead; ERP payables and expense tool. *Lifecycle:* invoice received → matched → approved → scheduled → paid → voided or disputed.

**Proposed records and links** — vendor invoice ↔ PO, receipt, vendor, tolerance, approver.

- **F1.3.1** · resolve a price-mismatch hold. [F1.3.1](../discovery/fable.md#L32)
  - [PO line, receipt, invoice line, tolerance]. Now: current match status. As-of: the PO version approved when the invoice was received.
- **N1.4.1** · Validate vendor bill against PO and release ACH/wire payment run. [N1.4.1](../discovery/neon.md#L34)
  - (*Facts:* PO amount/owner, verified bank details, invoice terms, duplicate check; *Current vs PIT:* Current=open AP aging liability; PIT=vendor bank account and approver limits valid on payment release timestamp).
  - Additional proposed evidence: `Vendor -> PurchaseOrder -> ReceiptConfirmation -> VendorBill -> PaymentBatch`.
- **FIN-AP-01** · Where is this vendor's invoice right now, what is blocking it, and when will it pay? (preserved legacy wording).
  - Required evidence: No event, field, or edge in finance models invoice workflow state, blockers, or scheduled payment date; only partial existing symbols are finance.vendorinvoice.recorded (VendorInvoice.invoice_id, supplier, settled_on, currency, amount_decimal) and finance.billed_against.recorded (BILLED_AGAINST -> procure:PurchaseOrder, intent invoice_order).
- **FIN-AP-03** · Have we already received, scheduled, or paid this bill under a slightly different invoice number or vendor alias? (preserved legacy wording).
  - Required evidence: No event, edge, field, or plugin in finance supports vendor alias resolution, duplicate/fuzzy invoice matching, or received/scheduled payment states; finance.vendorinvoice.recorded only upserts VendorInvoice keyed strictly by invoice_id with supplier, settled_on, currency, and amount_decimal.
- **FIN-AP-04** · Do billed prices, quantities, and tax match the approved PO and confirmed receipt within tolerance? (preserved legacy wording).
  - Required evidence: No event, node, edge, or field in finance or procure models line-item prices, quantities, tax, PO amounts, goods/service receipts, or variance tolerances; only partial existing linkage is finance.billed_against.recorded (BILLED_AGAINST -> procure:PurchaseOrder, intent invoice_order), procure.purchaseorder.recorded (PurchaseOrder.po_id, supplier, issued_on), and procure.approval.recorded (Approval.approval_id, po_id, approved_on; APPROVED_BY -> hr:Employee, intent approval).
- **FIN-AP-05** · Which bills arrived without a valid PO or internal owner, and who can authorize or reject them? (preserved legacy wording).
  - Required evidence: No missing-link plugin, PO validity field, internal owner edge, or authorization/rejection workflow exists in finance, procure, or hr; finance only declares finance.vendorinvoice.recorded (VendorInvoice) and finance.billed_against.recorded (BILLED_AGAINST -> procure:PurchaseOrder).
- **FIN-AP-06** · Which invoices are held in dispute, what amount is contested, and what evidence are we waiting on? (preserved legacy wording).
  - Required evidence: No dispute state, contested/short-pay amount, or pending-evidence event/node/field exists in finance; finance.vendorinvoice.recorded only writes invoice_id, supplier, settled_on, currency, and amount_decimal.
- **FIN-AP-12a** · How much did we owe this vendor at the end of March, by aging bucket? (preserved legacy wording).
  - Required evidence: As-of-date AP subledger snapshot and open balances per vendor
- **FIN-AP-14** · What do we owe vendor X today, which invoices are open, and which are past due? (preserved legacy wording).
  - Required evidence: open AP invoice subledger unpaid balances and due dates vendor and cost-center attributes received-date aging rule (unresolved)

### Payment run

*Role/system:* AP lead; ERP payables and expense tool. *Lifecycle:* invoice received → matched → approved → scheduled → paid → voided or disputed.

**Proposed records and links** — payment ↔ invoice, vendor bank details, batch, approver.

- **F1.3.2** · release the weekly batch. [F1.3.2](../discovery/fable.md#L33)
  - [due invoices, verified bank details, cash position, approvals]. Now: bank details on file today. As-of: the bank details used for a past payment, which matters for fraud investigation.
- **FIN-AP-07** · Which approved invoices must enter this week's payment batch to avoid late fees or capture early-pay discounts? (preserved legacy wording).
  - Required evidence: No invoice approval, due date, payment terms, late-fee rule, early-pay discount term, or payment batch event/node/field exists in finance; finance.vendorinvoice.recorded only captures invoice_id, supplier, settled_on, currency, and amount_decimal.
- **FIN-AP-08** · A vendor says funds never arrived—was payment released, bounced, or routed to stale bank details? (preserved legacy wording).
  - Required evidence: No payment disbursement, bank return/bounce, remittance reference, or vendor bank-detail event/node/field exists in finance; only finance.vendorinvoice.recorded exposes optional VendorInvoice.settled_on.
- **FIN-AP-09** · What open vendor credits or overpayments should we offset before disbursing fresh cash? (preserved legacy wording).
  - Required evidence: No credit memo, overpayment, unapplied balance, or offset event/node/edge/field exists in finance; the pack defines only VendorInvoice and BILLED_AGAINST.
- **FIN-AP-12b** · Who approved this disbursement before the money was released? (preserved legacy wording).
  - Required evidence: Payment approval records linked to settled disbursements
- **FIN-AP-13a** · Did the person approving this payment have authority for that amount on that date? (preserved legacy wording).
  - Required evidence: Payment records compared against required approval-policy thresholds
- **FIN-AP-13b** · Were related payments divided into smaller amounts below the approval threshold? (preserved legacy wording).
  - Required evidence: Multi-payment aggregation by vendor, time window, and amount vs threshold

### Expense reimbursement

*Role/system:* AP lead; ERP payables and expense tool. *Lifecycle:* invoice received → matched → approved → scheduled → paid → voided or disputed.

**Proposed records and links** — expense report ↔ employee, receipt, policy rule, manager, cost centre.

- **F1.3.3** · approve an over-limit expense. [F1.3.3](../discovery/fable.md#L34)
  - [policy limit, receipt, justification, approver authority]. Now: the current policy. As-of: the policy in effect on the spend date.

## Planning and Metrics

### Budget and headcount plan (shared with HR)

*Role/system:* FP&A; planning tool fed by ERP, CRM and HR system. *Lifecycle:* budget → forecast → actuals → variance → reforecast.

**Proposed records and links** — budget line ↔ cost centre, position, plan version, owner.

- **F1.4.1** · check whether a requisition is funded. [F1.4.1](../discovery/fable.md#L39)
  - [position, budget version, committed spend]. Now: the latest reforecast. As-of: the originally approved budget version.
- **HR-EMP-02b** · Who can authorize spending against this cost center? (preserved legacy wording).
  - Required evidence: Authoritative cost-center owner and budget-signoff registry

### Variance analysis

*Role/system:* FP&A; planning tool fed by ERP, CRM and HR system. *Lifecycle:* budget → forecast → actuals → variance → reforecast.

**Proposed records and links** — actual ↔ budget line, driver, commentary.

- **F1.4.2** · explain a cloud-cost overrun. [F1.4.2](../discovery/fable.md#L40)
  - [actuals, budget, usage driver, owning team]. Now: month-to-date actuals. As-of: closed-period actuals against the plan version of that period.
- **N1.3.2** · Run monthly budget-vs-actual variance review with department heads. [N1.3.2](../discovery/neon.md#L28)
  - (*Facts:* approved budget version, open reqs, vendor accruals, cloud COGS vs R&D split; *Current vs PIT:* Current=remaining unspent forecast capacity; PIT=approved annual operating plan baseline vs point-in-time Q2 reforecast).
  - Additional proposed evidence: `CostCenter -> BudgetVersion -> HeadcountPlan/CloudBill -> ActualGLSpend`.

### Recurring-revenue metrics (shared with Sales)

*Role/system:* FP&A; planning tool fed by ERP, CRM and HR system. *Lifecycle:* budget → forecast → actuals → variance → reforecast.

**Proposed records and links** — subscription ↔ customer, contract, movement type (new, expansion, contraction, churn).

- **F1.4.3** · produce a quarter-end recurring-revenue bridge. [F1.4.3](../discovery/fable.md#L41)
  - [opening balance, movements, effective dates]. Now: active subscriptions today. As-of: subscriptions active on the snapshot date, unaffected by later backdated changes.
- **N1.3.1** · Publish monthly ARR waterfall and net retention cohorts. [N1.3.1](../discovery/neon.md#L27)
  - (*Facts:* contracted recurring value, effective start/churn dates, FX normalization, exclusion rules; *Current vs PIT:* Current=live run-rate ARR today; PIT=locked end-of-quarter ARR waterfall reflecting only bookings/churn known as of quarter close).
  - Additional proposed evidence: `Account -> SubscriptionSnapshot -> ARRMovement(New/Expansion/Contraction/Churn) -> Cohort`.

## Treasury, Tax and Audit

### Cash positioning

*Role/system:* Treasurer or tax lead; bank portals, tax engine, control repository. *Lifecycle:* position → file or attest → evidence → remediate.

**Proposed records and links** — bank account ↔ balance, forecast inflow and outflow, entity.

- **F1.5.1** · confirm cover for payroll. [F1.5.1](../discovery/fable.md#L46)
  - [balances, payroll amount, expected receipts]. Now: today's balances. As-of: the cash position on a reporting date.
- **N1.3.3** · Model 13-week cash flow and respond to sudden bank/FX shock. [N1.3.3](../discovery/neon.md#L29)
  - (*Facts:* cash balances, committed vendor payouts, AR collection curve, statutory tax liabilities; *Current vs PIT:* Current=live available liquidity across accounts; PIT=historical cash balance and spot FX rates on settlement or tax-filing cutoff date).
  - Additional proposed evidence: `BankAccount -> CashForecast -> FXRate -> TaxReturn -> Entity`.

### Indirect tax determination

*Role/system:* Treasurer or tax lead; bank portals, tax engine, control repository. *Lifecycle:* position → file or attest → evidence → remediate.

**Proposed records and links** — invoice line ↔ jurisdiction, customer tax status, rate, exemption certificate.

- **F1.5.2** · validate a customer's exemption. [F1.5.2](../discovery/fable.md#L47)
  - [certificate, validity dates, jurisdiction]. Now: the current rate and status. As-of: the rate and exemption valid on the invoice date.

### Audit evidence

*Role/system:* Treasurer or tax lead; bank portals, tax engine, control repository. *Lifecycle:* position → file or attest → evidence → remediate.

**Proposed records and links** — control ↔ evidence, period, performer, exception.

- **F1.5.3** · supply evidence of a quarterly access review of the ERP. [F1.5.3](../discovery/fable.md#L48)
  - [reviewer, user list at review date, decisions]. Now: the current control design. As-of: evidence that the control operated in the audited period.
- **N1.2.3** · Fulfill auditor PBC sample proving revenue/expense cutoff. [N1.2.3](../discovery/neon.md#L22)
  - (*Facts:* immutable posting timestamps, preparer/approver identities, source document hash; *Current vs PIT:* Current=latest amended record state; PIT=exact record attributes, approver authority, and FX rate on the transaction posting date).
  - Additional proposed evidence: `FinancialStatementLine -> GLJournal -> SourceDoc(PO/Invoice/Contract) -> ApprovalLog`.

