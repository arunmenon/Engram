# Finance

**Accountable domain:** Finance

**Proposed ontology families:** Accounting, billing, treasury and planning

Owns financial recognition and settlement. Sales supplies accepted commercial terms; Procurement supplies orders and receipts; HR supplies approved pay inputs.

### General Ledger and Close

**Included work:** Journal posting, Account reconciliation, Period close and lock, Prior-period adjustment (exceptional), Payroll, Commission & Equity Expense Accruals, Internal-Use Software Capitalization (ASC 350-40)

**Accountable roles and proposed sources:**
- Role/system: Controller; ERP general ledger. Lifecycle: period open → journal → reconcile → review → close → lock → reopen (exception).
- Role / Source System: AP Lead & Accounting Manager / AP Automation + ERP | Lifecycle: Accrued/Invoiced -> Matched -> Approved -> Disbursed -> Reconciled

**Adjacent ownership boundary:** Owns financial recognition and settlement. Sales supplies accepted commercial terms; Procurement supplies orders and receipts; HR supplies approved pay inputs.

#### Journal posting

**Journal posting** — journal entry ↔ account, entity, cost centre, preparer, approver, supporting document. 

Candidate accountable role: Controller

- **TASK-F1.1.1** · post an accrual for an unbilled vendor service
  - post an accrual for an unbilled vendor service [amount, period, cost centre, evidence, approver]. Now: the ledger balance including unposted drafts. As-of: the balance as it stood at period lock, excluding later adjustments. Proposed records: journal entry ↔ account, entity, cost centre, preparer, approver, supporting document.
- **FIN-AP-11** · Unbilled period-end accrual estimation
  - Which services were consumed this month under active POs or recurring contracts where no invoice arrived yet? Earlier evidence requirement: No service-consumption/receipt, active PO status/balance, recurring contract, or unbilled-accrual event/node/plugin exists in finance or procure; existing symbols are limited to procure.purchaseorder.recorded (PurchaseOrder.po_id, supplier, issued_on) and finance.billed_against.recorded (BILLED_AGAINST: VendorInvoice -> procure:PurchaseOrder).

#### Account reconciliation

**Account reconciliation** — account ↔ subledger balance, bank statement, reconciling items, sign-off. 

Candidate accountable role: Controller

Single-task capability; further task discrimination is untested.

- **TASK-F1.1.2** · reconcile cash to the bank statement
  - reconcile cash to the bank statement [statement, ledger balance, outstanding items]. Now: open reconciling items today. As-of: the reconciliation as certified at period end. Proposed records: account ↔ subledger balance, bank statement, reconciling items, sign-off.

#### Period close and lock

**Period close and lock** — close task ↔ owner, dependency, period, status. 

Candidate accountable role: Controller

Single-task capability; further task discrimination is untested.

- **TASK-F1.1.3** · confirm close readiness
  - confirm close readiness [open tasks, unreconciled accounts, pending approvals]. Now: live checklist status. As-of: which tasks were complete when the lock was applied. Proposed records: close task ↔ owner, dependency, period, status.

#### Prior-period adjustment (exceptional)

**Prior-period adjustment (exceptional)** — adjustment ↔ original entry, reason, approver, restated report. 

Candidate accountable role: Controller

- **TASK-F1.1.4** · correct a misclassified expense from a closed quarter
  - correct a misclassified expense from a closed quarter [original entry, corrected coding, materiality, approval]. Now: the restated figure. As-of: the figure as originally reported, which must stay retrievable. Proposed records: adjustment ↔ original entry, reason, approver, restated report.
- **TASK-N1.2.2** · Execute close checklist and post material prior-period adjustment
  - Execute close checklist and post material prior-period adjustment (*Facts:* subledger totals, accruals, cutoff timestamps, materiality threshold, controller sign-off; *Current vs PIT:* Current=open-period live GL balance; PIT=locked trial balance as of period close vs restated historical comparative balance). Proposed records: `CloseTask -> SubledgerBalance -> GLAccount -> ReconcilingItem -> AdjustingJE`.
- **FIN-AP-12c** · Post-close AP changes audit
  - Which adjustments changed March payables after we closed the books? Earlier evidence requirement: Audit log of AP ledger edits/reversals recorded after period close

#### Payroll, Commission & Equity Expense Accruals

