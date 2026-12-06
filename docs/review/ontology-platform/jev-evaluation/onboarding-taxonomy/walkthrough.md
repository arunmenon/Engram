# Task-by-task operator walkthrough

Read a question, then check which source would establish the answer and what can mislead you. All whole-job and owner approvals remain open. A linked route is evidence for a narrower step.

## finance

### C1. Invoice Intake, Coding & Lookup

**FIN-AP-12a · Point-in-time AP aging reconstruction**

> How much did we owe this vendor at the end of March, by aging bucket?

Required evidence — As-of-date AP subledger snapshot and open balances per vendor

Misleading evidence — Current settled_on as an as-of balance.

Pack coverage — VendorInvoice has one amount and settlement date. Historical balances need dated postings, due dates, allocations and reversals.

**FIN-AP-14 · Current open payables & aging view**

> What do we owe vendor X today, which invoices are open, and which are past due?

Required evidence — open AP invoice subledger unpaid balances and due dates vendor and cost-center attributes received-date aging rule (unresolved)

Misleading evidence — A missing settled_on value alone as proof an invoice is overdue.

Pack coverage — Missing due date, open balance and applied payments across a verified vendor population.

### C3. Payment Execution, Credits & Fraud Control

**FIN-AP-12b · Disbursement approver audit**

> Who approved this disbursement before the money was released?

Required evidence — Payment approval records linked to settled disbursements

Misleading evidence — Order approver as payment authorizer.

Pack coverage — No payment-disbursement approval record or linkage. Procurement Approval describes orders.

**FIN-AP-13a · Unauthorized payment authority check**

> Did the person approving this payment have authority for that amount on that date?

Required evidence — Payment records compared against required approval-policy thresholds

Misleading evidence — Invoice amount as authorization.

Pack coverage — Requires payment authority, policy versions and approval amount.

**FIN-AP-13b · Split-payment threshold evasion check**

> Were related payments divided into smaller amounts below the approval threshold?

Required evidence — Multi-payment aggregation by vendor, time window, and amount vs threshold

Misleading evidence — Two similar invoices as proof of evasion.

Pack coverage — Requires complete disbursements, vendor identities and applicable thresholds.

### C4. Period Close & Accruals

**FIN-AP-11 · Unbilled period-end accrual estimation**

> Which services were consumed this month under active POs or recurring contracts where no invoice arrived yet?

Required evidence — No service-consumption/receipt, active PO status/balance, recurring contract, or unbilled-accrual event/node/plugin exists in finance or procure; existing symbols are limited to procure.purchaseorder.recorded (PurchaseOrder.po_id, supplier, issued_on) and finance.billed_against.recorded (BILLED_AGAINST: VendorInvoice -> procure:PurchaseOrder).

Misleading evidence — procure:PurchaseOrder.issued_on alone or absence of an observed finance:BILLED_AGAINST edge as proof of active PO status, recurring contract obligation, or consumed unbilled services.

Pack coverage — Primary question is unsupported across finance and handoff pack procure: missing writers for recurring contracts, PO active status/amounts, and service consumption/receipts; BILLED_AGAINST is outbound from VendorInvoice with no inbound PO-to-invoice missing_links plugin or period-scoped accrual query.

**FIN-AP-12c · Post-close AP changes audit**

> Which adjustments changed March payables after we closed the books?

Required evidence — Audit log of AP ledger edits/reversals recorded after period close

Misleading evidence — Event arrival time as accounting close.

Pack coverage — No AP close marker or adjustment ledger tied to accounting period.

### Invoice Intake, Coding & Lookup

**FIN-AP-01 · Invoice status & routing lookup**

> Where is this vendor's invoice right now, what is blocking it, and when will it pay?

Required evidence — No event, field, or edge in finance models invoice workflow state, blockers, or scheduled payment date; only partial existing symbols are finance.vendorinvoice.recorded (VendorInvoice.invoice_id, supplier, settled_on, currency, amount_decimal) and finance.billed_against.recorded (BILLED_AGAINST -> procure:PurchaseOrder, intent invoice_order).

Misleading evidence — finance:VendorInvoice.settled_on as current routing status, blocker, or future payment date; finance:BILLED_AGAINST or invoice_order as approval/payment status; pdlc:WorkItem or support:SupportTicket lifecycle states.

Pack coverage — Primary question is largely unsupported: finance lacks lifecycle states, exception/hold blockers, assignee/routing, scheduled payment date, and received-date definition (domain ambiguity); seed_types only index VendorInvoice by INV-\d+ so alt-starts by vendor, bank ref, or cost center are unsupported, and BILLED_AGAINST is outbound from VendorInvoice to procure:PurchaseOrder with no inbound PO-to-invoice intent.

**FIN-AP-02 · GL & cost-center coding verification**

> Is this bill coded to the right expense account, department, and service period before approval?

Required evidence — No event, node, edge, or field in finance or hr records GL/expense accounts, cost centers, departments, service periods, or invoice pre-approval states; existing symbols finance.vendorinvoice.recorded (VendorInvoice) and hr.employment.recorded (Employee.employee_id, employment_status, effective_on) omit all coding and org fields.

Misleading evidence — finance:VendorInvoice.supplier, currency, amount_decimal, or settled_on; procure:PurchaseOrder.issued_on; hr:Employee.employment_status or effective_on as department/cost-center proof.

Pack coverage — Primary question is completely unsupported across finance and handoff pack hr: missing writers and fields for chart-of-accounts/GL expense account, cost center, department hierarchy, service period, and pre-approval invoice workflow; no Finance GL pack exists in the supplied schemas.

**FIN-AP-03 · Duplicate & resubmitted bill check**

> Have we already received, scheduled, or paid this bill under a slightly different invoice number or vendor alias?

Required evidence — No event, edge, field, or plugin in finance supports vendor alias resolution, duplicate/fuzzy invoice matching, or received/scheduled payment states; finance.vendorinvoice.recorded only upserts VendorInvoice keyed strictly by invoice_id with supplier, settled_on, currency, and amount_decimal.

Misleading evidence — Exact finance:VendorInvoice.invoice_id non-match or supplier string inequality as proof of non-duplication; missing VendorInvoice.settled_on as proof an invoice was not received or scheduled; pdlc SAME_AS (scoped only to WorkItem and Component).

Pack coverage — Primary question is unsupported: missing vendor master/alias equivalence, missing received-date and payment-schedule writers, no text_fields/embed_fields on VendorInvoice, and no duplicate-detection or cross-invoice aggregation plugin in finance.

### Matching, Verification & Exception Resolution

**FIN-AP-04 · 3-way match (PO / receipt / invoice)**

> Do billed prices, quantities, and tax match the approved PO and confirmed receipt within tolerance?

Required evidence — No event, node, edge, or field in finance or procure models line-item prices, quantities, tax, PO amounts, goods/service receipts, or variance tolerances; only partial existing linkage is finance.billed_against.recorded (BILLED_AGAINST -> procure:PurchaseOrder, intent invoice_order), procure.purchaseorder.recorded (PurchaseOrder.po_id, supplier, issued_on), and procure.approval.recorded (Approval.approval_id, po_id, approved_on; APPROVED_BY -> hr:Employee, intent approval).

Misleading evidence — finance:BILLED_AGAINST plus finance:VendorInvoice.amount_decimal, procure:PurchaseOrder, and procure:Approval as proof of 3-way match or tolerance compliance.

Pack coverage — Primary question is unsupported beyond basic invoice-to-PO linkage and PO approval lookup: handoff pack procure lacks PO amounts/line items/quantities/tax and any goods/service receipt writer; procure:Approval links to PurchaseOrder only via string property po_id rather than a graph edge; variance tolerance thresholds and receipt-chasing ownership are also unresolved domain-owner questions.

**FIN-AP-05 · Non-PO & orphan invoice triage**

> Which bills arrived without a valid PO or internal owner, and who can authorize or reject them?

Required evidence — No missing-link plugin, PO validity field, internal owner edge, or authorization/rejection workflow exists in finance, procure, or hr; finance only declares finance.vendorinvoice.recorded (VendorInvoice) and finance.billed_against.recorded (BILLED_AGAINST -> procure:PurchaseOrder).

Misleading evidence — finance:invoice_order (outbound BILLED_AGAINST traversal) as a set-difference orphan detector; procure:Approval or hr:Employee.employment_status as invoice authorization authority; assuming pdlc completeness (plugin: missing_links) applies to finance.

Pack coverage — Primary question is unsupported: finance has no missing_links completeness plugin to enumerate VendorInvoice nodes without BILLED_AGAINST, no writer for PO validity/open balance, no internal owner/requestor relation, and no role/spending-limit hierarchy in procure or hr to identify who may authorize or reject non-PO bills.

**FIN-AP-06 · Vendor billing dispute & short-pay tracking**

> Which invoices are held in dispute, what amount is contested, and what evidence are we waiting on?

Required evidence — No dispute state, contested/short-pay amount, or pending-evidence event/node/field exists in finance; finance.vendorinvoice.recorded only writes invoice_id, supplier, settled_on, currency, and amount_decimal.

Misleading evidence — Null/absent finance:VendorInvoice.settled_on as dispute hold; support:SupportTicket (support.supportticket.recorded) or incops:R01Incident as AP vendor billing disputes.

Pack coverage — Primary question is completely unsupported: missing writers, lifecycle states, and schema fields for disputed invoices, short-pay/contested amounts, partial payments, and awaited vendor/internal evidence, plus no list/filter retrieval intent.

### Payment Execution, Credits & Fraud Control

**FIN-AP-07 · Payment-run prioritization & cash timing**

> Which approved invoices must enter this week's payment batch to avoid late fees or capture early-pay discounts?

Required evidence — No invoice approval, due date, payment terms, late-fee rule, early-pay discount term, or payment batch event/node/field exists in finance; finance.vendorinvoice.recorded only captures invoice_id, supplier, settled_on, currency, and amount_decimal.

Misleading evidence — finance:VendorInvoice.settled_on or procure:PurchaseOrder.issued_on as due/discount dates; procure:Approval (procure.approval.recorded, PO approval) as invoice payment approval.

Pack coverage — Primary question is completely unsupported: missing writers for invoice-level approval, due dates, payment/discount/late-fee terms, and payment-run batches, plus no time-window filtering or prioritization query capability in finance.

**FIN-AP-08 · Payment return & remittance tracing**

> A vendor says funds never arrived—was payment released, bounced, or routed to stale bank details?

Required evidence — No payment disbursement, bank return/bounce, remittance reference, or vendor bank-detail event/node/field exists in finance; only finance.vendorinvoice.recorded exposes optional VendorInvoice.settled_on.

Misleading evidence — finance:VendorInvoice.settled_on as proof of payment release vs bank return or bank-account accuracy; support:SupportTicket as bank remittance trace.

Pack coverage — Primary question is completely unsupported: missing payment/remittance execution and bank-return writers, missing vendor bank-detail history, and no seed pattern for bank reference or vendor non-receipt inquiry (VendorInvoice seeds only on INV-\d+).

**FIN-AP-09 · Unapplied credit memos & overpayments**

> What open vendor credits or overpayments should we offset before disbursing fresh cash?

Required evidence — No credit memo, overpayment, unapplied balance, or offset event/node/edge/field exists in finance; the pack defines only VendorInvoice and BILLED_AGAINST.

Misleading evidence — finance:VendorInvoice.amount_decimal (e.g., inferring negative values) or settled_on as credit-memo/overpayment ledger proof.

Pack coverage — Primary question is completely unsupported: missing credit-memo and payment-overpayment writers, open-balance tracking, offset linkage to invoices/disbursements, and vendor-level retrieval seed/intent.

**FIN-AP-10 · Vendor bank-detail change verification**

> Was this vendor's remittance-account change verified out-of-band before releasing funds?

Required evidence — No vendor master, bank-account change, out-of-band verification, or payment-release gating event/node/edge exists in finance, procure, or security; security only models security.accessgrant.recorded (AccessGrant.grant_id, resource, granted_on, revoked_on) and security.granted_to.recorded (GRANTED_TO -> hr:Employee, intent access_holder).

Misleading evidence — security:AccessGrant, security:GRANTED_TO, or access_holder (employee resource access) as vendor bank-change verification; procure:Approval (PO approval) or finance:VendorInvoice.settled_on as pre-release verification.

Pack coverage — Primary question is completely unsupported across finance and handoff packs procure/security: missing vendor remittance-account change writers, out-of-band verification timestamps/attesters, and payment release timestamps to verify temporal order, plus unresolved domain-owner ambiguity over whether AP, Treasury, or Procurement owns verification.

## hr

### C1. Worker Lookup & Current Org State

**HR-EMP-11 · Point-in-time employment & org reconstruction**

> Who was employed in team X and reporting to manager Y on date D (e.g., during an audit or incident window)?

Required evidence — Absent in hr: hr.employment.recorded upserts hr:Employee(employee_id,employment_status,effective_on) in place with no team membership, no manager reporting edge, no valid_from/valid_to history, and no point-in-time query.

Misleading evidence — pdlc:Team or pdlc:OWNED_BY (engineering component/work-item ownership, not HR employee membership); current overwritten hr:Employee.employment_status/effective_on as historical state on date D; incops:R01Incident as HR org evidence.

Pack coverage — Unsupported: missing HR team membership and manager edges, missing effective-dated temporal intervals/versioned employment history (upsert overwrites prior state), missing team/manager seed types, and missing point-in-time/as-of retrieval capability.