**Payroll, Commission & Equity Expense Accruals** — `PayrollRun/CommissionStatement/EquityGrant -> AmortizationSchedule -> GLJournal`. 

Candidate accountable role: AP Lead & Accounting Manager

Single-task capability; further task discrimination is untested.

- **TASK-N1.4.2** · Book monthly payroll, bonus, commission amortization, and SBC journals
  - Book monthly payroll, bonus, commission amortization, and SBC journals (*Facts:* gross-to-net register, cost-center splits, vesting events, 409A fair value, amortization period; *Current vs PIT:* Current=unamortized commission asset and active employee cost center; PIT=employee cost center and 409A valuation effective on grant or payroll period date). Proposed records: `PayrollRun/CommissionStatement/EquityGrant -> AmortizationSchedule -> GLJournal`.

#### Internal-Use Software Capitalization (ASC 350-40)

**Internal-Use Software Capitalization (ASC 350-40)** — `Epic/Project -> DevPhase -> EngineeringEffortEstimate -> CapitalizedAsset -> Amortization`. 

Candidate accountable role: AP Lead & Accounting Manager

Single-task capability; further task discrimination is untested.

- **TASK-N1.4.3** · Classify quarterly R&D projects into preliminary, application-development, or maintenance phases
  - Classify quarterly R&D projects into preliminary, application-development, or maintenance phases (*Facts:* project stage dates, eligible engineer allocations, release go-live date; *Current vs PIT:* Current=net book value of capitalized software; PIT=project lifecycle stage and engineering allocation during the specific development quarter). Proposed records: `Epic/Project -> DevPhase -> EngineeringEffortEstimate -> CapitalizedAsset -> Amortization`.

### Order-to-Cash

**Included work:** Invoicing, Revenue recognition, Collections and dunning, Credits, refunds and write-offs (exceptional; shared with Support), Cash application

**Accountable roles and proposed sources:**
- Role/system: Billing operations and revenue accountant; billing system plus ERP receivables. Lifecycle: contract → invoice → payment → recognition → renewal, credit or write-off.
- Role / Source System: Billing & AR Manager / Billing Engine (e.g., Stripe Billing) + ERP (NetSuite) | Lifecycle: Contracted -> Invoiced -> Collected/Dunning -> Settled/Written-Off

**Adjacent ownership boundary:** Owns financial recognition and settlement. Sales supplies accepted commercial terms; Procurement supplies orders and receipts; HR supplies approved pay inputs.

#### Invoicing

**Invoicing** — invoice ↔ customer, contract, subscription, price, tax, billing contact. 

Candidate accountable role: Billing operations and revenue accountant

- **TASK-F1.2.1** · issue a mid-term upgrade invoice
  - issue a mid-term upgrade invoice [contract amendment, effective date, proration rule, price]. Now: the subscription's current price. As-of: the price and terms in force on the invoice date. Proposed records: invoice ↔ customer, contract, subscription, price, tax, billing contact.
- **TASK-N1.1.1** · Generate monthly/annual invoice batch
  - Generate monthly/annual invoice batch (*Facts:* active entitlements, tier rates, proration rules, usage totals, tax jurisdiction; *Current vs PIT:* Current=active subscription & live tax profile; PIT=contracted rate card and metered usage frozen at billing period cutoff). Proposed records: `Account -> Subscription -> OrderForm -> UsageEvent -> Invoice`.

#### Revenue recognition

**Revenue recognition** — contract ↔ performance obligation, schedule, deferred balance, invoice. 

Candidate accountable role: Billing operations and revenue accountant

- **TASK-F1.2.2** · rebuild a schedule after a contract modification
  - rebuild a schedule after a contract modification [old schedule, modification date, new term and value]. Now: remaining deferred revenue. As-of: revenue recognised through a given period under the schedule then in force. Proposed records: contract ↔ performance obligation, schedule, deferred balance, invoice.
- **TASK-N1.2.1** · Allocate transaction price and post monthly rev-rec journals
  - Allocate transaction price and post monthly rev-rec journals (*Facts:* standalone selling prices, contract start/end dates, service delivery milestones, modification type; *Current vs PIT:* Current=remaining deferred revenue liability; PIT=recognized revenue and SSP allocation effective as of the contract execution or modification date). Proposed records: `Contract -> PerformanceObligation -> SSPAllocation -> RevSchedule -> JournalEntry`.

#### Collections and dunning

**Collections and dunning** — invoice ↔ payment, due date, dunning step, dispute, account owner. 

Candidate accountable role: Billing operations and revenue accountant

Single-task capability; further task discrimination is untested.

- **TASK-F1.2.3** · decide whether to escalate an overdue account
  - decide whether to escalate an overdue account [aging, open disputes, promised-pay date, open support cases]. Now: today's open balance. As-of: aging at month end, ignoring payments received afterwards. Proposed records: invoice ↔ payment, due date, dunning step, dispute, account owner.

#### Credits, refunds and write-offs (exceptional; shared with Support)

**Credits, refunds and write-offs (exceptional; shared with Support)** — credit memo ↔ invoice, reason, originating case or incident, approver. 

Candidate accountable role: Billing operations and revenue accountant

Single-task capability; further task discrimination is untested.

- **TASK-F1.2.4** · issue a service credit after an outage
  - issue a service credit after an outage [contract credit terms, incident duration, affected invoice, approval]. Now: unapplied credit balance. As-of: the credit terms in the contract version valid during the outage. Proposed records: credit memo ↔ invoice, reason, originating case or incident, approver.
  - Issue disputed or SLA-breach credit memo (*Facts:* original invoice lines, verified outage/contract clause, approval tier, tax impact; *Current vs PIT:* Current=remaining collectible AR balance; PIT=original billed amount and revenue period affected at invoice issuance). Proposed records: `DisputeCase -> CreditMemo -> Invoice -> SLAEvent/SupportTicket -> Approval`.

#### Cash application

**Cash application** — Customer receipt → bank transaction → allocation → customer invoice; unapplied amount and currency 

Candidate accountable role: Cash application lead

- **TASK-N1.1.2** · Reconcile incoming wires and trigger aged-invoice dunning
  - Reconcile incoming wires and trigger aged-invoice dunning (*Facts:* open invoice balances, payment terms, payment receipts, remittance references; *Current vs PIT:* Current=live unpaid balance and dunning stage; PIT=AR aging bucket composition as of month-end close date). Proposed records: `Invoice -> Payment/Remittance -> BankTransaction -> DunningNotice`.
- **TASK-C01** · Which incoming payments remain unapplied as of the reconciliation date?
  - Which incoming payments remain unapplied as of the reconciliation date? Proposed records: Customer receipt → bank transaction → allocation → customer invoice; unapplied amount and currency

### Accounts Payable and Expenses

**Included work:** Invoice matching (shared with Procurement), Payment run, Expense reimbursement, Payables ledger and aging

**Accountable roles and proposed sources:**
- Role/system: AP lead; ERP payables and expense tool. Lifecycle: invoice received → matched → approved → scheduled → paid → voided or disputed.

**Adjacent ownership boundary:** Owns financial recognition and settlement. Sales supplies accepted commercial terms; Procurement supplies orders and receipts; HR supplies approved pay inputs.

#### Invoice matching (shared with Procurement)

**Invoice matching (shared with Procurement)** — vendor invoice ↔ PO, receipt, vendor, tolerance, approver. 

Candidate accountable role: AP lead

- **TASK-F1.3.1** · resolve a price-mismatch hold
  - resolve a price-mismatch hold [PO line, receipt, invoice line, tolerance]. Now: current match status. As-of: the PO version approved when the invoice was received. Proposed records: vendor invoice ↔ PO, receipt, vendor, tolerance, approver.
- **TASK-N1.4.1** · Validate vendor bill against PO and release ACH/wire payment run
  - Validate vendor bill against PO and release ACH/wire payment run (*Facts:* PO amount/owner, verified bank details, invoice terms, duplicate check; *Current vs PIT:* Current=open AP aging liability; PIT=vendor bank account and approver limits valid on payment release timestamp). Proposed records: `Vendor -> PurchaseOrder -> ReceiptConfirmation -> VendorBill -> PaymentBatch`.
- **FIN-AP-02** · GL & cost-center coding verification
  - Is this bill coded to the right expense account, department, and service period before approval? Earlier evidence requirement: No event, node, edge, or field in finance or hr records GL/expense accounts, cost centers, departments, service periods, or invoice pre-approval states; existing symbols finance.vendorinvoice.recorded (VendorInvoice) and hr.employment.recorded (Employee.employee_id, employment_status, effective_on) omit all coding and org fields.