**HR-EMP-14 · Current headcount & roster by org dimension**

> How many active workers are in Engineering today, by legal entity and worker type, and who are they?

Required evidence — active worker records department, legal entity, and location attributes worker type classification (contractor system of record unresolved)

Misleading evidence — One Employee record or a partial search as department-wide headcount.

Pack coverage — No legal entity, department or worker type; complete authorized roster not established.

### C2. Joiner, Mover & Leaver (JML) Transitions

**HR-EMP-12 · Audit late entries against HR effective dates**

> Which HR changes were entered after their effective dates?

Required evidence — Absent across hr and downstream packs: hr.employment.recorded only projects hr:Employee(employee_id,employment_status,effective_on) via overwriting upsert without projecting entry/recorded timestamp, without transfer events, and without a drift or downstream-lag audit query.

Misleading evidence — hr:Employee.effective_on alone as entry-time or transfer evidence; security:AccessGrant.revoked_on or procure:Approval.approved_on treated as a general downstream-system lag audit without HR entry timestamps, transfer events, or cohort comparison.

Pack coverage — Unsupported: hr collapses lifecycle updates into one overwriting hr.employment.recorded upsert, does not project event entry timestamp onto Employee, lacks transfer events and historical versions, lacks a recorded-after-effective-date drift plugin, and lacks downstream system sync-lag modeling across packs.

**HR-EMP-13 · Rehire & contractor-to-FTE identity linkage**

> Is this incoming FTE a former employee or converted contractor, and are prior and current records cleanly linked?

Required evidence — Absent in hr: hr:Employee only has key employee_id and properties employment_status and effective_on; hr does not declare worker type, rehire/conversion events, person-identity matching fields, or extends_core_edges SAME_AS for Employee.

Misleading evidence — pdlc extends_core_edges SAME_AS (restricted to WorkItem and Component, not hr:Employee); hr:Employee(employee_id) reuse assumed without identity-linkage schema.

Pack coverage — Unsupported (plus domain ambiguity): unresolved whether contractor-to-FTE conversion preserves or replaces employee_id, and hr lacks worker type, rehire/conversion events, prior-history preservation, person-level identity keys, and an Employee SAME_AS/lineage edge and writer.

### Joiner, Mover & Leaver (JML) Transitions

**HR-EMP-04 · Upcoming start-date & onboarding readiness**

> Which pre-hires start in the next 14 days, and are role, manager, entity, and start date finalized for provisioning?

Required evidence — Absent in hr and security: hr.employment.recorded only projects hr:Employee(employee_id,employment_status,effective_on) with no pre-hire state, role, manager, legal entity, readiness flags, or date-window query; security only projects AccessGrant->GRANTED_TO->hr:Employee.

Misleading evidence — hr:Employee.effective_on assumed to be a finalized future start date; security.accessgrant.recorded or security:AccessGrant.granted_on as pre-hire provisioning readiness.

Pack coverage — Unsupported (and unmodeled handoff to security): missing pre-hire lifecycle state, role, manager, legal entity, provisioning-readiness flags, 14-day future time-window scan, and any HR-to-Security provisioning trigger/writer.

**HR-EMP-05 · Role, team, or classification transfer tracking**

> Who changed department, role, or worker type recently so access and cost allocations can be updated?

Required evidence — Absent across hr, security, finance: hr.employment.recorded only upserts hr:Employee(employee_id,employment_status,effective_on) with no department, role, worker type, or transfer event; finance has no employee cost-allocation schema.

Misleading evidence — hr.employment.recorded as transfer history; security intent access_holder (AccessGrant->GRANTED_TO->hr:Employee seeded by GRT-\d+) as recent-mover detection; finance:VendorInvoice or intent invoice_order as employee cost allocation.

Pack coverage — Unsupported (and unmodeled handoff to security/finance): missing department, role, worker type, transfer event/writer, time-windowed change scan, Employee-seeded reverse traversal into security:AccessGrant, and employee cost-allocation types in finance.

**HR-EMP-06 · Separation effective-time & urgency handoff**

> What is the exact termination effective timestamp (and involuntary urgency) for worker X so access revocation aligns?

Required evidence — Partial only: hr.employment.recorded projects hr:Employee(employee_id,employment_status,effective_on), and security projects AccessGrant(grant_id,resource,granted_on,revoked_on)->GRANTED_TO->hr:Employee via security.accessgrant.recorded and security.granted_to.recorded; exact timestamp/timezone and involuntary urgency are absent.

Misleading evidence — hr:Employee.effective_on treated as an exact timezone-qualified access-cutoff timestamp or urgency signal; security intent access_holder treated as Employee-seeded revocation lookup without reverse traversal.

Pack coverage — Partially unsupported (and blocked hr->security handoff): effective_on is an untyped date-style string with unresolved time-zone/cutoff semantics (last working day vs payroll end vs access cutoff), involuntary urgency/termination cause is missing and access-restricted (no urgent pre-batch signal), hr has no retrieval intent, and security:GRANTED_TO is directed AccessGrant->hr:Employee seeded only by AccessGrant(GRT-\d+).

**HR-EMP-07 · No-show, rescinded offer, or start-date slip**

> A pre-hire's start date moved or offer was rescinded after provisioning kicked off—has HR updated the record to halt/reverse downstream actions?

Required evidence — Absent in hr and security: hr.employment.recorded overwrites hr:Employee(employment_status,effective_on) in place with no pre-hire/rescinded/no-show lifecycle, start-date revision history, or downstream halt/reversal event.

Misleading evidence — hr:Employee.effective_on overwrite as proof of start-date slip or offer rescission; security:AccessGrant.revoked_on without an HR rescission/halt trigger or pre-hire provisioning workflow.

Pack coverage — Unsupported: missing pre-hire and rescinded/no-show states, missing start-date change history (upsert overwrites prior effective_on), missing provisioning-kickoff and downstream halt/reversal event writers, and no hr retrieval intent.

### Non-Standard Workers, Leave & Compliance

**HR-EMP-08 · Contingent/contractor engagement-end tracking**

> Which contractors or agency workers hit their contract end date this month without a recorded extension?

Required evidence — Absent across hr, procure, security: hr only projects hr:Employee(employee_id,employment_status,effective_on); procure only projects PurchaseOrder(po_id,supplier,issued_on) and Approval->APPROVED_BY->hr:Employee; no contractor type, contract end date, or extension exists.

Misleading evidence — hr:Employee.effective_on as contract end date; procure:PurchaseOrder.issued_on or procure:Approval as contingent-worker contract or extension record; security:AccessGrant.revoked_on as contract end date.

Pack coverage — Unsupported (plus domain ambiguity and unmodeled handoff to procure/security): authoritative system for contingent/agency workers is unresolved (HRIS vs Procurement vs IT), and no pack models worker type, contract end date, extension events/writers, or monthly missing-extension cohort queries.

**HR-EMP-09a · Leave of absence (LOA) state & return date**

> Is this worker recorded as on leave, and what return date is recorded?

Required evidence — HR LOA status flag and expected return date (excluding medical reason)

Misleading evidence — Medical reason or assumed return date.

Pack coverage — Requires authorized leave status and expected return date. Employee only has employment_status and effective_on.

**HR-EMP-09b · Active approval-delegate lookup**

> Who is covering this person's purchase approvals until they return?

Required evidence — Configured delegation rules in downstream approval workflows

Misleading evidence — Medical reason or line manager as automatic delegate.

Pack coverage — Requires delegated approver, effective interval and authorized scope from the approvals system.

**HR-EMP-10 · Mandatory employment record completeness**

> Which active workers are missing work authorization, signed IP/confidentiality agreements, or mandatory onboarding records?

Required evidence — Absent in hr and all packs: hr.employment.recorded only projects hr:Employee(employee_id,employment_status,effective_on) with no work authorization, IP/confidentiality agreement, onboarding document types/events, or completeness query plugin.

Misleading evidence — pdlc intent completeness (plugin missing_links, scoped only to PDLC engineering artifacts); hr:Employee.employment_status alone as proof of onboarding compliance.

Pack coverage — Unsupported: missing compliance/onboarding document nodes, signing/verification events and writers, active-worker cohort filter, and a set-difference completeness plugin in hr.

### Worker Lookup & Current Org State

**HR-EMP-01 · Current employment status & profile lookup**

> Is this person active, on leave, or terminated, what is their worker type, and who is their manager?

Required evidence — Partial only: hr.employment.recorded upserts hr:Employee(employee_id,employment_status,effective_on) with key_patterns EMP-[0-9]+; no worker type, manager, alt-start fields, or hr retrieval intents exist.

Misleading evidence — hr:Employee.employment_status alone treated as full job support; pdlc:Team or pdlc:OWNED_BY as HR manager/org hierarchy; procure:APPROVED_BY or security:GRANTED_TO as worker profile or manager data.

Pack coverage — Partially unsupported: only employment_status for an exact employee_id (EMP-[0-9]+) is projected. Missing worker type, manager/reporting edge, alt-start lookup keys (name, email, manager, Slack handle), hr retrieval intent, and constrained status semantics for whether LOA stays Active or shifts to suspended.

**HR-EMP-02a · Manager reporting-tree lookup**

> Who does this employee currently report to?

Required evidence — Current HR manager-to-direct/indirect report hierarchy

Misleading evidence — Approval recipient as the worker's manager.

Pack coverage — Employee.employee_id identifies the worker. No manager edge or reporting hierarchy is declared.

**HR-EMP-02b · Cost-center budget authority lookup**

> Who can authorize spending against this cost center?

Required evidence — Authoritative cost-center owner and budget-signoff registry

Misleading evidence — Manager title as budget approval power.

Pack coverage — Requires Finance budget policy plus ownership of cost centers; HR has no budget authority source.

**HR-EMP-03 · Managerless or unallocated worker check**

> Which active workers have a departed, on-leave, or missing manager or invalid cost center?

Required evidence — Absent in hr: hr.employment.recorded only upserts hr:Employee(employee_id,employment_status,effective_on); no manager relationship, cost-center field/catalog, status enum, or exception/completeness query plugin exists.

Misleading evidence — pdlc intent completeness (plugin missing_links, scoped only to PDLC VERIFIES/IMPLEMENTS/REVIEWS/REFINES); pdlc:OWNED_BY.

Pack coverage — Unsupported: missing manager edge/field, missing cost-center attribute and validity reference, unconstrained employment_status string (no active/on-leave/departed enum), and no cohort scan or exception plugin in hr.

## incops

### C1. Detection, Declaration & Active Command

**INC-OPS-10 · Exact incident timeline & impact audit**

> What happened minute-by-minute in INC-X—detection, declaration, mitigation, and exact customer-impact window?

Required evidence — incops.incident.opened/updated/resolved -> incops:R01Incident(scope,incident_key,status,message,root_cause_note,resolution_summary,update_seq); pdlc.incident.detected/resolved -> pdlc:Incident(incident_id,lifecycle:detected|resolved); declared pdlc.incident.reported (no projection) and lifecycle state mitigated (no writer)

Misleading evidence — incops:R01Incident.message/update_seq as a minute-by-minute history (incops.incident.updated overwrites fields in-place on a single node); incops:deployment_history as an incident timeline intent; pdlc.incident.reported as projected (no projection rule)

Pack coverage — Partially unsupported: INC-X matches R01Incident key_pattern INC-\d+ but requires composite key (scope, incident_key); incops.incident.updated overwrites status/message/root_cause_note/update_seq in-place with no per-update timeline nodes, stored timestamps, or timeline-replay intent/plugin; no detection-vs-declaration split, no mitigation writer in incops or pdlc, no customer-impact window, and no SAME_AS link between R01Incident and pdlc:Incident; domain-owner questions unresolved on pre-alert detection timestamps and security command-transfer timeline continuity.

**INC-OPS-13 · On-call & service-owner lookup**

> Who is on call for the billing API right now, and who is the escalation contact?

Required evidence — active on-call rota/schedule service-to-team ownership mapping escalation policy contacts

Misleading evidence — The responder on a past incident as current on-call contact.

Pack coverage — No authoritative on-call assignment, rotation interval or escalation contact.

### C3. Postmortems & Action-Item Accountability

**INC-OPS-11 · Repeat-incident & systemic-cause trend**

> Which services, failure modes, or unfinished action items caused repeat incidents over the last two quarters?

Required evidence — incops:R01Incident(service,confirmed_root_cause,root_cause_note); pdlc.incident.detected -> pdlc:Incident -[AFFECTS]-> pdlc:Component(catalog_name); declared pdlc:ATTRIBUTED_TO (Incident->Change|WorkItem, no writer) & pdlc:LEARNED_FROM (Lesson->Incident|Change, no writer); pdlc:WorkItem(lifecycle)

Misleading evidence — pdlc:ATTRIBUTED_TO, pdlc:LEARNED_FROM, or core_intent_weights.why as populated causality (no projection or extraction writers); incops:R01Incident.confirmed_root_cause as a structured failure-mode taxonomy or recurrence link; pdlc:WorkItem status as linked to repeat incident causation

Pack coverage — Partially unsupported: handoff across incops and pdlc lacks a structured failure-mode taxonomy, lacks any repeat-incident/recurrence edge or unfinished-action-item causality link, lacks projection writers for pdlc:ATTRIBUTED_TO and pdlc:LEARNED_FROM (direction Lesson->Incident), lacks timestamps on R01Incident and any two-quarter aggregation/trend query plugin, and leaves incops:R01Incident unlinked to pdlc:Incident and pdlc:Component.