- **FIN-AP-03** · Duplicate & resubmitted bill check
  - Have we already received, scheduled, or paid this bill under a slightly different invoice number or vendor alias? Earlier evidence requirement: No event, edge, field, or plugin in finance supports vendor alias resolution, duplicate/fuzzy invoice matching, or received/scheduled payment states; finance.vendorinvoice.recorded only upserts VendorInvoice keyed strictly by invoice_id with supplier, settled_on, currency, and amount_decimal.
- **FIN-AP-04** · 3-way match (PO / receipt / invoice)
  - Do billed prices, quantities, and tax match the approved PO and confirmed receipt within tolerance? Earlier evidence requirement: No event, node, edge, or field in finance or procure models line-item prices, quantities, tax, PO amounts, goods/service receipts, or variance tolerances; only partial existing linkage is finance.billed_against.recorded (BILLED_AGAINST -> procure:PurchaseOrder, intent invoice_order), procure.purchaseorder.recorded (PurchaseOrder.po_id, supplier, issued_on), and procure.approval.recorded (Approval.approval_id, po_id, approved_on; APPROVED_BY -> hr:Employee, intent approval).
- **FIN-AP-05** · Non-PO & orphan invoice triage
  - Which bills arrived without a valid PO or internal owner, and who can authorize or reject them? Earlier evidence requirement: No missing-link plugin, PO validity field, internal owner edge, or authorization/rejection workflow exists in finance, procure, or hr; finance only declares finance.vendorinvoice.recorded (VendorInvoice) and finance.billed_against.recorded (BILLED_AGAINST -> procure:PurchaseOrder).
- **FIN-AP-06** · Vendor billing dispute & short-pay tracking
  - Which invoices are held in dispute, what amount is contested, and what evidence are we waiting on? Earlier evidence requirement: No dispute state, contested/short-pay amount, or pending-evidence event/node/field exists in finance; finance.vendorinvoice.recorded only writes invoice_id, supplier, settled_on, currency, and amount_decimal.

#### Payment run

**Payment run** — payment ↔ invoice, vendor bank details, batch, approver. 

Candidate accountable role: AP lead

- **TASK-F1.3.2** · release the weekly batch
  - release the weekly batch [due invoices, verified bank details, cash position, approvals]. Now: bank details on file today. As-of: the bank details used for a past payment, which matters for fraud investigation. Proposed records: payment ↔ invoice, vendor bank details, batch, approver.
- **FIN-AP-07** · Payment-run prioritization & cash timing
  - Which approved invoices must enter this week's payment batch to avoid late fees or capture early-pay discounts? Earlier evidence requirement: No invoice approval, due date, payment terms, late-fee rule, early-pay discount term, or payment batch event/node/field exists in finance; finance.vendorinvoice.recorded only captures invoice_id, supplier, settled_on, currency, and amount_decimal.
- **FIN-AP-08** · Payment return & remittance tracing
  - A vendor says funds never arrived—was payment released, bounced, or routed to stale bank details? Earlier evidence requirement: No payment disbursement, bank return/bounce, remittance reference, or vendor bank-detail event/node/field exists in finance; only finance.vendorinvoice.recorded exposes optional VendorInvoice.settled_on.
- **FIN-AP-09** · Unapplied credit memos & overpayments
  - What open vendor credits or overpayments should we offset before disbursing fresh cash? Earlier evidence requirement: No credit memo, overpayment, unapplied balance, or offset event/node/edge/field exists in finance; the pack defines only VendorInvoice and BILLED_AGAINST.
- **FIN-AP-12b** · Disbursement approver audit
  - Who approved this disbursement before the money was released? Earlier evidence requirement: Payment approval records linked to settled disbursements
- **FIN-AP-13a** · Unauthorized payment authority check
  - Did the person approving this payment have authority for that amount on that date? Earlier evidence requirement: Payment records compared against required approval-policy thresholds
- **FIN-AP-13b** · Split-payment threshold evasion check
  - Were related payments divided into smaller amounts below the approval threshold? Earlier evidence requirement: Multi-payment aggregation by vendor, time window, and amount vs threshold

#### Expense reimbursement