**INC-OPS-12 · Change-triggered vs external outage split**

> What share of recent incidents were caused by our own releases/config changes vs third-party dependencies?

Required evidence — incops.associated_deployment.recorded -> incops:R01Incident -[ASSOCIATED_DEPLOYMENT]-> pdlc:Deployment (incops:deployment_history) & incops:R01Incident.confirmed_root_cause; pdlc.incident.detected -> pdlc:Incident -[OCCURRED_ON]-> pdlc:Deployment; pdlc.service.deployed -> pdlc:Deployment -[DEPLOYS]-> pdlc:Change; pdlc.release.published -> pdlc:Release -[INCLUDES]-> pdlc:Change; declared pdlc:ATTRIBUTED_TO (no writer)

Misleading evidence — incops:ASSOCIATED_DEPLOYMENT or pdlc:OCCURRED_ON as causal proof of release-triggered incidents (records co-occurrence/association, not confirmed cause); pdlc:Component/DEPENDS_ON as third-party dependency outages (no external-vendor kind and DEPENDS_ON has no projection writer); incops:deployment_history as a portfolio share/ratio query

Pack coverage — Partially unsupported: handoff to pdlc only associates incidents with deployments/code changes (DEPLOYS->Release and ATTRIBUTED_TO have no projection writers); no config-change entity/event, no third-party/vendor dependency outage classification in any pack, no timestamp on R01Incident for defining recent, and no ratio/aggregation query plugin; ambiguity unresolved on whether third-party outages count in internal reliability metrics.

### Detection, Declaration & Active Command

**INC-OPS-01 · Active incident state & blast-radius view**

> What production incidents are active, who is IC, what customer capabilities are degraded, and what is the mitigation plan?

Required evidence — incops.incident.opened/updated/resolved -> incops:R01Incident(status,service,region,severity,summary,message); pdlc.incident.detected/resolved -> pdlc:Incident(lifecycle:detected|resolved,AFFECTS->pdlc:Component); declared pdlc:OWNED_BY & pdlc:DEPENDS_ON

Misleading evidence — incops:R01Incident.summary/message as structured mitigation plan or degraded capabilities; incops.incident.opened as setting status; pdlc:OWNED_BY as Incident Commander or populated (no writer); pdlc:DEPENDS_ON (no writer); support:SupportTicket.account as degraded capability; equating incops:R01Incident with pdlc:Incident (no SAME_AS)

Pack coverage — Partially unsupported: primary question asks for all active incidents (unseeded set query; R01Incident requires composite key scope+incident_key, has no lifecycle or active-list intent, and opened/resolved do not write status); no IC/commander field or edge (pdlc:OWNED_BY has no projection writer); no customer capability degradation model (pdlc:DEPENDS_ON has no writer); no mitigation plan field/node; pdlc:Incident mitigated state has no writer and is unlinked to R01Incident; alert alt-start absent.

**INC-OPS-02 · Recent-change correlation**

> What deploys, feature-flag flips, or config/infra changes hit service X in the 24 hours before symptoms began?

Required evidence — pdlc.service.deployed -> pdlc:Deployment(environment,artifact_id,started_at) -[DEPLOYED_TO]-> pdlc:Component(catalog_name) and -[DEPLOYS]-> pdlc:Change(repo,number); incops.associated_deployment.recorded -> incops:R01Incident -[ASSOCIATED_DEPLOYMENT]-> pdlc:Deployment (incops:deployment_history); pdlc.incident.detected -> pdlc:Incident -[AFFECTS]-> pdlc:Component and -[OCCURRED_ON]-> pdlc:Deployment

Misleading evidence — pdlc:Change as feature-flag flips or infra/config changes; pdlc.service.upgraded/rolledback as projected (no projection rules); incops:deployment_history from a Component seed (only traverses ASSOCIATED_DEPLOYMENT from R01Incident); pdlc:WorkItem(work_type:production_change) as linked to Component/Deployment (no projection edge)

Pack coverage — Partially unsupported: handoff to pdlc covers deploys/code changes via inbound DEPLOYED_TO (direction Deployment->Component) and DEPLOYS, but feature-flag flips and config/infra changes do not exist in any pack; no symptom-onset timestamp on R01Incident or pdlc:Incident and no 24h time-window filter in pdlc:trace or incops:deployment_history; pdlc.service.upgraded/rolledback lack projection writers; degraded metric alt-start absent.

**INC-OPS-03 · Cross-team paging & comms alignment**

> Are the right service owners engaged, is Support synced on external messaging, and does Security need to join?

Required evidence — declared pdlc:OWNED_BY (Component|Incident -> pdlc:Team|core:Entity, core_intent_weights.who_is); support.escalated_to.recorded -> support:SupportTicket -[ESCALATED_TO]-> incops:R01Incident (support:escalation); security:AccessGrant (no incident/triage link)

Misleading evidence — support:ESCALATED_TO/escalation as external messaging sync (only links customer ticket to R01Incident in direction SupportTicket->R01Incident); pdlc:OWNED_BY/who_is as populated or indicating on-call engagement (no projection writer for Team or OWNED_BY); security:AccessGrant/GRANTED_TO as security-incident join criteria

Pack coverage — Unsupported across handoff packs (pdlc, support, security): no projection writer for pdlc:Team or pdlc:OWNED_BY and no paging/on-call/engagement tracking; incops:R01Incident.service is a plain string unlinked to pdlc:Component; support has no external messaging or comms-sync schema; security has no security-incident indicators, escalation rules, or links to incops/pdlc; domain-owner question unresolved on incident-to-security command transfer.

### Mitigation, Exposure & Silent-Failure Checks

**INC-OPS-04 · Recorded mitigation options and actions taken**

> Which mitigation options were recorded, and which action was taken?

Required evidence — pdlc.release.published -> pdlc:Release(repo,version) -[INCLUDES]-> pdlc:Change; pdlc.service.deployed -> pdlc:Deployment -[DEPLOYS]-> pdlc:Change; pdlc.change.merged -> pdlc:REVERTS; declared pdlc.service.rolledback (no projection); security.accessgrant.recorded & security.granted_to.recorded -> security:AccessGrant(grant_id,resource,granted_on,revoked_on) -[GRANTED_TO]-> hr:Employee

Misleading evidence — security:GRANTED_TO/access_holder as who authorized access (only records the grant holder hr:Employee, not the authorizer); procure:Approval/APPROVED_BY as prod access authorization (procurement PurchaseOrder only); pdlc.service.rolledback as projecting Deployment rolled_back state (no projection rule); pdlc:Deployment -[DEPLOYS]-> pdlc:Release as projected (pdlc.service.deployed only links Change)

Pack coverage — Partially unsupported: handoff to pdlc requires composite Release(repo,version) key and only gives release/change/deploy facts (no prescriptive rollback-vs-flag-vs-hotfix decision logic, no feature-flag schema, no projection writer for pdlc.service.rolledback or DEPLOYS->Release); handoff to security lacks an authorizer/approver field or edge on AccessGrant, lacks any break-glass/emergency prod access classification, and has no link from security:AccessGrant to incops:R01Incident, pdlc:Incident, or pdlc:Release.

**INC-OPS-05a · Unacknowledged critical alert check**

> Which critical alerts are still awaiting acknowledgement?

Required evidence — Alerting/paging records lacking acknowledgment within threshold

Misleading evidence — Incident creation time as alert acknowledgement.

Pack coverage — Requires alert identity, severity, routing deadline and acknowledgement. R01Incident captures declared incidents.

**INC-OPS-05b · Undeclared customer-visible outage check**

> Did monitoring record a customer-visible outage without a corresponding incident declaration?

Required evidence — External APM/error-rate/synthetic telemetry correlated with absence of incident record

Misleading evidence — Missing incident as proof an undeclared outage occurred.

Pack coverage — Needs customer-impact telemetry plus a complete incident-declaration window.

**INC-OPS-06a · Enterprise uptime SLA exposure check**

> Which customers' uptime commitments were breached during this incident?

Required evidence — Incident customer-impact duration compared against contractual uptime SLA

Misleading evidence — Incident status alone as an SLA breach.

Pack coverage — Needs the contract's uptime definition and an independently supported impairment timeline.

**INC-OPS-06b · Incident status-update cadence check**

> Were the promised customer updates sent on schedule?

Required evidence — Timestamps of published status updates vs severity comms cadence policy

Misleading evidence — Internal incident updates as customer notifications.

Pack coverage — Incident updates contain message and update_seq; require actual outbound communications timestamps and cadence policy.

### Postmortems & Action-Item Accountability

**INC-OPS-07 · Postmortem completion & timeliness check**

> Which SEV-1/SEV-2 incidents from the past 30 days still lack a completed, reviewed postmortem?

Required evidence — incops:R01Incident(severity,resolution_summary,confirmed_root_cause); pdlc:Incident(severity,lifecycle:detected|mitigated|resolved|postmortem_done) via pdlc.incident.detected/resolved

Misleading evidence — pdlc:completeness/missing_links plugin as checking missing postmortems (only checks VERIFIES, IMPLEMENTS, REVIEWS, REFINES); incops:R01Incident.resolution_summary or confirmed_root_cause as a completed, reviewed postmortem; pdlc:Review (Change only) or pdlc:DesignApproval (DesignElement only) as postmortem review

Pack coverage — Partially unsupported: pdlc:Incident declares postmortem_done in lifecycle but has no event/projection writer transitioning to postmortem_done and no postmortem document/review entity; incops:R01Incident has no postmortem field, lifecycle, or timestamp for 30-day filtering and is unlinked to pdlc:Incident (no SAME_AS); no severity+time-windowed completeness query; domain-owner questions unresolved on completion SLA and whether third-party outages require postmortems.

**INC-OPS-08 · Postmortem action-item rot check**

> Which high-priority corrective actions are overdue, unassigned, or silently dropped from engineering backlogs?

Required evidence — pdlc.ticket.created/updated/closed -> pdlc:WorkItem(tracker,external_key,title,work_type,resolution,lifecycle:open|in_progress|done|cancelled); declared WorkItem.priority and WorkItem.assignees (no projection writers)

Misleading evidence — pdlc:WorkItem.priority/assignees as populated (omitted from pdlc.ticket.* payload contracts and projection set rules); pdlc:ATTRIBUTED_TO (Incident->WorkItem for causing production_change, no writer) or pdlc:RAISES (Incident->Request, no writer) as postmortem corrective-action links; pdlc:completeness/missing_links plugin for overdue/unassigned backlog items

Pack coverage — Partially unsupported: handoff to pdlc:WorkItem lacks any edge linking incops:R01Incident or pdlc:Incident to postmortem corrective actions; WorkItem.priority and WorkItem.assignees have no projection writers; no due_date/overdue property or silent-drop detector exists (only cancelled transition from Won't Do); ambiguity unresolved on SRE/incops vs Engineering Manager ownership of transferred action items.

**INC-OPS-09 · Near-miss & partial-degradation capture**

> Which near-misses or self-healed degradations narrowly avoided major outage and still need follow-up fixes?

Required evidence — none (no near-miss, self-healed degradation, or follow-up fix tracking schema in any of the 8 packs)

Misleading evidence — incops:R01Incident or pdlc:Incident as near-misses/self-healed degradations (only capture declared/detected incidents); pdlc:Lesson as near-miss tracker (extracted from design/spec/observation prose with no LEARNED_FROM writer and no follow-up fix workflow)

Pack coverage — Unsupported: no near-miss or self-healed degradation entity, event, severity class, or follow-up fix tracking exists in incops, pdlc, or any other pack.

## pdlc

### C1. Requirement Intake & End-to-End Traceability

**SWD-REL-11 · Silent deferral & scope-drop check**

> Which committed items were silently de-scoped or pushed across releases without notifying Sales or Support?

Required evidence — None for scope-drop history or stakeholder notifications; partial schemas only: sales.salescommitment.recorded (SalesCommitment), sales.fulfilled_by_release.recorded (FULFILLED_BY_RELEASE SalesCommitment->pdlc:Release), pdlc.ticket.closed (WorkItem.resolution, lifecycle=cancelled), pdlc.release.published (Release INCLUDES Change)

Misleading evidence — Inferring cross-release deferral from WorkItem.milestone (declared property with no writer), WorkItem lifecycle=cancelled, missing FULFILLED_BY_RELEASE links, or absence of sales:R01Handoff/R01Note entries as proof of unnotified scope drops

Pack coverage — Unsupported: WorkItem.milestone has no event payload field or projection writer and no historical milestone-change log; Release only records published PRs at pdlc.release.published (no planned vs actual release scope); SalesCommitment links only post-hoc to pdlc:Release (not planned WorkItems/Requirements); Requirement.retired has no projection writer; no Sales/Support notification events, edges, or delivery receipts exist in pdlc, sales, or support.

### C2. Delivery Execution & Release Readiness

**SWD-REL-12b · Delivery lead-time bottleneck analysis**

> At which delivery stage did work wait longest across this quarter's releases?

Required evidence — Stage timestamps across dev, review, test, and deploy showing queue delays

Misleading evidence — One long-running change as the system bottleneck.

Pack coverage — Requires joined stage timestamps and full eligible population with consistently measured wait time.

### C3. Change Control, Deployment & Runtime Rollout

**SWD-REL-10 · Point-in-time production state & change audit**

> What exact build, config, and feature-flag state ran for service X on date D, and who authored, reviewed, and deployed each change?

Required evidence — Partial build/reviewer fields only: pdlc.service.deployed (Component(catalog_name), Deployment(environment, artifact_id, started_at), DEPLOYED_TO, DEPLOYS Deployment->Change); pdlc.change.reviewed (Review.reviewer, Review.verdict, REVIEWS Review->Change); no config, feature-flag, Change author, Deployment deployer, or point-in-time query intent in pdlc, security, or incops

Misleading evidence — Inferring Change author or Deployment deployer from Review.reviewer, security:AccessGrant, or pdlc:Component ownership; assuming latest Deployment.started_at<=D reflects active state when pdlc.service.rolledback and pdlc.service.upgraded have no projection writers; treating pdlc.change.committed as populating Review.reviewer or REVIEWS

Pack coverage — Unsupported for primary historical audit: no config or feature-flag state schema in any pack; Change has no author/committer property; Deployment has no deployer/actor property; pdlc.service.rolledback and pdlc.service.upgraded lack projection writers so active build on date D cannot be reconstructed reliably; no point-in-time/as-of-date retrieval intent exists; pdlc.change.committed omits Review.reviewer and REVIEWS edge; security pack lacks code/deploy audit logs.

**SWD-REL-12a · Release hotfix & rollback rework trend**

> How often did releases require a hotfix or rollback last quarter?

Required evidence — Historical release records linked to subsequent hotfixes or rollbacks

Misleading evidence — A later release as proof of rollback.

Pack coverage — Requires reliable release-to-hotfix/rollback identity, selected time interval and denominator.

**SWD-REL-13 · Standard deployment history by service**

> What was deployed to the checkout service in the last 7 days, in which release, and who deployed it?

Required evidence — deployment logs by service release tag/version link deployer identity and timestamp

Misleading evidence — A change author as proof of who deployed it.

Pack coverage — Deployer identity and complete service history must be verified per event.

### Change Control, Deployment & Runtime Rollout

**SWD-REL-06 · Change-control & SoD compliance check**

> Did any production deploy bypass peer review, CI checks, or separation of duties (e.g., author self-approved or pushed directly)?

Required evidence — Partial review/test/deploy links only: pdlc.service.deployed (Deployment, DEPLOYS Deployment->Change); pdlc.change.reviewed (Review.reviewer, Review.verdict, REVIEWS Review->Change); pdlc.testcaserun.finished (TestRun.outcome, TestRun.commit_sha, RAN_AGAINST TestRun->Change); pdlc:completeness (plugin:missing_links, REVIEWS:4); no SoD, author, deployer, CI-gate, or direct-push schema in pdlc or security

Misleading evidence — Inferring separation of duties from Review.reviewer without Change author or Deployment deployer; equating TestRun records with required CI check gates; citing security:AccessGrant (GRANTED_TO hr:Employee) as repo or deployment SoD evidence; treating pdlc.change.committed as direct-push detection

Pack coverage — Unsupported for primary compliance/SoD question: Change has no author/committer/merger property (pdlc.change.created|merged|committed omit author) so author self-approval cannot be detected; Deployment has no deployer/actor property and is not in pdlc.retrieval.seed_types; no branch-protection or direct-push event exists; no CI pipeline/required-check gate schema exists (pdlc.testcaserun.skipped has no writer; TestRun retain_days:30); security pack models only AccessGrant->hr:Employee with no link to pdlc; Deployment.environment has no standardized prod enum; approval/bypass policy is unresolved.

**SWD-REL-07 · Emergency hotfix & post-hoc review tracking**

> Which hotfixes bypassed normal release gates during an incident, and were retrospective reviews and tests completed?

Required evidence — Partial incident/deploy/review links only: incops:deployment_history (incops.associated_deployment.recorded, ASSOCIATED_DEPLOYMENT incops:R01Incident->pdlc:Deployment); pdlc.incident.detected (OCCURRED_ON Incident->Deployment); pdlc.service.deployed (DEPLOYS Deployment->Change); pdlc.change.reviewed (REVIEWS Review->Change); pdlc.testcaserun.finished (TestRun.finished_at, RAN_AGAINST TestRun->Change); declared REMEDIATES (Change->Incident) has no writer

Misleading evidence — Treating incops:ASSOCIATED_DEPLOYMENT or pdlc:OCCURRED_ON as a remediation hotfix link rather than incident-associated deployment; inferring retrospective review without Review or Change merge timestamps; using Change.change_type or WorkItem.work_type=production_change as emergency gate-bypass proof

Pack coverage — Unsupported across pdlc and incops: no hotfix, emergency, or release-gate bypass flag/event exists on Change, WorkItem, Release, or Deployment; Change->Incident REMEDIATES is declared in pdlc types.edges with no projection writer; incops:R01Incident is disconnected from pdlc:Incident and pdlc:Change; Review lacks a reviewed_at timestamp and Change lacks a merged_at timestamp to distinguish retrospective reviews/tests from pre-deploy ones; TestRun retain_days:30; emergency bypass criteria remain ambiguous.

**SWD-REL-08 · Feature-flag, config & infra change visibility**

> What production behavior changed via feature-flag flips, env config, or DB migrations outside a standard app release?

Required evidence — None: no feature-flag, runtime/env config, IaC, or DB migration node, edge, event, or field exists in pdlc, incops, or any of the eight supplied packs

Misleading evidence — Using pdlc:Change.files, pdlc:Deployment, or incops:R01Incident.root_cause_note/summary as a substitute for feature-flag flips, env config changes, or DB migrations outside a standard release

Pack coverage — Completely unsupported: missing entity, event, and projection schemas for feature flags, environment configuration changes, infrastructure/IaC changes, and database migrations; out-of-band production behavior changes occurring outside pdlc.service.deployed and pdlc.release.published are unrepresented across all packs.

**SWD-REL-09 · Rollback & partial-rollout drift check**

> Was release R cleanly rolled back across all regions/tenants, or are some customers stuck on a half-migrated or broken state?

Required evidence — Declared without writers: pdlc.service.rolledback (no projection rule), Deployment lifecycle state rolled_back (no transition writer), DEPLOYS Deployment->Release (no projection writer); projected partial symbols only: pdlc.release.published (Release INCLUDES Change), pdlc.change.merged (REVERTS Change->Change); no region, tenant, customer, or migration-state schema on Deployment/Release

Misleading evidence — Treating code-level Change REVERTS edges as runtime production rollback across regions/tenants; using incops:R01Incident.region as Deployment regional rollout coverage; assuming pdlc.service.rolledback updates Deployment lifecycle

Pack coverage — Unsupported: pdlc.service.rolledback and pdlc.service.upgraded have payload contracts in pdlc events but no projection rules (Deployment never transitions to rolled_back); Deployment->Release DEPLOYS has no projection writer; Deployment and Component have no region, tenant, customer, migration-state, or fleet-health properties in any pack; Deployment is not in pdlc.retrieval.seed_types.

### Delivery Execution & Release Readiness

**SWD-REL-04 · Blocked work & cross-team dependency triage**

> Which in-flight deliverables are stalled on upstream services, migrations, security reviews, or unreviewed PRs?

Required evidence — Declared only for dependencies/ownership: pdlc DEPENDS_ON (WorkItem|Component->WorkItem|Component, kind:blocks|needs), OWNED_BY, Team, pdlc:impact (direction:inbound, DEPENDS_ON:5); projected partial evidence only for unreviewed PRs: pdlc:completeness (plugin:missing_links, REVIEWS:4), pdlc.change.created (Change lifecycle=open), pdlc.change.reviewed (REVIEWS Review->Change), pdlc.ticket.created|pdlc.ticket.updated (WorkItem lifecycle=in_progress)

Misleading evidence — Using pdlc:impact (inbound direction) as an outbound blocker query when DEPENDS_ON has no writer; treating generic Review or DesignApproval as a security review; using security:AccessGrant as a security-review gate

Pack coverage — Partially unsupported with missing writers: DEPENDS_ON, OWNED_BY, and Team have no projection writers in pdlc; WorkItem lifecycle lacks a blocked state and stall/wait timestamps; no schema exists for DB/infra migrations or security reviews across pdlc or security packs; pdlc:impact traverses inbound dependencies rather than outbound blockers; only unreviewed PRs are checkable via completeness/missing_links, so direct evidence for the full stalled-deliverable question is absent.

**SWD-REL-05a · Release candidate scope & change-set lookup**

> Which changes are included in the proposed release candidate?

Required evidence — Commits, PRs, and linked issues included in release candidate R

Misleading evidence — All changes in a repo as release contents.

Pack coverage — Release identity and graph relationships can support published scope; verify candidate membership and expected change list for the release in question.

**SWD-REL-05b · Release test & approval gate readiness check**

> Did the exact candidate commit pass every required test and approval?

Required evidence — CI test pass status and required release/change approvals

Misleading evidence — Passing tests on a different commit or source assertion as cryptographic proof.

Pack coverage — Trace exact Change, TestRun, Review and DesignApproval where projected. Need checks tied to the candidate commit, gating policy and completeness.

**SWD-REL-05c · Release stakeholder briefing handoff check**

> Who needed to be briefed before cutover, and who received the briefing?

Required evidence — Customer-facing change flags and Support/Sales briefing readiness

Misleading evidence — Change ownership as proof of stakeholder notification.

Pack coverage — Requires release-specific stakeholders and delivery of briefings.

### Requirement Intake & End-to-End Traceability

**SWD-REL-01 · Requirement-to-production status lookup**

> Where is requirement X—what code implements it, is it deployed to production, and is it enabled for customers?

Required evidence — pdlc:trace (max_depth:5); pdlc.requirement.changed; pdlc.ticket.created|pdlc.ticket.updated (IMPLEMENTS WorkItem->Requirement); pdlc.change.created|pdlc.change.updated|pdlc.change.merged|pdlc.change.committed (IMPLEMENTS Change->WorkItem); pdlc.service.deployed|pdlc.change.merged (DEPLOYS Deployment->Change, DEPLOYED_TO Deployment->Component, Deployment.environment); pdlc.release.published (INCLUDES Release->Change)

Misleading evidence — Treating Deployment lifecycle=succeeded or Deployment.environment as customer enablement; counting LLM-extracted proposed Change->Requirement IMPLEMENTS links as confirmed (admission.proposed_links.never_counted_as:confirmed); assuming Deployment->Release DEPLOYS is projected

Pack coverage — Partially unsupported: no feature-flag, canary/GA rollout, or tenant/customer enablement schema exists in any pack; explicit domain ambiguity between deployed and enabled for customers; direct Change->Requirement IMPLEMENTS has no deterministic writer (extraction proposed-only) so confirmed trace requires WorkItem hop and may hit trace max_depth:5 on deep DECOMPOSES_INTO chains; pdlc.service.rolledback has no projection writer so rolled-back deploys stay succeeded; Deployment.environment has no standardized prod enum; Deployment->Release DEPLOYS has no projection writer.

**SWD-REL-02 · External demand & commitment alignment**

> Which active engineering items back Sales commitments, escalated Support bugs, or SEV-1 postmortem actions—and are any slipping?

Required evidence — sales:commitment_delivery (sales.fulfilled_by_release.recorded, FULFILLED_BY_RELEASE SalesCommitment->pdlc:Release); sales:dealchange (generic.handoff.logged, LINKED_CHANGE R01Deal->pdlc:Change); support:escalation (support.escalated_to.recorded, ESCALATED_TO SupportTicket->incops:R01Incident); incops:deployment_history (incops.associated_deployment.recorded, ASSOCIATED_DEPLOYMENT incops:R01Incident->pdlc:Deployment); pdlc.ticket.created|pdlc.ticket.updated (WorkItem lifecycle, work_type)

Misleading evidence — Treating post-hoc SalesCommitment->Release fulfillment as active in-flight WorkItem backing; equating incops:R01Incident with pdlc:Incident or assuming SupportTicket links directly to pdlc:WorkItem bugs; inferring slippage from SalesCommitment.signed_on or SupportTicket.opened_on without due dates

Pack coverage — Partially unsupported cross-pack handoff: no due_date, target_date, SLA, or slippage fields in any pack; SalesCommitment only links to pdlc:Release (not active WorkItem/Requirement) and R01Deal only links to pdlc:Change; SupportTicket only links to incops:R01Incident (no edge to pdlc:WorkItem bugs or pdlc:Incident); incops:R01Incident only links to pdlc:Deployment (no edge to postmortem WorkItems); pdlc REMEDIATES and RAISES edges and Incident.postmortem_done state have no projection writers; WorkItem.milestone and priority have no projection writers; fleet query has no single seed.

**SWD-REL-03 · Orphaned code / unlinked change check**

> Which merged PRs or deployed changes lack a linked requirement, bug, or incident justifying why they exist?

Required evidence — pdlc:completeness (plugin:missing_links, weights IMPLEMENTS:5); pdlc.change.merged (Change lifecycle=merged, IMPLEMENTS Change->WorkItem via jira regex); pdlc.change.created|pdlc.change.updated (IMPLEMENTS Change->WorkItem via work_items); pdlc.service.deployed (DEPLOYS Deployment->Change); pdlc.ticket.created|pdlc.ticket.updated (WorkItem.work_type=bug, IMPLEMENTS WorkItem->Requirement)

Misleading evidence — Counting extraction-proposed Change->Requirement IMPLEMENTS links as confirmed justification (admission.proposed_links.never_counted_as:confirmed); treating incops:ASSOCIATED_DEPLOYMENT as incident justification for a Change; assuming Change.ticket_exempt is set by PR webhook events

Pack coverage — Partially unsupported: Change->Incident REMEDIATES is declared in pdlc types.edges but has no projection writer (and incops:R01Incident has no edge to pdlc:Change); direct Change->Requirement IMPLEMENTS has no deterministic writer (extraction proposed-only), so confirmed requirement justification requires a 2-hop Change->WorkItem->Requirement check beyond 1-hop missing_links; Change.ticket_exempt is only written by git-only pdlc.change.committed (not change.created/merged); change.merged regex only parses jira keys matching fixes/closes/resolves.

## procure

### C2. PO Issuance, Amendments & Commitments

**PRC-PO-05 · PO change order & amendment lineage**

> How did this PO's value, scope, or dates change since original approval, and was the delta re-approved?

Required evidence — Partial static record only: procure.purchaseorder.recorded upserts PurchaseOrder(po_id, supplier, issued_on), and procure.approval.recorded upserts Approval(approval_id, po_id, approved_on) with APPROVED_BY->hr:Employee (intent procure:approval); no amendment, value, scope, or version-lineage schema exists.

Misleading evidence — pdlc:SUPERSEDES and pdlc:AMENDS (declared only for pdlc Decision/Spec/DesignElement, not procure:PurchaseOrder); procure:PurchaseOrder.issued_on (single overwritten string, not term/amendment dates); procure:Approval.approved_on without delta linkage (cannot distinguish original approval from amendment re-approval).

Pack coverage — Primary question partially unsupported: PurchaseOrder lacks value/amount, scope, term dates, versioned history, and change-order/amendment events (upsert overwrites properties); no edge connects PurchaseOrder to Approval (only string property Approval.po_id); no delta tracking or re-approval verification exists; unresolved whether renewals are amendments or net-new POs.

**PRC-PO-11a · Historical vendor spend approver audit**

> Who approved our purchases from this vendor during the quarter?

Required evidence — Multi-period PO/requisition approval logs for a vendor

Misleading evidence — One employee or one approval as a complete vendor history.

Pack coverage — Approval.po_id and approved_on identify a single approval. Vendor-wide historical spend and complete approvals require additional linkage and amounts.

**PRC-PO-11b · Historical vendor contract version lineage**

> Which version of the vendor contract applied when this order was placed?

Required evidence — Executed contract versions and amendment dates for vendor

Misleading evidence — Reissued purchase order as an amended contract.

Pack coverage — Procurement needs a contract owner's version history with effective dates. The pack records purchase orders.

**PRC-PO-11c · Historical PO unit-rate pricing audit**

> What unit price was approved for this order line at the time?

Required evidence — PO line-item unit prices and quantities across periods

Misleading evidence — Finance invoice total as the PO unit rate.

Pack coverage — PurchaseOrder.po_id, supplier and issued_on exist; effective-dated order lines and unit prices are absent.

**PRC-PO-13 · Single PO approval provenance**

> Who approved PO-42, when, and at what approved amount?

Required evidence — PO approval record approver identity approval timestamp approved PO amount

Misleading evidence — PurchaseOrder.issued_on as approval time; invoice amount as approved PO amount.

Pack coverage — No approved order amount; no declared PO-to-Approval edge. Separately verify a lookup by po_id.

### PO Issuance, Amendments & Commitments

**PRC-PO-04 · Open PO commitment & burn-down view**

> How much budget remains on our blanket PO with vendor X, and will current burn exhaust it before quarter-end?

Required evidence — Partial billing evidence only: procure.purchaseorder.recorded projects PurchaseOrder(po_id, supplier, issued_on) (pattern PO-\d+), and finance.vendorinvoice.recorded/finance.billed_against.recorded project VendorInvoice(invoice_id, supplier, settled_on, currency, amount_decimal)-[BILLED_AGAINST]->procure:PurchaseOrder (intent finance:invoice_order).

Misleading evidence — finance:VendorInvoice.amount_decimal alone as remaining budget (invoices show billed amounts, not PO budget cap or remaining balance); finance:VendorInvoice.settled_on as burn period (optional settlement date only); finance:invoice_order as PO burn query (seeds on VendorInvoice INV-\d+ outbound to PurchaseOrder, not inbound aggregation from PO).

Pack coverage — Primary question partially unsupported: PurchaseOrder lacks total budget/cap amount, blanket-PO indicator, term/quarter-end dates, and cost center; BILLED_AGAINST direction is VendorInvoice->PurchaseOrder with no inbound summation/currency-normalization or burn-forecasting plugin; alt-start vendor and cost center lack seed types; variable usage-based commitment tracking against PO caps is unresolved.

**PRC-PO-06 · Split-requisition threshold bypass check**

> Were multiple smaller requisitions to the same vendor submitted close together to avoid executive or security review?

Required evidence — No requisition entity, submission date, requisition/PO amount, or review threshold rule exists; procure.purchaseorder.recorded only records PurchaseOrder(po_id, supplier, issued_on), and finance.vendorinvoice.recorded records post-billing VendorInvoice(invoice_id, supplier, settled_on, currency, amount_decimal).

Misleading evidence — procure:PurchaseOrder.issued_on alone (post-issuance date without amounts, requisition history, or thresholds); finance:VendorInvoice.amount_decimal/settled_on (post-delivery invoicing, not submitted requisitions); pdlc:completeness missing_links plugin (PDLC-only).

Pack coverage — Primary question unsupported: missing requisition entity/events (requestor, supplier, amount, submitted timestamp), missing spend/security/executive review threshold definitions (also an open domain ambiguity), no vendor/supplier seed type, and no temporal clustering/aggregation query plugin to detect split requisitions.

### Receipting, Renewals & Spend Exceptions

**PRC-PO-07 · Goods/service receipt confirmation**

> Did the business owner confirm deliverables or seat counts were received so AP can release payment?

Required evidence — No receipt-confirmation, deliverable, seat-count, business-owner, or AP payment-hold schema exists in procure or finance; finance.vendorinvoice.recorded/finance.billed_against.recorded only store VendorInvoice(invoice_id, supplier, settled_on, currency, amount_decimal)-[BILLED_AGAINST]->procure:PurchaseOrder (intent finance:invoice_order).

Misleading evidence — finance:VendorInvoice.settled_on (optional post-payment settlement date, not goods/service receipt confirmation or AP release gate); procure:Approval (pre-PO purchase approval, not post-delivery receipt sign-off); pdlc:OWNED_BY (PDLC-only edge, not procurement business owner).

Pack coverage — Primary question unsupported: missing goods/service receipt entity and confirmation events (deliverables, seat counts, receipt status), missing business-owner edge to hr:Employee, missing AP payment-release hold state in finance, and unresolved ambiguity on whether formal receipt applies to recurring software subscriptions.

**PRC-PO-08 · Retroactive / shadow-IT maverick spend triage**

> A team committed spend without a PO—who informally agreed, and do we issue a retroactive PO or escalate?

Required evidence — Partial non-PO invoice check only: finance.vendorinvoice.recorded projects VendorInvoice(invoice_id, supplier, settled_on, currency, amount_decimal) (pattern INV-\d+) and finance.billed_against.recorded projects BILLED_AGAINST->procure:PurchaseOrder (intent finance:invoice_order) to check whether a given invoice is linked to a PO.

Misleading evidence — sales:SalesCommitment (outbound customer sales promises, not internal vendor spend commitments); support:ESCALATED_TO (customer support ticket escalation to incops:R01Incident, not spend escalation); pdlc:completeness missing_links plugin (PDLC-only, not available on finance).

Pack coverage — Primary question partially unsupported: missing corporate card charge entity/events, missing informal-commitment actor/team events (cannot identify who agreed), missing retroactive-PO flag and escalation policy/workflow, no missing_links scan plugin in finance to list unlinked invoices, and unresolved threshold ambiguity for when POs are optional.

**PRC-PO-09 · Auto-renewal & opt-out notice tracking**

> Which SaaS contracts enter their cancellation notice window in the next 60 days, and who owns the renew/downsize/cancel decision?

Required evidence — No contract, SaaS subscription, auto-renewal, cancellation notice window, or decision-owner schema exists in procure or any other pack; procure only declares PurchaseOrder(po_id, supplier, issued_on) and Approval(approval_id, po_id, approved_on).

Misleading evidence — procure:PurchaseOrder.issued_on (issuance date, not renewal or opt-out notice window); pdlc:OWNED_BY (restricted to pdlc Component/WorkItem/Request/Incident, not procurement contracts); sales:SalesCommitment (customer-facing sales commitments, not inbound vendor SaaS contracts).

Pack coverage — Primary question unsupported: missing contract/subscription entity and events (term dates, auto-renewal flag, cancellation notice window), missing renewal decision-owner link to hr:Employee, missing date-window query/scan plugin for next-60-day deadlines, and unresolved ambiguities on renewal calendar ownership and amendment vs net-new PO modeling.

**PRC-PO-10 · Stale open PO & encumbrance cleanup**

> Which old POs still tie up open budget even though work ended or the vendor stopped billing?

Required evidence — Partial age and billing links only: procure.purchaseorder.recorded stores PurchaseOrder(po_id, supplier, issued_on), and finance.billed_against.recorded links VendorInvoice(settled_on)-[BILLED_AGAINST]->procure:PurchaseOrder; no PO open/closed lifecycle, budget encumbrance, or work-ended schema exists.

Misleading evidence — procure:PurchaseOrder.issued_on alone (PO age does not prove open status, remaining encumbrance, or ended work); finance:VendorInvoice.settled_on (optional settlement date, not invoice billing activity or work completion); pdlc:completeness missing_links plugin (PDLC-only).

Pack coverage — Primary question partially unsupported: missing PO lifecycle status (open/fulfilled/closed/cancelled), missing PO budget and open-encumbrance balance, missing work-completion/receipt status, missing invoice billing dates, BILLED_AGAINST direction is VendorInvoice->PurchaseOrder, and no collection-scan/inactivity query plugin exists in procure or finance.

### Requisition Intake & Pre-Approval Gating

**PRC-PO-01 · Purchase request status & bottleneck lookup**

> Where is my purchase request stuck—budget, security, legal, or executive approval?

Required evidence — No requisition node, intake gate, or pending approval workflow exists in procure; only post-facto procure.approval.recorded (Approval: approval_id, po_id, approved_on; APPROVED_BY->hr:Employee) and procure.purchaseorder.recorded (PurchaseOrder: po_id, supplier, issued_on) are declared.

Misleading evidence — pdlc:Request (software PDLC request, not purchase requisition); pdlc:DesignApproval and pdlc:Review (design/code review, not PO gating); security:AccessGrant (employee access grant, not vendor security review); procure:Approval.approved_on (completed approval timestamp only, not pending bottleneck).

Pack coverage — Primary question unsupported: missing purchase requisition entity/events, missing lifecycle/pending states and multi-gate stages (budget, security, legal, executive), missing edge linking Approval to PurchaseOrder (Approval.po_id is only a string property), no seed types for requestor, vendor/supplier, or cost center, and unresolved leave/escalation behavior.

**PRC-PO-02a · Required PO approval matrix lookup**

> Which roles are required to approve this order at its amount?

Required evidence — Approval policy table keyed by amount, category, and cost center

Misleading evidence — Actual approver as proof of required approver.

Pack coverage — Approval and APPROVED_BY describe an observed approval. The required approval matrix and policy dates are absent.

**PRC-PO-02b · Approver current active-role verification**

> Is the named approver still employed, and do they currently hold the required role?

Required evidence — Current HR employment and role status for listed approvers

Misleading evidence — Current active status as historical eligibility or authority.

Pack coverage — Approval.approval_id → APPROVED_BY → hr:Employee gives employee and present employment_status. Job role and delegated authority are absent.

**PRC-PO-03 · Vendor compliance prerequisite check**

> Before issuing a PO to this vendor, have security review, DPA/legal terms, and tax onboarding cleared?

Required evidence — No vendor compliance entity or clearance events exist across the eight packs; procure.purchaseorder.recorded only stores PurchaseOrder(po_id, supplier, issued_on), and security.accessgrant.recorded/security.granted_to.recorded only model employee AccessGrant(grant_id, resource, granted_on, revoked_on)-[GRANTED_TO]->hr:Employee.

Misleading evidence — security:AccessGrant, security:GRANTED_TO, and security:access_holder (employee resource access grants, not vendor security reviews); procure:PurchaseOrder.issued_on (post-issuance date, not pre-PO compliance clearance); pdlc:Constraint and pdlc:DesignApproval.

Pack coverage — Primary question unsupported: missing vendor entity/seed (supplier is only a string property on PurchaseOrder and VendorInvoice), missing vendor security review events/status in security, missing legal/DPA and tax onboarding packs/writers, and unresolved policy on who can grant expiring exceptions past failed gates.

### Vendor governance · scope pending

**PRC-PO-12 · Duplicate tool / category overlap check**

> Do we already have an approved vendor for this capability before onboarding another?

Required evidence — No approved vendor catalog, spend category, or capability taxonomy exists in procure or any other pack; procure.purchaseorder.recorded and finance.vendorinvoice.recorded only record supplier as an unstructured string property on individual transactions.

Misleading evidence — pdlc:Component (internal software services/modules, not external vendor capabilities); procure:PurchaseOrder.supplier or finance:VendorInvoice.supplier (transactional supplier strings, not an approved-vendor capability directory); procure:Approval (PO approval, not vendor-capability approval).

Pack coverage — Primary question unsupported: missing vendor master/approved-vendor entity and onboarding status, missing spend category and capability taxonomy/edges, and no seed type or catalog search intent for spend category or capability.

## sales

### C1. Deal Pipeline, Terms & Commercial Approvals

**SLS-DL-12a · Closed-lost win/loss reason analysis**

> What reasons did sellers record for losses this quarter?

Required evidence — CRM closed-lost reason codes citing missing roadmap items

Misleading evidence — One loss note as a trend.

Pack coverage — R01Deal has closing_note and outcome for a scoped deal. Cross-deal reason analysis needs a defined population, consistent reasons and evidence for omissions.

### C2. Delivery Commitment Governance & Handoff

**SLS-DL-11 · Historical contract & commitment lineage**

> What was promised at initial sale vs added in amendments/renewals for account X, and who approved each exception?

Required evidence — sales.salescommitment.recorded -> SalesCommitment(commitment_id){account, promise, signed_on} and sales.deal.created/updated/closed -> R01Deal(scope, deal_key){account, outcome, closing_note}; core:SUPERSEDES is extended only to pdlc Decision/Spec/DesignElement (not sales types); no amendment/renewal lineage or exception-approval schema exists in sales

Misleading evidence — procure:Approval or procure:APPROVED_BY (PurchaseOrder approvals, not deal exception approvals); pdlc:DesignApproval/APPROVES (design approvals); pdlc:AMENDS or pdlc:SUPERSEDES (scoped to Decision/Spec/DesignElement, not deals or commitments); treating SalesCommitment.signed_on timestamps as initial-vs-amendment lineage

Pack coverage — Primary question unsupported: no Account/Customer seed (SalesCommitment seeds only by CMT-\d+, R01Deal only by scope and DEAL-\d+), no edge linking R01Deal to SalesCommitment, no contract/order-form/amendment/renewal entity or deal type, no supersession/amendment lineage edge on sales types, no exception-approver entity or edge, and unresolved ambiguity over authoritative source when CRM fields conflict with countersigned PDF order form/MSA.

### C3. Renewals & Overlooked Promises

**SLS-DL-12b · Missed-commitment churn pattern analysis**

> Which renewals were lost because a delivery commitment was missed?

Required evidence — Churned accounts linked to missed delivery commitments and churn reasons

Misleading evidence — Temporal correlation as proof of churn cause.

Pack coverage — Requires late/missed commitments, renewal outcomes and attributable churn causes.

**SLS-DL-13 · Upcoming renewal pipeline**

> Which customer renewals are due in the next 90 days, at what ARR, and who owns each?

Required evidence — renewal opportunity/contract dates ARR amounts account/renewal owner (AE vs CSM ownership unresolved)

Misleading evidence — Booked deal amount as recurring revenue.

Pack coverage — No renewal date, recurring value or owning seller sufficient for this population.

### Deal Pipeline, Terms & Commercial Approvals

**SLS-DL-01 · Active deal state & close-blocker lookup**

> Where does deal X stand, what non-standard terms or approvals remain open, and can it close this quarter?

Required evidence — sales.deal.created, sales.deal.updated, sales.deal.closed -> R01Deal(scope, deal_key){stage, outcome, summary, note, closing_note, amount_usd, final_amount_usd}; no commercial-terms, deal-approval, or close-quarter fields/events exist

Misleading evidence — procure:Approval or procure:APPROVED_BY (PurchaseOrder approvals, not deal approvals); pdlc:DesignApproval or pdlc:APPROVES (design section approvals, not commercial approvals); inferring open approvals or close-quarter readiness from free-text R01Deal.note

Pack coverage — Partially unsupported: R01Deal provides basic stage/outcome only (requiring composite key scope and deal_key; alt-starts account, AE, close quarter, and ARR tier are not seedable). Missing non-standard commercial terms, Deal Desk/commercial approval entities and edges, close date/quarter, close-blocker status, and a deal-status retrieval intent.

**SLS-DL-02 · Non-standard commercial & SLA term gate**

> Does this quote include custom discounts, payment terms, uptime SLAs, or opt-outs requiring Deal Desk, Finance, or Support sign-off?

Required evidence — No quote node/event, discount/payment-term/uptime-SLA/opt-out fields, or Deal Desk/Legal/Finance/Support sign-off edges exist in sales, finance, procure, or support

Misleading evidence — procure:Approval or procure.approval.recorded (PurchaseOrder approvals only); finance:VendorInvoice or finance:BILLED_AGAINST (vendor AP billing, not customer quote terms); support:SupportTicket (support tickets only, no SLA catalog); R01Deal.amount_usd or R01Deal.note as quote terms

Pack coverage — Primary question unsupported: missing quote entity and seed, structured custom discount/payment-term/uptime-SLA/opt-out fields, approval-gate rules and sign-off writers for Deal Desk/Legal/Finance/Support, a Legal pack, Finance AR schema, and Support SLA schema.

**SLS-DL-03 · Slipped & stalled commit-deal review**

> Which commit-forecast deals pushed close dates repeatedly or lack technical/buyer sign-off late in the quarter?

Required evidence — sales.deal.updated upserts R01Deal(scope, deal_key){stage, update_seq, note, amount_usd} in place with no forecast category, close date history, or sign-off edges; pdlc.retrieval.intents.completeness (plugin: missing_links) applies only to pdlc edges VERIFIES, IMPLEMENTS, REVIEWS, REFINES

Misleading evidence — R01Deal.update_seq as a close-date push count; pdlc:DesignApproval/APPROVES or procure:Approval/APPROVED_BY as technical/buyer deal sign-off; pdlc:completeness plugin missing_links applied to sales deals

Pack coverage — Primary question unsupported: no portfolio/quarter scan seed, no commit forecast category, no close date or close-date push history (sales.deal.updated overwrites fields and projects no timestamps), no technical/buyer sign-off entity or edge, and no missing-link completeness plugin in sales.

### Delivery Commitment Governance & Handoff

**SLS-DL-04 · Customer delivery commitment register**

> What features, integrations, certifications, or go-live dates did we promise customer X, and are they contractual or verbal?

Required evidence — sales.salescommitment.recorded -> SalesCommitment(commitment_id){account, promise, signed_on} (seed pattern CMT-\d+ only); generic.note.recorded -> R01Note(scope, note_key){summary, author_role, topic} (not in retrieval.seed_types, unlinked)

Misleading evidence — Treating SalesCommitment.signed_on as a promised go-live date; using sales:commitment_delivery (FULFILLED_BY_RELEASE) as a customer promise register; treating unlinked R01Note rows as verified verbal commitments for an account; assuming all SalesCommitment entries are contractual

Pack coverage — Partially unsupported and requires domain clarification: SalesCommitment stores only unstructured promise text and signed_on (no go-live dates or feature/integration/certification categories), cannot be seeded by customer X, promised feature/date, or deal_key (no Account seed or R01Deal-to-SalesCommitment edge), lacks a contractual-vs-verbal indicator, and requires owner decision on whether SOW clauses vs RFP answers vs verbal calls qualify as tracked commitments.

**SLS-DL-05 · Unbacked / unapproved commitment check**

> Which late-stage or closed deals contain delivery promises with no approved Engineering/Product owner or linked delivery item?

Required evidence — sales:R01Deal(scope, deal_key){stage, outcome}; generic.handoff.logged -> sales:LINKED_CHANGE (R01Deal -> pdlc:Change when $.deal_scope); sales:SalesCommitment(commitment_id) -> sales:FULFILLED_BY_RELEASE -> pdlc:Release; pdlc:WorkItem declares OWNED_BY with no projection writer; pdlc:completeness (plugin: missing_links) covers only VERIFIES, IMPLEMENTS, REVIEWS, REFINES

Misleading evidence — pdlc:DesignApproval/APPROVES (design section reviews, not commitment owner approval); procure:Approval/APPROVED_BY (PO approvals); assuming pdlc:OWNED_BY is populated (no projection writer exists); applying pdlc:completeness missing_links to sales deals or commitments

Pack coverage — Partially unsupported cross-pack handoff (sales -> pdlc): no portfolio scan seed, no edge linking R01Deal to SalesCommitment, LINKED_CHANGE links only to pdlc:Change (not WorkItem/Requirement) and only when generic.handoff.logged sets deal_scope, FULFILLED_BY_RELEASE records shipped releases only, pdlc:OWNED_BY has no projection writer, no Engineering/Product commitment-approval schema exists (owner question unresolved on who approves delivery dates), and sales has no missing-links plugin.

**SLS-DL-06 · Post-close handoff completeness**

> After deal X closed-won, were custom SLAs, delivery dates, and scope cleanly transferred to Support and Delivery?

Required evidence — sales.deal.closed -> R01Deal(scope, deal_key){outcome, closing_note}; generic.handoff.logged -> R01Handoff(scope, handoff_key){deal_key, deal_scope, repo, number, summary, from_session, to_session} and sales:LINKED_CHANGE (R01Deal -> pdlc:Change when $.deal_scope); sales.retrieval.intents.dealchange

Misleading evidence — Treating sales:LINKED_CHANGE (R01Deal -> pdlc:Change) or R01Handoff.summary as proof of Support handoff, custom SLA transfer, or delivery-date transfer; treating matching account strings on support:SupportTicket as a post-close handoff record

Pack coverage — Partially unsupported cross-pack handoff (sales -> pdlc, support): R01Deal requires composite key scope and deal_key; R01Handoff is not a seed_type and has no edge to R01Deal or support:SupportTicket; dealchange traverses only R01Deal->pdlc:Change when deal_scope is populated; no custom SLA fields, delivery dates, structured scope, Support handoff events/edges, or transfer acknowledgments exist (post-close ownership split and SLA flow to Support/IncOps remain unresolved).

**SLS-DL-07 · Commitment-slip revenue/churn alert**

> Which engineering delays now jeopardize a contractual milestone, acceptance payment, or upcoming renewal?

Required evidence — sales:FULFILLED_BY_RELEASE (SalesCommitment -> pdlc:Release) records already-shipped releases only; sales:LINKED_CHANGE (R01Deal -> pdlc:Change) links deals to code changes; pdlc:WorkItem declares milestone and DEPENDS_ON but neither has a projection writer in pdlc; no delay, due-date, acceptance-payment, or renewal fields exist in pdlc, sales, or finance

Misleading evidence — finance:VendorInvoice (AP vendor invoices, not customer acceptance payments); pdlc:WorkItem.milestone or pdlc:DEPENDS_ON (declared in pdlc types without any projection writer); pdlc:Release.released_at (post-release timestamp, not a pre-delivery slip signal); using forward sales:commitment_delivery as a reverse engineering-delay impact query

Pack coverage — Primary question unsupported across sales, pdlc, and finance: no engineering schedule/due-date/delay fields, missing projection writers for pdlc:WorkItem.milestone and DEPENDS_ON, direction gap with no reverse traversal from delayed engineering work to SalesCommitment or R01Deal (and FULFILLED_BY_RELEASE is post-release only), and no contractual milestone, customer acceptance-payment (Finance AR absent), or renewal-date/churn-risk schema.

### Renewals & Overlooked Promises

**SLS-DL-08 · Side-channel / RFP promise capture**

> Did an AE or SE make an RFP answer or email promise ('coming in Q3') that bypassed Deal Desk and contract capture?

Required evidence — generic.note.recorded -> sales:R01Note(scope, note_key){summary, author_role, topic} (not in retrieval.seed_types, no account/deal link); sales.salescommitment.recorded -> SalesCommitment(commitment_id){account, promise, signed_on}; no email/call/RFP ingestion, Deal Desk workflow, or contract-capture edges exist

Misleading evidence — Using unlinked R01Note rows as proof of Deal Desk bypass; assuming SalesCommitment captures RFP answers or emails; invoking pdlc.extraction.propose (scoped only to pdlc.design.section_changed, pdlc.spec.approved, and core:observation.input, not sales emails or RFPs)

Pack coverage — Primary question unsupported and requires domain clarification: no email/call-note/RFP ingestion or seed types, R01Note is not a seed_type and lacks account/deal/channel links, no Deal Desk approval or contract-capture schema exists to detect bypass, no link connects R01Note to R01Deal or SalesCommitment, and domain owners have not defined whether RFP answers or informal email promises count as formal tracked commitments.

**SLS-DL-09a · Pre-renewal delivery-promise fulfillment check**

> Which commitments on this renewal have a linked release, and were they fulfilled on time?

Required evidence — Closed-deal commitments reconciled with Software Delivery completion status

Misleading evidence — Release with same version in a different repo.

Pack coverage — SalesCommitment.commitment_id → FULFILLED_BY_RELEASE → pdlc:Release can verify a single promise-release link. Renewal date, contractual deadline and customer's acceptance need other sources.

**SLS-DL-09b · Pre-renewal customer outage impact summary**

> Which outages affected this customer in the period before renewal?

Required evidence — Incident Ops historical outage impact records for renewing account

Misleading evidence — Region-wide incident as evidence every customer was impacted.

Pack coverage — Needs account-specific impact intervals and authorized Incident Operations sources.

**SLS-DL-09c · Pre-renewal open escalation impact check**

> Which unresolved escalations should the renewal owner follow up?

Required evidence — Customer Support high-severity escalation list consumed for renewal judgement

Misleading evidence — Single recent ticket as full renewal risk.

Pack coverage — Requires complete authorized account tickets/escalations and their open state from Support.

**SLS-DL-10 · Contingent billing / acceptance-clause tracking**

> Which closed deals carry go-live or feature-acceptance conditions gating billing or allowing customer opt-out?

Required evidence — sales.deal.closed -> R01Deal(scope, deal_key){outcome, final_amount_usd, closing_note} and sales.salescommitment.recorded -> SalesCommitment(commitment_id){account, promise, signed_on}; no acceptance-clause, billing-gate, opt-out, or Finance AR schema exists

Misleading evidence — finance:VendorInvoice or finance:BILLED_AGAINST (Accounts Payable vendor invoices against PurchaseOrders, not customer AR billing or RevRec); treating R01Deal.closing_note or SalesCommitment.promise free text as structured billing-gate or opt-out clauses

Pack coverage — Primary question unsupported: no closed-deal portfolio/filter seed, no go-live/feature-acceptance condition or opt-out clause fields/entities, no edge linking R01Deal to SalesCommitment or customer billing schedules, and finance pack models AP (VendorInvoice) rather than customer AR or contingent billing.

## security

### Access Inventory & Provenance Lookup

**SEC-ACC-01 · Subject effective-access footprint**

> What systems, roles, and privileged groups can this identity access right now—directly or via inherited groups?

Required evidence — hr.employment.recorded -> hr:Employee(employee_id); security.accessgrant.recorded -> security:AccessGrant(grant_id, resource, granted_on, revoked_on); security.granted_to.recorded -> security:GRANTED_TO(AccessGrant->hr:Employee); security.retrieval.intents.access_holder(GRANTED_TO:5)

Misleading evidence — pdlc:Team, pdlc:Component, or pdlc:OWNED_BY (service/work ownership, not IAM entitlements); sales:R01Note or sales:R01Handoff prose; assuming AccessGrant.resource represents roles or inherited groups

Pack coverage — Partially unsupported: only direct AccessGrant.resource strings linked to hr:Employee(employee_id) with unset revoked_on are declared. Missing roles, privileged groups, group membership/inheritance hierarchy, person-name/email lookup on hr:Employee, and service-account identities; direction requires inbound traversal of GRANTED_TO from hr:Employee while security.retrieval.seed_types only declares AccessGrant(GRT-\d+).

**SEC-ACC-02 · System/resource privilege roster**

> Who currently holds admin or production-data access to system X, and on what basis?

Required evidence — security.accessgrant.recorded -> security:AccessGrant(grant_id, resource, granted_on, revoked_on); security.granted_to.recorded -> security:GRANTED_TO(AccessGrant->hr:Employee); security.retrieval.intents.access_holder(GRANTED_TO:5)

Misleading evidence — pdlc:Component(catalog_name) or pdlc:OWNED_BY (catalog ownership, not IAM roster); procure:Approval or pdlc:DesignApproval (non-IAM approvals); inferring admin or production-data tier from free-text AccessGrant.resource alone

Pack coverage — Partially unsupported: no System or Resource node/seed type exists (AccessGrant.resource is a non-key string without key_patterns or text_fields, so answering by system X requires scanning AccessGrant rather than seeding on system X; only AccessGrant(grant_id) is seeded). Missing privilege level/role (admin vs standard), data classification (production-data), and authorization basis (approval, ticket, justification, or birthright policy); active status relies only on unset AccessGrant.revoked_on.

**SEC-ACC-03 · Grant approval & expiry provenance**

> Who requested and approved this access grant, under what justification/ticket, and when does it expire?

Required evidence — security.accessgrant.recorded -> security:AccessGrant(grant_id, resource, granted_on, revoked_on) (only existing grant node; lacks all four requested attributes)

Misleading evidence — procure:Approval or procure:APPROVED_BY (scoped to procure:PurchaseOrder); pdlc:DesignApproval or pdlc:APPROVES (scoped to pdlc:DesignElement); support:SupportTicket or pdlc:WorkItem (unlinked to AccessGrant); treating AccessGrant.revoked_on as planned expiration date

Pack coverage — Unsupported: although security:AccessGrant(grant_id) is a declared seed (GRT-\d+), direct evidence for every part of the primary question is absent—no requester, approver, approval event/edge, business justification, linked request ticket, or scheduled expiration date/writer exists in security. Also depends on unclarified policy for whether birthright role grants are exempt from individual approvals.

### Access recertification

**SEC-ACC-11a · Overdue access recertification campaign status**

> Which access-review campaigns have passed their due dates?

Required evidence — Recertification campaign schedules, due dates, and reviewer completion state

Misleading evidence — An old grant as an overdue certification.

Pack coverage — Requires campaign schedule, roster and review status. An individual grant record cannot establish campaign coverage.

**SEC-ACC-11b · Recertification revoke-decision execution check**

> Which revoke decisions from the last access review were actually carried out?

Required evidence — Reviewer 'revoke' decisions reconciled against target-system deprovisioning state

Misleading evidence — Any revocation after the campaign as execution of that decision.

Pack coverage — AccessGrant.revoked_on can describe one grant; needs certification decision, target and execution linkage.

### C1. Access Inventory & Provenance Lookup

**SEC-ACC-12 · Point-in-time access reconstruction**

> Who had access to customer production store X during window T1–T2, and who authorized it?

Required evidence — security.accessgrant.recorded -> security:AccessGrant(grant_id, resource, granted_on, revoked_on); security.granted_to.recorded -> security:GRANTED_TO(AccessGrant->hr:Employee); security.retrieval.intents.access_holder(GRANTED_TO:5)

Misleading evidence — procure:Approval or procure:APPROVED_BY (PO approvals only); pdlc:DesignApproval or pdlc:APPROVES (design revisions only); pdlc:Component or pdlc:Deployment (unlinked to AccessGrant); assuming AccessGrant upsert preserves prior re-grant intervals

Pack coverage — Partially unsupported: AccessGrant(resource, granted_on, revoked_on) plus GRANTED_TO -> hr:Employee can partially test interval overlap with [T1, T2] for a matching resource string, but 'who authorized it' is completely unsupported (no approver/authorizer entity, event, or edge in security). Also missing a Resource/Store seed type (must scan AccessGrant.resource), customer/production-store classification, typed datetime fields, and historical version retention because security.accessgrant.recorded upserts AccessGrant in place.

**SEC-ACC-14 · Pending access request status**

> Where is my request for read access to the prod analytics DB, and whose approval is it waiting on?

Required evidence — pre-grant access request record target system and workflow status pending approver assignment

Misleading evidence — An existing grant as evidence of an outstanding request.

Pack coverage — No access-request state, approval queue or corresponding request ID.

### C3. Revocation, Lifecycle Hygiene & Non-Human Access

**SEC-ACC-13 · Revocation SLA compliance history**

> Across the audit period, what share of terminations and denied recertifications met our revocation SLA?

Required evidence — hr.employment.recorded -> hr:Employee(employee_id, employment_status, effective_on); security.accessgrant.recorded -> security:AccessGrant(grant_id, granted_on, revoked_on); security:GRANTED_TO(AccessGrant->hr:Employee)

Misleading evidence — pdlc:Review or pdlc:Decision (not access recertifications); computing an audit-period SLA rate solely from current-state Employee upsert without historical termination log, denied-recertification records, or SLA policy

Pack coverage — Unsupported (partially observable for single-snapshot termination vs revocation dates only): denied recertifications have no schema in security; revocation SLA rules (voluntary vs involuntary exits, SLA duration, and clock start—HR termination timestamp vs ticket creation) are absent from schema and unclarified; hr.employment.recorded overwrites Employee in place (losing historical terminations over an audit period); string dates lack sub-day precision; and no aggregation/compliance-rate query plugin exists.

### Elevated Access, SoD & Drift Control

**SEC-ACC-04a · Break-glass & JIT elevation usage and expiry check**

> When was this emergency privilege actually used, and when did it expire?

Required evidence — IAM elevation grant logs, usage timestamps, and auto-expiry events

Misleading evidence — Grant issuance as proof of actual emergency use.

Pack coverage — AccessGrant identifies grant, resource and dates but has no emergency use, session or expiry record.

**SEC-ACC-04b · Break-glass elevation incident-linkage check**

> Which declared incident authorized that emergency elevation?

Required evidence — Cross-check of elevation justification/ticket IDs against valid Incident Ops records

Misleading evidence — Matching timestamps as authorization.

Pack coverage — Requires an explicit link between emergency elevation and an Incident Operations incident.

**SEC-ACC-05 · Segregation-of-duties (SoD) conflict check**

> Does anyone hold toxic privilege combinations—like approving POs and releasing AP payments, or self-approving and deploying prod code?

Required evidence — security:GRANTED_TO(AccessGrant->hr:Employee); procure:APPROVED_BY(Approval->hr:Employee); finance:BILLED_AGAINST(VendorInvoice->procure:PurchaseOrder) and VendorInvoice.settled_on; pdlc:REVIEWS(Review->Change) and pdlc:DEPLOYS(Deployment->Change)

Misleading evidence — Matching AccessGrant.resource substrings as SoD permissions; inferring AP payment releaser from finance:VendorInvoice.settled_on; inferring PR author from pdlc:Change or deployer from pdlc:Deployment; matching pdlc:Review.reviewer string to hr:Employee.employee_id without an identity bridge

Pack coverage — Unsupported: security lacks action-level permissions and an SoD policy/conflict rule catalog. Even for ex-post cross-pack handoff checks, finance:VendorInvoice has no payment-releaser actor/edge to hr:Employee, pdlc:Change has no author field, pdlc:Deployment has no deployer actor, and pdlc:Review.reviewer is an unlinked string rather than an hr:Employee reference.

**SEC-ACC-06 · Out-of-band / unapproved privilege drift**

> Which live entitlements in target systems have no matching approved request (direct manual grant)?

Required evidence — security.accessgrant.recorded -> security:AccessGrant(grant_id, resource, granted_on, revoked_on) (single grant stream; no request/approval or target-system reconciliation model)

Misleading evidence — pdlc.retrieval.intents.completeness or plugin missing_links (scoped strictly to pdlc VERIFIES/IMPLEMENTS/REVIEWS/REFINES edges); procure:Approval or pdlc:DesignApproval; assuming presence of AccessGrant implies either approved request or manual drift

Pack coverage — Unsupported: missing separate writers for live target-system entitlement inventory vs approved access requests, missing access-request and approval entities/events/edges in security, and missing set-difference/drift query plugin in security. Also requires clarification on birthright role-based grant exemptions and fine-grained in-app SaaS vs IdP entitlement scope.

### Revocation, Lifecycle Hygiene & Non-Human Access

**SEC-ACC-07 · Terminated-worker revocation verification**

> Do any separated employees or expired contractors still hold active accounts, SSO sessions, API tokens, or SSH keys past SLA?

Required evidence — hr.employment.recorded -> hr:Employee(employee_id, employment_status, effective_on); security.accessgrant.recorded -> security:AccessGrant(grant_id, resource, granted_on, revoked_on); security.granted_to.recorded -> security:GRANTED_TO(AccessGrant->hr:Employee); security.requires hr>=1.0

Misleading evidence — Assuming hr:Employee.employment_status enumerates contractors/contract expiry without a schema enum; treating AccessGrant.resource as SSO sessions, API tokens, or SSH keys; applying pdlc missing_links plugin to security/hr

Pack coverage — Partially unsupported: cross-pack handoff between security:AccessGrant(revoked_on) and hr:Employee(employment_status, effective_on) via GRANTED_TO can flag unrevoked grants for a terminated employee_id, but lacks contractor/worker-type and contract-expiry fields, lacks accounts/SSO sessions/API tokens/SSH keys, lacks revocation SLA thresholds and clock-start rules (voluntary vs involuntary, HR timestamp vs ticket creation), uses string dates unsuitable for sub-day SLA checks, and lacks a cohort exception query plugin (requires inbound GRANTED_TO scan from hr:Employee; hr defines no intents).

**SEC-ACC-08 · Role-transfer privilege creep check**

> Which employees moved teams in the last 90 days yet still retain entitlements from their prior role?

Required evidence — hr.employment.recorded -> hr:Employee(employee_id, employment_status, effective_on); security:GRANTED_TO(AccessGrant->hr:Employee)

Misleading evidence — pdlc:Team or pdlc:OWNED_BY (service/work-item ownership, not HR employee team membership); inferring team transfer from hr:Employee.effective_on or prior-role entitlements from AccessGrant.granted_on

Pack coverage — Unsupported: hr:Employee has no team, department, role, or transfer-history fields/events (hr.employment.recorded upserts only employment_status and effective_on in place), and security:AccessGrant has no role-bundle or prior-role entitlement provenance to distinguish retained prior-role access from current-role access.

**SEC-ACC-09a · Ownerless service/shared account check**

> Which shared accounts lack a responsible owner?

Required evidence — Account ownership metadata joined against active HR worker status

Misleading evidence — An absent grant edge as an ownerless account.

Pack coverage — Requires classified account population, expected ownership and current owners. GRANTED_TO relates a grant to an employee.

**SEC-ACC-09b · Dormant account & token usage check**

> Which service credentials have gone unused beyond the permitted interval?

Required evidence — Last-used authentication/activity timestamps vs inactivity threshold

Misleading evidence — Old granted_on date as last use.

Pack coverage — Requires last-use logs for accounts and tokens plus inactivity policy.

**SEC-ACC-09c · Unrotated credential & key policy check**

> Which credentials missed their required rotation date?

Required evidence — Secret/key creation or last-rotation timestamps vs rotation policy

Misleading evidence — Grant revocation as a key rotation.

Pack coverage — Requires credential rotation events and key-specific rotation policy.

**SEC-ACC-10 · Leave-of-absence privilege suspension**

> Were privileged entitlements suspended for workers on extended leave, and are they tracked for clean restoration?

Required evidence — hr.employment.recorded -> hr:Employee(employee_id, employment_status, effective_on); security.accessgrant.recorded -> security:AccessGrant(grant_id, resource, granted_on, revoked_on); security:GRANTED_TO(AccessGrant->hr:Employee)

Misleading evidence — Treating AccessGrant.revoked_on as temporary suspension or restoration tracking; assuming unconstrained string hr:Employee.employment_status captures extended-leave duration or policy eligibility; inferring privilege tier from AccessGrant.resource

Pack coverage — Unsupported: hr:Employee has no defined leave-of-absence enum, leave start/end/duration, or extended-leave classification; security:AccessGrant has no privilege tier, no suspended lifecycle state distinct from revoked_on, and no restoration-tracking record or workflow writer.

## support

### C1. Queue Triage, Routing & SLA Control

**SUP-TKT-11 · Historical account support & SLA attainment**

> Over the past 12 months, how many high-severity tickets did customer X file, what was actual SLA attainment, and what hurt most?

Required evidence — support.supportticket.recorded -> support:SupportTicket(ticket_id,account,summary,opened_on,closed_on); support:ESCALATED_TO -> incops:R01Incident(severity,resolution_summary,confirmed_root_cause)

Misleading evidence — Do not use incops:R01Incident.severity as a substitute for SupportTicket severity across all customer tickets; do not approximate SLA attainment from opened_on and closed_on alone without SLA targets and pause rules

Pack coverage — Partially unsupported cross-pack handoff (support->sales): SupportTicket has account, summary, opened_on, closed_on, but lacks severity, SLA targets/clock pauses/attainment, impact/root-cause categorization, Customer/Account seed, time-windowed aggregation plugin, and any link to sales; bespoke SLA storage and duplicate/Slack counting rules are also unresolved.

### C2. Cross-Domain Escalation & Handoff

**SUP-TKT-12 · Repeat-defect & escalation-driver trend**

> Which product modules or lingering bugs drove the most escalations and engineering interrupts last quarter?

Required evidence — support:SupportTicket -> support:ESCALATED_TO -> incops:R01Incident(service) -> incops:ASSOCIATED_DEPLOYMENT -> pdlc:Deployment -> pdlc:DEPLOYED_TO/DEPLOYS -> pdlc:Component(kind)/Change -> pdlc:IMPLEMENTS -> pdlc:WorkItem(work_type=bug)

Misleading evidence — Do not assume the indirect incident-deployment chain(ESCALATED_TO->ASSOCIATED_DEPLOYMENT->DEPLOYS->IMPLEMENTS) covers non-deployment bug escalations or all product modules; do not equate incops:R01Incident with pdlc:Incident(AFFECTS->Component,ATTRIBUTED_TO->WorkItem)

Pack coverage — Partially unsupported cross-pack handoff (support->pdlc): no direct edge links support:SupportTicket to pdlc:Component or pdlc:WorkItem(bug), and incops:R01Incident has no edge to pdlc:Incident, pdlc:Component, or pdlc:WorkItem (only to pdlc:Deployment via ASSOCIATED_DEPLOYMENT); no engineering-interrupt tracking or quarterly aggregation/ranking plugin exists.

### C3. Resolution Quality & Overlooked Channels

**SUP-TKT-13 · Known-issue & prior-resolution match**

> Has this SSO login error been reported before, and what resolved it last time?

Required evidence — historical resolved tickets symptom/error text and product area recorded resolution or workaround notes

Misleading evidence — Similar title alone as evidence a prior remedy resolved the present fault.

Pack coverage — No verified symptom-matching route or linkage from earlier fix to current case.

### Cross-Domain Escalation & Handoff

**SUP-TKT-04 · Defect escalation tracking**

> Which customer tickets wait on a linked engineering bug, what release targets the fix, and was any silently deprioritized?

Required evidence — support:SupportTicket(ticket_id,closed_on); pdlc:WorkItem(tracker,external_key,work_type,priority,milestone), pdlc:IMPLEMENTS(Change->WorkItem), pdlc:Release(repo,version), pdlc:INCLUDES(Release->Change via pdlc.release.published), pdlc:trace

Misleading evidence — Do not use support:ESCALATED_TO(SupportTicket->incops:R01Incident) or sales:LINKED_CHANGE(R01Deal->pdlc:Change) as a SupportTicket-to-pdlc:WorkItem link; do not treat pdlc.release.published(pdlc:INCLUDES) as a planned/target release or declared WorkItem.priority/milestone as populated fields

Pack coverage — Partially unsupported cross-pack handoff (support->pdlc): support does not require pdlc and has no edge linking SupportTicket to pdlc:WorkItem(work_type=bug) or 'waiting on engineering' state; in pdlc, WorkItem.priority and WorkItem.milestone have missing projection writers in pdlc.ticket.created/updated/closed, no priority-change history exists to detect silent deprioritization, and pdlc:Release only records published releases.

**SUP-TKT-05 · Multi-account symptom clustering & incident trigger**

> Are these incoming tickets across multiple customers actually an undeclared production incident requiring Incident Ops?

Required evidence — support.supportticket.recorded -> support:SupportTicket(ticket_id,account,summary,opened_on); support.escalated_to.recorded -> support:ESCALATED_TO(SupportTicket->incops:R01Incident); incops.incident.opened -> incops:R01Incident(scope,incident_key,service,severity)

Misleading evidence — Do not use support:ESCALATED_TO or incops:R01Incident to detect undeclared incidents (they only represent already-opened/linked incidents); do not substitute pdlc:Incident(pdlc.incident.detected) for incops:R01Incident

Pack coverage — Unsupported cross-pack handoff trigger (support->incops): support:SupportTicket has no text_fields, embed_fields, severity, service/product_area, or symptom taxonomy, and no clustering or spike-detection plugin exists; paging threshold and Tier-3 bug vs production incident boundary also require domain-owner clarification.

**SUP-TKT-06a · Active-incident ticket linkage lookup**

> Which incident was this support ticket escalated to?

Required evidence — Open tickets linked to active incident ID

Misleading evidence — A similar incident_key from a different scope.

Pack coverage — SupportTicket.ticket_id → ESCALATED_TO → incops:R01Incident supports a single ticket-to-incident lookup. Enumerating all tickets from the incident needs separately verified inbound scope.

**SUP-TKT-06b · Impacted-customer incident update delivery check**

> Which affected customers received the incident update?

Required evidence — Outbound customer message logs compared against latest incident update timestamp

Misleading evidence — An incident update as proof that every customer received it.

Pack coverage — Requires message deliveries or acknowledgements per affected customer.

**SUP-TKT-07 · VIP & renewal-risk escalation alert**

> Which strategic or up-for-renewal accounts carry unresolved high-severity escalations Sales/CSM must know about?

Required evidence — support:SupportTicket(ticket_id,account,closed_on) -> support:ESCALATED_TO -> incops:R01Incident(scope,incident_key,severity,status); sales:R01Deal(scope,deal_key,account,stage,outcome,amount_usd,final_amount_usd)

Misleading evidence — Do not assume string equality on SupportTicket.account and sales:R01Deal.account is a graph edge; do not treat sales:R01Deal.stage/amount_usd as strategic-tier or renewal-date fields; do not treat incops:R01Incident.severity as coverage for unescalated high-severity support tickets

Pack coverage — Partially unsupported cross-pack handoff (support->sales): no edge links support:SupportTicket or incops:R01Incident to sales:R01Deal; sales:R01Deal lacks renewal_date, strategic/VIP tier, and CSM owner; support:SupportTicket lacks severity and escalation status outside incops:R01Incident; no account-level scan or cross-pack alert intent/plugin exists.

### Queue Triage, Routing & SLA Control

**SUP-TKT-01 · Account & ticket operational lookup**

> What open tickets does customer X have right now, what is their SLA tier, and who owns each?

Required evidence — support.supportticket.recorded -> support:SupportTicket(ticket_id,account,summary,opened_on,closed_on)

Misleading evidence — Do not treat support:SupportTicket.account as a seed key; do not use pdlc:WorkItem(assignees,priority) or pdlc:OWNED_BY or hr:Employee or sales:R01Deal.account as proxy for customer support SLA tier or ticket ownership

Pack coverage — Partially unsupported: support only seeds on support:SupportTicket(ticket_id) (pattern TKT-\d+) with account as an unindexed string and optional closed_on; missing Customer/Account seed and account-listing intent/plugin, missing lifecycle status, missing sla_tier/bespoke contractual SLA store, missing ticket owner/assignee or OWNED_BY edge, and missing user_email/product_area/support_tier alt-start fields.

**SUP-TKT-02 · SLA breach & at-risk triage**

> Which open tickets are nearing or past first-response or resolution SLA, and what is blocking movement?

Required evidence — support.supportticket.recorded -> support:SupportTicket(ticket_id,opened_on,closed_on)

Misleading evidence — Do not compute SLA breaches from support:SupportTicket.opened_on alone without SLA targets or clock-pause state; do not use pdlc:DEPENDS_ON(kind=blocks) on pdlc:WorkItem as support ticket blockers

Pack coverage — Unsupported: no first-response timestamp, SLA tier/deadline/policy, SLA clock-pause events (Pending Customer or Waiting on Engineering), bespoke SLA location, blocker reason/state, or time-threshold scan plugin; SLA clock-pause policy and custom SLA storage are also unresolved ambiguities.

**SUP-TKT-03 · Unassigned, bouncing, or stalled-ticket check**

> Which tickets sit unassigned, bounced across queues, or stalled in 'waiting on engineering' with no update?

Required evidence — support.supportticket.recorded -> support:SupportTicket(ticket_id,account,summary,opened_on,closed_on)

Misleading evidence — Do not use pdlc:completeness(plugin=missing_links), pdlc:WorkItem(assignees,status), or hr:Employee to infer unassigned, bounced, or stalled support tickets

Pack coverage — Unsupported: support:SupportTicket lacks owner/assignee, queue/routing history or bounce events, workflow status ('waiting on engineering'), last-updated timestamp, and any staleness/unassigned-queue query plugin.

### Resolution Quality & Overlooked Channels

**SUP-TKT-08 · Reopened & premature-closure review**

> Which tickets reopened or auto-closed on timeout while the underlying issue remained unresolved?

Required evidence — support.supportticket.recorded -> support:SupportTicket(ticket_id,opened_on,closed_on)

Misleading evidence — Do not infer reopen or auto-close history from SupportTicket.closed_on upserts (overwrites in place without lifecycle transitions or closure reason); do not use pdlc:Change reopen transition(pdlc.change.created only_from=[abandoned]) or pdlc:WorkItem.resolution

Pack coverage — Unsupported: support:SupportTicket has no lifecycle state machine, reopen event/counter, closure reason (auto-closed on timeout vs resolved), or underlying-issue resolution tracking, and ambiguity remains on whether merged duplicates count toward ticket metrics.

**SUP-TKT-09 · Back-channel / untracked escalation capture**

> Are enterprise customers routing urgent issues through shared Slack or AEs without a tracked ticket or SLA clock?

Required evidence — support:SupportTicket(ticket_id,account,summary,opened_on,closed_on); sales:R01Note(scope,note_key,summary,author_role,topic) via generic.note.recorded; sales:R01Handoff(scope,handoff_key,deal_key,summary,from_session,to_session) via generic.handoff.logged

Misleading evidence — Do not treat sales:R01Note or sales:R01Handoff as Slack Connect/DM capture or untracked support-issue detection; do not use pdlc:completeness(plugin=missing_links) to find untracked back-channel issues

Pack coverage — Unsupported: no Slack Connect, DM, or AE-channel ingestion events/nodes exist in any pack, no enterprise customer tier or SLA clock schema exists, and no edge or plugin detects communications lacking a tracked support:SupportTicket; policy ambiguity also exists on whether Slack threads count toward volume/SLA.

**SUP-TKT-10 · Promised workaround & follow-up closure**

> Did support promise a customer a temporary limit override, check-in, or fix notification that hasn't been closed out?

Required evidence — support.supportticket.recorded -> support:SupportTicket(ticket_id,account,summary,opened_on,closed_on)

Misleading evidence — Do not use sales:SalesCommitment(commitment_id,account,promise,signed_on), sales:FULFILLED_BY_RELEASE, or sales intent commitment_delivery (those model signed commercial sales commitments fulfilled by pdlc:Release, not support temporary limit overrides, check-ins, or fix notifications); do not use security:AccessGrant(hr:Employee grants) for customer limit overrides

Pack coverage — Unsupported: support has no workaround, temporary limit override, check-in, follow-up, or customer fix-notification entity/fields/events, and SupportTicket lacks text_fields/embed_fields; ownership of fix-shipped customer notifications (Support vs CSM vs Product) is also an open domain-owner question.