**Expense reimbursement** — expense report ↔ employee, receipt, policy rule, manager, cost centre. 

Candidate accountable role: AP lead

Single-task capability; further task discrimination is untested.

- **TASK-F1.3.3** · approve an over-limit expense
  - approve an over-limit expense [policy limit, receipt, justification, approver authority]. Now: the current policy. As-of: the policy in effect on the spend date. Proposed records: expense report ↔ employee, receipt, policy rule, manager, cost centre.

#### Payables ledger and aging

**Payables ledger and aging** — Vendor bill and due date → outstanding payable → settlement history and aging snapshot 

Candidate accountable role: Accounts payable lead

- **FIN-AP-01** · Invoice status & routing lookup
  - Where is this vendor's invoice right now, what is blocking it, and when will it pay? Earlier evidence requirement: No event, field, or edge in finance models invoice workflow state, blockers, or scheduled payment date; only partial existing symbols are finance.vendorinvoice.recorded (VendorInvoice.invoice_id, supplier, settled_on, currency, amount_decimal) and finance.billed_against.recorded (BILLED_AGAINST -> procure:PurchaseOrder, intent invoice_order).
- **FIN-AP-12a** · Point-in-time AP aging reconstruction
  - How much did we owe this vendor at the end of March, by aging bucket? Earlier evidence requirement: As-of-date AP subledger snapshot and open balances per vendor
- **FIN-AP-14** · Current open payables & aging view
  - What do we owe vendor X today, which invoices are open, and which are past due? Earlier evidence requirement: open AP invoice subledger unpaid balances and due dates vendor and cost-center attributes received-date aging rule (unresolved)
- **TASK-C02** · Which bills were outstanding at period close?
  - Which bills were outstanding at period close? Proposed records: Vendor bill and due date → outstanding payable → settlement history and aging snapshot

### Planning and Metrics

**Included work:** Budget and headcount plan (shared with HR), Variance analysis, Recurring-revenue metrics (shared with Sales)

**Accountable roles and proposed sources:**
- Role/system: FP&A; planning tool fed by ERP, CRM and HR system. Lifecycle: budget → forecast → actuals → variance → reforecast.

**Adjacent ownership boundary:** Owns financial recognition and settlement. Sales supplies accepted commercial terms; Procurement supplies orders and receipts; HR supplies approved pay inputs.

#### Budget and headcount plan (shared with HR)

**Budget and headcount plan (shared with HR)** — budget line ↔ cost centre, position, plan version, owner. 

Candidate accountable role: FP&A

- **TASK-F1.4.1** · check whether a requisition is funded
  - check whether a requisition is funded [position, budget version, committed spend]. Now: the latest reforecast. As-of: the originally approved budget version. Proposed records: budget line ↔ cost centre, position, plan version, owner.
- **HR-EMP-02b** · Cost-center budget authority lookup
  - Who can authorize spending against this cost center? Earlier evidence requirement: Authoritative cost-center owner and budget-signoff registry

#### Variance analysis

**Variance analysis** — actual ↔ budget line, driver, commentary. 

Candidate accountable role: FP&A

- **TASK-F1.4.2** · explain a cloud-cost overrun
  - explain a cloud-cost overrun [actuals, budget, usage driver, owning team]. Now: month-to-date actuals. As-of: closed-period actuals against the plan version of that period. Proposed records: actual ↔ budget line, driver, commentary.
- **TASK-N1.3.2** · Run monthly budget-vs-actual variance review with department heads
  - Run monthly budget-vs-actual variance review with department heads (*Facts:* approved budget version, open reqs, vendor accruals, cloud COGS vs R&D split; *Current vs PIT:* Current=remaining unspent forecast capacity; PIT=approved annual operating plan baseline vs point-in-time Q2 reforecast). Proposed records: `CostCenter -> BudgetVersion -> HeadcountPlan/CloudBill -> ActualGLSpend`.

#### Recurring-revenue metrics (shared with Sales)

**Recurring-revenue metrics (shared with Sales)** — subscription ↔ customer, contract, movement type (new, expansion, contraction, churn). 

Candidate accountable role: FP&A

- **TASK-F1.4.3** · produce a quarter-end recurring-revenue bridge
  - produce a quarter-end recurring-revenue bridge [opening balance, movements, effective dates]. Now: active subscriptions today. As-of: subscriptions active on the snapshot date, unaffected by later backdated changes. Proposed records: subscription ↔ customer, contract, movement type (new, expansion, contraction, churn).
- **TASK-N1.3.1** · Publish monthly ARR waterfall and net retention cohorts
  - Publish monthly ARR waterfall and net retention cohorts (*Facts:* contracted recurring value, effective start/churn dates, FX normalization, exclusion rules; *Current vs PIT:* Current=live run-rate ARR today; PIT=locked end-of-quarter ARR waterfall reflecting only bookings/churn known as of quarter close). Proposed records: `Account -> SubscriptionSnapshot -> ARRMovement(New/Expansion/Contraction/Churn) -> Cohort`.

### Treasury, Tax and Audit

**Included work:** Cash positioning, Indirect tax determination, Audit evidence, Statutory tax filing

**Accountable roles and proposed sources:**
- Role/system: Treasurer or tax lead; bank portals, tax engine, control repository. Lifecycle: position → file or attest → evidence → remediate.
- Role / Source System: Director of FP&A & Treasury Lead / Planning Platform + ERP + Banking Portal | Lifecycle: Budgeted -> Forecasted -> Actualized -> Variance Analyzed -> Re-Allocated

**Adjacent ownership boundary:** Owns financial recognition and settlement. Sales supplies accepted commercial terms; Procurement supplies orders and receipts; HR supplies approved pay inputs.

#### Cash positioning

**Cash positioning** — bank account ↔ balance, forecast inflow and outflow, entity. 

Candidate accountable role: Treasurer or tax lead

- **TASK-F1.5.1** · confirm cover for payroll
  - confirm cover for payroll [balances, payroll amount, expected receipts]. Now: today's balances. As-of: the cash position on a reporting date. Proposed records: bank account ↔ balance, forecast inflow and outflow, entity.
- **TASK-N1.3.3** · Model 13-week cash flow and respond to sudden bank/FX shock
  - Model 13-week cash flow and respond to sudden bank/FX shock (*Facts:* cash balances, committed vendor payouts, AR collection curve, statutory tax liabilities; *Current vs PIT:* Current=live available liquidity across accounts; PIT=historical cash balance and spot FX rates on settlement or tax-filing cutoff date). Proposed records: `BankAccount -> CashForecast -> FXRate -> TaxReturn -> Entity`.

#### Indirect tax determination

**Indirect tax determination** — invoice line ↔ jurisdiction, customer tax status, rate, exemption certificate. 

Candidate accountable role: Treasurer or tax lead

Single-task capability; further task discrimination is untested.

- **TASK-F1.5.2** · validate a customer's exemption
  - validate a customer's exemption [certificate, validity dates, jurisdiction]. Now: the current rate and status. As-of: the rate and exemption valid on the invoice date. Proposed records: invoice line ↔ jurisdiction, customer tax status, rate, exemption certificate.

#### Audit evidence

**Audit evidence** — control ↔ evidence, period, performer, exception. 

Candidate accountable role: Treasurer or tax lead

- **TASK-F1.5.3** · supply evidence of a quarterly access review of the ERP
  - supply evidence of a quarterly access review of the ERP [reviewer, user list at review date, decisions]. Now: the current control design. As-of: evidence that the control operated in the audited period. Proposed records: control ↔ evidence, period, performer, exception.
- **TASK-N1.2.3** · Fulfill auditor PBC sample proving revenue/expense cutoff
  - Fulfill auditor PBC sample proving revenue/expense cutoff (*Facts:* immutable posting timestamps, preparer/approver identities, source document hash; *Current vs PIT:* Current=latest amended record state; PIT=exact record attributes, approver authority, and FX rate on the transaction posting date). Proposed records: `FinancialStatementLine -> GLJournal -> SourceDoc(PO/Invoice/Contract) -> ApprovalLog`.

#### Statutory tax filing

**Statutory tax filing** — Tax entity → jurisdiction → return period → liability → filing and acknowledgement 

Candidate accountable role: Tax lead

Single-task capability; further task discrimination is untested.

- **TASK-C03** · Which entity filings lack an acknowledgement for this tax period?
  - Which entity filings lack an acknowledgement for this tax period? Proposed records: Tax entity → jurisdiction → return period → liability → filing and acknowledgement
