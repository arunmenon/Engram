# Enterprise Work Inventory: Synthetic Mid-Size B2B SaaS (Proposed Concepts)

Everything below is a proposed concept for a synthetic enterprise, built only from the brief; system names are generic roles, not products.

**Line format:** **Capability**. **O** = operational outcome. **R** = records and relationships needed. **T** = a distinct task (required facts in brackets). **Now / As-of** = what "current" means versus what a point-in-time answer means.

---

## 1. Finance

**Owner:** CFO (Controller for accounting; VP FP&A for planning). **Adjacent families:** Sales (bookings, contracts), Procurement (POs, vendors), HR (payroll, headcount), Customer Support (credits), Legal (contract terms).

### 1.1 General Ledger and Close
*Role/system:* Controller; ERP general ledger. *Lifecycle:* period open → journal → reconcile → review → close → lock → reopen (exception).

- **Journal posting.** O: balanced, approved entries in the correct period. R: journal entry ↔ account, entity, cost centre, preparer, approver, supporting document. T: post an accrual for an unbilled vendor service [amount, period, cost centre, evidence, approver]. Now: the ledger balance including unposted drafts. As-of: the balance as it stood at period lock, excluding later adjustments.
- **Account reconciliation.** O: every balance-sheet account is explained to a subledger or bank. R: account ↔ subledger balance, bank statement, reconciling items, sign-off. T: reconcile cash to the bank statement [statement, ledger balance, outstanding items]. Now: open reconciling items today. As-of: the reconciliation as certified at period end.
- **Period close and lock.** O: books closed on calendar with a checklist complete. R: close task ↔ owner, dependency, period, status. T: confirm close readiness [open tasks, unreconciled accounts, pending approvals]. Now: live checklist status. As-of: which tasks were complete when the lock was applied.
- **Prior-period adjustment (exceptional).** O: errors in locked periods are corrected with a trace. R: adjustment ↔ original entry, reason, approver, restated report. T: correct a misclassified expense from a closed quarter [original entry, corrected coding, materiality, approval]. Now: the restated figure. As-of: the figure as originally reported, which must stay retrievable.

### 1.2 Order-to-Cash
*Role/system:* Billing operations and revenue accountant; billing system plus ERP receivables. *Lifecycle:* contract → invoice → payment → recognition → renewal, credit or write-off.

- **Invoicing.** O: accurate invoices issued on schedule. R: invoice ↔ customer, contract, subscription, price, tax, billing contact. T: issue a mid-term upgrade invoice [contract amendment, effective date, proration rule, price]. Now: the subscription's current price. As-of: the price and terms in force on the invoice date.
- **Revenue recognition.** O: revenue recognised according to delivery of obligations. R: contract ↔ performance obligation, schedule, deferred balance, invoice. T: rebuild a schedule after a contract modification [old schedule, modification date, new term and value]. Now: remaining deferred revenue. As-of: revenue recognised through a given period under the schedule then in force.
- **Collections and dunning.** O: overdue receivables reduced. R: invoice ↔ payment, due date, dunning step, dispute, account owner. T: decide whether to escalate an overdue account [aging, open disputes, promised-pay date, open support cases]. Now: today's open balance. As-of: aging at month end, ignoring payments received afterwards.
- **Credits, refunds and write-offs (exceptional; shared with Support).** O: customer adjustments are approved and traceable. R: credit memo ↔ invoice, reason, originating case or incident, approver. T: issue a service credit after an outage [contract credit terms, incident duration, affected invoice, approval]. Now: unapplied credit balance. As-of: the credit terms in the contract version valid during the outage.

### 1.3 Accounts Payable and Expenses
*Role/system:* AP lead; ERP payables and expense tool. *Lifecycle:* invoice received → matched → approved → scheduled → paid → voided or disputed.

- **Invoice matching (shared with Procurement).** O: only valid vendor invoices are paid. R: vendor invoice ↔ PO, receipt, vendor, tolerance, approver. T: resolve a price-mismatch hold [PO line, receipt, invoice line, tolerance]. Now: current match status. As-of: the PO version approved when the invoice was received.
- **Payment run.** O: vendors paid on terms without duplicates. R: payment ↔ invoice, vendor bank details, batch, approver. T: release the weekly batch [due invoices, verified bank details, cash position, approvals]. Now: bank details on file today. As-of: the bank details used for a past payment, which matters for fraud investigation.
- **Expense reimbursement.** O: employee spend reimbursed within policy. R: expense report ↔ employee, receipt, policy rule, manager, cost centre. T: approve an over-limit expense [policy limit, receipt, justification, approver authority]. Now: the current policy. As-of: the policy in effect on the spend date.

### 1.4 Planning and Metrics
*Role/system:* FP&A; planning tool fed by ERP, CRM and HR system. *Lifecycle:* budget → forecast → actuals → variance → reforecast.

- **Budget and headcount plan (shared with HR).** O: approved spend and hiring envelope per department. R: budget line ↔ cost centre, position, plan version, owner. T: check whether a requisition is funded [position, budget version, committed spend]. Now: the latest reforecast. As-of: the originally approved budget version.
- **Variance analysis.** O: explained differences between plan and actuals. R: actual ↔ budget line, driver, commentary. T: explain a cloud-cost overrun [actuals, budget, usage driver, owning team]. Now: month-to-date actuals. As-of: closed-period actuals against the plan version of that period.
- **Recurring-revenue metrics (shared with Sales).** O: one agreed recurring-revenue, churn and retention figure. R: subscription ↔ customer, contract, movement type (new, expansion, contraction, churn). T: produce a quarter-end recurring-revenue bridge [opening balance, movements, effective dates]. Now: active subscriptions today. As-of: subscriptions active on the snapshot date, unaffected by later backdated changes.

### 1.5 Treasury, Tax and Audit
*Role/system:* Treasurer or tax lead; bank portals, tax engine, control repository. *Lifecycle:* position → file or attest → evidence → remediate.

- **Cash positioning.** O: sufficient liquidity known daily. R: bank account ↔ balance, forecast inflow and outflow, entity. T: confirm cover for payroll [balances, payroll amount, expected receipts]. Now: today's balances. As-of: the cash position on a reporting date.
- **Indirect tax determination.** O: correct tax charged and filed. R: invoice line ↔ jurisdiction, customer tax status, rate, exemption certificate. T: validate a customer's exemption [certificate, validity dates, jurisdiction]. Now: the current rate and status. As-of: the rate and exemption valid on the invoice date.
- **Audit evidence.** O: controls demonstrably operated. R: control ↔ evidence, period, performer, exception. T: supply evidence of a quarterly access review of the ERP [reviewer, user list at review date, decisions]. Now: the current control design. As-of: evidence that the control operated in the audited period.

**Gaps:** no single contract record across CRM, billing and ERP; usage-based billing data ownership is undefined. **Shared ownership:** credits (Finance and Support), recurring-revenue definition (Finance and Sales), vendor bank data (Finance and Procurement). **Owner questions:** Who approves reopening a locked period? Which system is authoritative for contract effective dates?

---

## 2. Procurement

**Owner:** Head of Procurement (reports to CFO or COO). **Adjacent families:** Finance (payables, budget), Security (vendor risk), Legal (contracts), Software Delivery (tooling and cloud spend), HR (contractors).

### 2.1 Intake and Sourcing
*Role/system:* requester and buyer; intake or procure-to-pay tool. *Lifecycle:* request → triage → sourcing → selection → approval.

- **Purchase request intake.** O: every purchase is routed and approved before commitment. R: request ↔ requester, cost centre, budget line, category, approver chain. T: route a new software request [amount, category, data handled, budget availability]. Now: current approval status. As-of: the approval matrix in force when the request was approved.
- **Vendor selection.** O: a defensible choice of supplier. R: sourcing event ↔ candidates, quotes, evaluation scores, decision. T: compare three quotes [requirements, pricing, terms, risk rating]. Now: the open evaluation. As-of: the quotes and scores at decision time, for audit.
- **Emergency purchase (exceptional).** O: urgent need met with retrospective control. R: request ↔ exception reason, approver, after-the-fact PO. T: regularise a purchase made without a PO [invoice, justification, approver, budget]. Now: unregularised exceptions. As-of: who had authority to grant the exception on that date.

### 2.2 Vendor Management
*Role/system:* vendor manager; vendor master in ERP plus risk register. *Lifecycle:* onboard → assess → active → review → offboard.

- **Vendor onboarding.** O: only verified vendors can be paid. R: vendor ↔ legal entity, tax ID, bank details, contacts, owner. T: verify a bank-detail change [request source, callback confirmation, previous details]. Now: active vendor data. As-of: vendor data at the time of a past payment.
- **Vendor risk assessment (shared with Security).** O: vendors handling data meet security requirements. R: vendor ↔ assessment, data categories, findings, review date. T: decide whether a vendor needs reassessment [last review date, scope change, data handled]. Now: current risk rating. As-of: the rating when the contract was signed.
- **Vendor performance and offboarding.** O: underperformers are addressed and exits are clean. R: vendor ↔ service-level results, issues, contract, access grants. T: offboard a vendor [open POs, access to revoke, data-return obligations]. Now: open obligations. As-of: service-level performance over the last contract term.

### 2.3 Contracts and Renewals
*Role/system:* contract manager; contract repository. *Lifecycle:* draft → negotiate → sign → active → amend → renew or terminate.

- **Contract record management.** O: terms are findable and enforceable. R: contract ↔ vendor, amendments, term, notice period, owner, price schedule. T: answer what cancellation notice applies [contract, latest amendment, notice clause]. Now: terms after all amendments. As-of: terms in force on a disputed date.
- **Renewal management.** O: no unwanted auto-renewals. R: contract ↔ renewal date, notice deadline, usage, business owner. T: prepare a renewal decision [usage, price change, alternatives, notice deadline]. Now: upcoming deadlines. As-of: licences held and used at the last renewal.
- **Licence and subscription tracking (shared with IT/Security).** O: spend matches actual use. R: licence ↔ contract, assigned user, last use. T: reclaim unused seats [assignments, last-use dates, employment status]. Now: current assignments. As-of: seat count on the true-up date.

### 2.4 Purchase Orders and Receiving
*Role/system:* buyer; ERP purchasing. *Lifecycle:* PO created → approved → sent → received → invoiced → closed.

- **PO issuance and change.** O: commitments recorded before spend. R: PO ↔ request, vendor, lines, approver, change history. T: raise a change order [original PO, new amount, reason, re-approval threshold]. Now: open commitment. As-of: the PO version at invoice receipt.
- **Receipt confirmation.** O: payment only for delivered goods or services. R: receipt ↔ PO line, receiver, date, quantity or milestone. T: confirm a services milestone [statement of work, deliverable evidence, acceptor]. Now: unreceived lines. As-of: what had been received at period end, for accruals.

**Gaps:** purchases made by card or expense report bypass intake; free-tier tools adopted without contracts are invisible. **Shared ownership:** vendor risk (Security), invoice matching (Finance), contract terms (Legal). **Owner questions:** Who owns the vendor master when Finance and Procurement both edit it? What threshold triggers security review?

---

## 3. Human Resources

**Owner:** Chief People Officer. **Adjacent families:** Finance (payroll cost, headcount plan), Security (access lifecycle), Procurement (contractors, benefit vendors), Legal (employment law), all managers.

### 3.1 Talent Acquisition
*Role/system:* recruiter and hiring manager; applicant tracking system. *Lifecycle:* requisition → sourcing → interview → offer → accept → hire or close.

- **Requisition management.** O: only approved, funded roles are opened. R: requisition ↔ position, budget line, hiring manager, level, location. T: open a backfill [departing employee, position, budget confirmation]. Now: open requisitions. As-of: approved headcount at plan date.
- **Candidate pipeline.** O: timely, fair progression of candidates. R: candidate ↔ application, stage, interviewer feedback, requisition. T: summarise feedback for a hiring decision [scorecards, role criteria, interviewers]. Now: the current stage. As-of: the stage history, used for time-to-hire and fairness review.
- **Offer management.** O: compliant offers within compensation bands. R: offer ↔ candidate, level, band, approver, start date. T: approve an above-band offer [band, proposed pay, justification, approver]. Now: the current band. As-of: the band in effect when the offer was made.

### 3.2 Employee Records and Lifecycle
*Role/system:* HR operations; HR information system (authoritative for worker identity). *Lifecycle:* pre-hire → onboard → active → change → leave → terminate → rehire.

- **Onboarding (shared with Security and IT).** O: new hire productive on day one. R: worker ↔ position, manager, start date, equipment, access bundle. T: trigger day-one provisioning [start date, role, location, manager]. Now: pending onboarding tasks. As-of: what access was requested at hire.
- **Job and organisation change.** O: accurate reporting lines and job data. R: worker ↔ position, manager, department, effective-dated job record. T: process a transfer [new position, effective date, approvals, access implications]. Now: the current manager and department. As-of: the manager on a past date, needed for approval audits and review history.
- **Offboarding (shared with Security, Finance, IT).** O: clean exit with access removed and final pay correct. R: worker ↔ termination date, reason, assets, access, final pay items. T: run an involuntary termination [effective time, access cut-off timing, asset list, final pay rules]. Now: open offboarding tasks. As-of: employment status at the exact time of an event under investigation.
- **Contractor and contingent workers (shared with Procurement).** O: non-employees are tracked with end dates. R: contractor ↔ vendor, sponsor, statement of work, end date, access. T: extend a contractor [sponsor approval, contract amendment, new end date]. Now: active contractors. As-of: who sponsored the contractor at a given time.

### 3.3 Compensation, Payroll and Benefits
*Role/system:* compensation and payroll specialists; payroll system and benefits provider. *Lifecycle:* plan → change → calculate → approve → pay → correct.

- **Payroll processing (shared with Finance).** O: accurate, on-time pay. R: pay run ↔ worker, salary, deductions, time off, tax jurisdiction. T: validate a pay run [changes since last run, new hires, leavers, variances]. Now: the current salary. As-of: the salary effective during the pay period.
- **Compensation review cycle.** O: merit and equity changes within budget. R: proposal ↔ worker, band, rating, budget pool, approver. T: check a manager's proposals against the pool [pool, proposals, eligibility]. Now: draft proposals. As-of: compensation before and after the cycle's effective date.
- **Retroactive pay correction (exceptional).** O: past errors are repaid correctly. R: correction ↔ original pay run, effective date, reason. T: compute back pay for a late-entered raise [effective date, old and new rate, affected periods]. Now: the corrected record. As-of: what was actually paid in each past period.
- **Benefits and leave.** O: correct enrolment and leave balances. R: worker ↔ plan, dependants, leave request, balance, policy. T: approve extended leave [policy, eligibility, balance, jurisdiction]. Now: current balance. As-of: balance and eligibility on the leave start date.

### 3.4 Performance, Learning and Employee Relations
*Role/system:* HR business partner; performance tool, learning system, restricted case file. *Lifecycle:* goal → review → calibrate → outcome; case open → investigate → resolve.

- **Performance cycle.** O: completed, calibrated reviews. R: review ↔ worker, reviewer, period, rating, goals. T: identify overdue reviews [cycle, assignments, completion status]. Now: the cycle in progress. As-of: the rating and reviewer for a past cycle, even after a manager change.
- **Mandatory training (shared with Security).** O: required training completed. R: assignment ↔ worker, course, due date, completion. T: report non-completion of security training [population, due dates, completions]. Now: currently overdue. As-of: completion status on the audit date.
- **Employee relations case (exceptional, restricted).** O: complaints handled fairly and confidentially. R: case ↔ parties, allegations, evidence, outcome, access list. T: open an investigation [complaint, parties, policy, investigator without conflict]. Now: open cases. As-of: the policy and reporting lines at the time of the alleged conduct.

**Gaps:** contractors often sit outside the HR system; skills data is not maintained. **Shared ownership:** onboarding and offboarding (Security, IT), headcount (Finance), payroll accounting (Finance). **Owner questions:** Is the HR system or the identity provider the trigger of record for access removal? Who may see employee-relations data?

---

## 4. Security

**Owner:** Chief Information Security Officer. **Adjacent families:** HR (identity lifecycle), Software Delivery (secure development, vulnerabilities), Incident Operations (shared response), Procurement (vendor risk), Sales and Support (customer assurance), Legal (privacy).

### 4.1 Identity and Access
*Role/system:* identity team; identity provider and access-request workflow. *Lifecycle:* request → approve → provision → review → revoke.

- **Access provisioning.** O: least-privilege access granted with approval. R: grant ↔ identity, role, system, approver, justification, expiry. T: approve production database access [requester role, justification, data sensitivity, duration]. Now: current entitlements. As-of: who had access to a system on a past date.
- **Access review.** O: periodic certification removes stale access. R: review ↔ system, reviewer, entitlement snapshot, decisions. T: run a quarterly review of privileged roles [snapshot, managers, last use]. Now: live entitlements. As-of: the snapshot reviewed, which must be frozen.
- **Joiner, mover, leaver enforcement (shared with HR).** O: access tracks employment state. R: identity ↔ worker record, status, accounts. T: find accounts still active after termination [termination list, account states, cut-off times]. Now: orphaned accounts now. As-of: the delay between termination and revocation.
- **Emergency access (exceptional).** O: urgent privileged access is time-limited and logged. R: emergency grant ↔ incident, approver, session log, expiry. T: review an emergency session after use [session log, incident, actions taken]. Now: active emergency grants. As-of: what was done during the session.

### 4.2 Detection and Security Incident Response
*Role/system:* security operations analyst; log analytics and case tool. *Lifecycle:* alert → triage → investigate → contain → eradicate → recover → lessons.

- **Alert triage.** O: true threats separated from noise quickly. R: alert ↔ rule, asset, identity, severity, case. T: triage an impossible-travel sign-in [sign-in events, device, user travel, prior alerts]. Now: the open queue. As-of: the events and rule version at alert time.
- **Security incident handling (shared with Incident Operations).** O: contained incident with preserved evidence. R: case ↔ timeline, affected assets and data, actions, evidence custody. T: scope a compromised credential [credential, access logs, systems reached, time window]. Now: containment status. As-of: what the credential could reach during the exposure window.
- **Breach notification decision (exceptional; shared with Legal and Support).** O: timely, lawful notification. R: incident ↔ data categories, affected customers, contract and legal deadlines. T: determine who must be notified [affected tenants, contract clauses, jurisdiction, discovery time]. Now: notification status. As-of: the facts known at each decision point.

### 4.3 Vulnerability and Asset Management
*Role/system:* vulnerability manager; scanners and asset inventory. *Lifecycle:* discover → assess → assign → remediate → verify → accept (exception).

- **Asset inventory.** O: every asset known with an owner. R: asset ↔ owner team, environment, data classification, service. T: find the owner of an unrecognised host [host identifiers, cloud account, deployment record]. Now: live assets. As-of: assets that existed on a past date, given that cloud resources are short-lived.
- **Vulnerability remediation (shared with Software Delivery).** O: findings fixed within policy timeframes. R: finding ↔ asset, severity, due date, ticket, fix deployment. T: report overdue critical findings [findings, policy deadlines, owners]. Now: open findings. As-of: exposure on the date a vulnerability was disclosed.
- **Risk acceptance (exceptional).** O: unfixed risk is consciously accepted and time-boxed. R: exception ↔ finding, justification, approver, expiry, compensating control. T: renew an expiring exception [original rationale, current exposure, approver]. Now: active exceptions. As-of: whether an exception was valid at audit time.

### 4.4 Governance, Risk and Compliance
*Role/system:* compliance lead; policy and control repository. *Lifecycle:* policy → control → test → evidence → audit → remediate.

- **Policy management.** O: current, acknowledged policies. R: policy ↔ version, owner, effective date, acknowledgement. T: publish a revised policy [changes, approver, effective date, audience]. Now: the current version. As-of: the version in effect when an event occurred.
- **Control testing and audit.** O: certification maintained. R: control ↔ test, evidence, period, finding, remediation. T: collect change-management evidence for a sample [sampled changes, approvals, deployment records]. Now: control status. As-of: operation of the control throughout the audit period.
- **Customer security assurance (shared with Sales).** O: questionnaires answered accurately. R: questionnaire ↔ answer library, evidence, opportunity, approver. T: answer a prospect's questionnaire [approved answers, current certifications, exceptions]. Now: the current posture. As-of: what was stated to a customer at signing.
- **Privacy and data-subject requests (shared with Legal and Support).** O: requests met within the legal deadline. R: request ↔ subject, systems holding data, deadline, response. T: fulfil a deletion request [identity verification, data locations, retention holds]. Now: open requests. As-of: the data held at request time.

**Gaps:** unsanctioned applications and machine identities are unowned; log retention limits historical questions. **Shared ownership:** leaver process (HR), vulnerabilities (Delivery), incidents (Incident Operations), vendor risk (Procurement). **Owner questions:** Who declares a security incident versus an operational one? Who owns customer-facing breach communication?

---

## 5. Customer Support

**Owner:** VP Customer Support. **Adjacent families:** Sales and Customer Success (accounts, renewals), Software Delivery (defects), Incident Operations (outages), Finance (credits, billing questions), Security (data requests, reports).

### 5.1 Case Management
*Role/system:* support agent; ticketing system. *Lifecycle:* new → triaged → in progress → waiting → solved → closed → reopened.

- **Intake and triage.** O: cases correctly classified and routed. R: case ↔ contact, account, entitlement, product area, priority. T: set priority on a new case [reported impact, customer plan, entitlement, similar open cases]. Now: current priority and assignee. As-of: the priority history, because response targets depend on it.
- **Case resolution.** O: the customer's problem solved with a recorded cause. R: case ↔ conversation, diagnostics, knowledge article, linked defect. T: draft a reply for a known issue [symptoms, matching article, product version, workaround]. Now: latest case state. As-of: the product version and configuration when the problem occurred.
- **Reopen and repeat contact (historical).** O: recurring problems are recognised. R: case ↔ prior cases, account, root-cause code. T: summarise an account's past six months of cases [cases, themes, resolutions]. Now: open cases. As-of: the complete history, including closed and merged cases.

### 5.2 Entitlements and Service Levels
*Role/system:* support operations; ticketing plus contract data from CRM. *Lifecycle:* entitlement defined → clock running → paused → met or breached.

- **Entitlement verification (shared with Sales).** O: service matches what was purchased. R: account ↔ contract, support plan, valid dates, named contacts. T: confirm whether a customer has round-the-clock support [contract, plan, dates]. Now: the plan today. As-of: the plan on the date the case was opened.
- **Service-level tracking.** O: response and resolution targets met. R: case ↔ target policy, timers, pauses, breach event. T: list cases about to breach [timers, priority, business hours, assignee]. Now: time remaining. As-of: whether a past case met the target under the policy then in force.
- **Service-level reporting and credits (shared with Finance).** O: accurate customer reports and credits owed. R: account ↔ cases, breaches, uptime, credit terms. T: prepare a quarterly service review [cases, breaches, uptime, credits]. Now: quarter-to-date. As-of: the closed quarter as reported.

### 5.3 Escalation
*Role/system:* escalation manager and senior engineers; ticketing linked to issue tracker. *Lifecycle:* escalated → accepted → investigated → fix or workaround → de-escalated.

- **Engineering escalation (shared with Software Delivery).** O: defects reach engineers with enough evidence. R: case ↔ defect ticket, reproduction steps, logs, affected accounts. T: escalate a suspected defect [reproduction, version, impact, number of customers]. Now: defect status. As-of: which release contained the fix and when the customer received it.
- **Customer escalation (exceptional; shared with Sales).** O: at-risk relationships are managed. R: escalation ↔ account, executive sponsor, action plan, renewal date. T: brief an executive before a customer call [case history, incidents, contract value, commitments made]. Now: open actions. As-of: commitments previously made to the customer.
- **Incident-linked case handling (shared with Incident Operations).** O: consistent messaging during outages. R: case ↔ incident, affected service, status update. T: bulk-update cases tied to an incident [incident, linked cases, approved wording]. Now: incident status. As-of: which customers were affected during the incident window.

### 5.4 Knowledge and Customer Voice
*Role/system:* knowledge manager; knowledge base and survey tool. *Lifecycle:* draft → review → publish → revise → retire.

- **Knowledge maintenance.** O: accurate self-service content. R: article ↔ product version, owner, linked cases, review date. T: flag articles made stale by a release [release notes, articles, feature mapping]. Now: the published version. As-of: the article version a customer was sent.
- **Satisfaction and feedback.** O: measured satisfaction with follow-up on poor scores. R: survey ↔ case, agent, account, score, comment. T: follow up on a low score [case, comment, account context]. Now: rolling score. As-of: the score for a fixed period.
- **Product feedback routing (shared with product management).** O: customer demand reaches the roadmap. R: feedback ↔ account, feature request, revenue weight. T: quantify demand for a feature [requests, accounts, contract value]. Now: open requests. As-of: demand at the time of a prioritisation decision.

**Gaps:** conversations in chat, email and shared channels are not all captured as cases; no reliable link from case to product telemetry. **Shared ownership:** credits (Finance), defect priority (Delivery), incident communications (Incident Operations), renewals at risk (Sales). **Owner questions:** Who decides a goodwill credit? Whose priority wins when support priority and engineering severity disagree?

---

## 6. Incident Operations

**Owner:** Head of Site Reliability or Operations (incident commander on rotation). **Adjacent families:** Software Delivery (changes, fixes), Security (security incidents), Customer Support (customer impact), Sales and Customer Success (key accounts), Finance (credits), Legal (contract obligations).

### 6.1 Detection and On-Call
*Role/system:* on-call engineer; monitoring and paging system. *Lifecycle:* signal → alert → page → acknowledge → resolve or escalate.

- **Monitoring and alerting.** O: customer-affecting faults detected before customers report them. R: alert ↔ service, rule, threshold, runbook, owning team. T: tune a noisy alert [firing history, actionability, service objective]. Now: currently firing alerts. As-of: the rule and threshold when an alert fired or failed to fire.
- **On-call scheduling.** O: every service has a reachable responder. R: schedule ↔ service, person, rotation, override, escalation policy. T: fill a coverage gap [schedule, leave records, eligible responders]. Now: who is on call now. As-of: who was on call at incident start.
- **Paging and escalation.** O: pages acknowledged within target. R: page ↔ alert, responder, acknowledgement time, escalation step. T: review a missed page [page log, schedule, contact methods]. Now: unacknowledged pages. As-of: the acknowledgement timeline.

### 6.2 Incident Response
*Role/system:* incident commander; incident management tool and chat channel. *Lifecycle:* declared → triaged → mitigating → mitigated → resolved → closed.

- **Declaration and severity.** O: the right response level started quickly. R: incident ↔ severity, affected services, commander, start time. T: classify severity [customer impact, scope, service objectives, data risk]. Now: current severity. As-of: the severity at each stage, because it changes during an incident.
- **Coordination and mitigation.** O: service restored with roles clear. R: incident ↔ timeline, roles, actions, related changes, runbooks. T: identify the likely triggering change [incident start, recent deployments, configuration changes, dependencies]. Now: mitigation status. As-of: the system state and deployed versions at incident start.
- **Major incident and disaster recovery (exceptional).** O: recovery within recovery objectives. R: incident ↔ recovery plan, backups, executive contact, vendor escalation. T: decide a regional failover [replication state, data-loss exposure, runbook, authority]. Now: recovery progress. As-of: the last consistent recovery point.
- **Third-party outage (exceptional; shared with Procurement).** O: vendor-caused impact managed and claimed. R: incident ↔ vendor, vendor status, contract service terms. T: assemble a vendor credit claim [outage window, contract terms, impact evidence]. Now: vendor status. As-of: the contract terms during the outage.

### 6.3 Stakeholder Communication
*Role/system:* communications lead; status page and support tooling. *Lifecycle:* draft → approve → publish → update → final.

- **Status page and customer notices (shared with Support).** O: timely, accurate public updates. R: update ↔ incident, affected components, approver, publication time. T: draft an update [confirmed impact, mitigation, next update time]. Now: the live status. As-of: what was published at each time.
- **Impact assessment (shared with Sales, Support, Finance).** O: known list of affected customers and obligations. R: incident ↔ tenants, service terms, cases, credits. T: list customers who breached contractual uptime this month [downtime per tenant, contract thresholds]. Now: the running estimate. As-of: the final impact figure once the incident is closed.

### 6.4 Learning and Reliability
*Role/system:* reliability engineer; review documents, issue tracker, service catalogue. *Lifecycle:* review drafted → reviewed → actions tracked → verified.

- **Post-incident review.** O: causes understood without blame. R: review ↔ incident, timeline, contributing factors, actions. T: build a timeline [alerts, chat log, deployments, actions]. Now: draft review. As-of: the facts as known during the incident versus those learned later.
- **Corrective action tracking (shared with Software Delivery).** O: follow-up work is actually finished. R: action ↔ review, owner, due date, linked work item. T: report overdue actions from severe incidents [actions, owners, due dates]. Now: open actions. As-of: whether an action was complete before a recurrence.
- **Service objectives and trend analysis (historical).** O: reliability managed against targets. R: service ↔ objective, measurements, incidents, error allowance. T: report quarterly availability per service [measurements, incident windows, exclusions]. Now: remaining error allowance. As-of: the closed period's result under the objective then defined.
- **Service catalogue and runbooks.** O: every service has an owner, dependencies and procedures. R: service ↔ owning team, dependencies, runbook, tier. T: find services with no current owner after a reorganisation [catalogue, team list]. Now: current owner. As-of: the owner at the time of an incident.

**Gaps:** incidents handled informally in chat are never declared; customer impact per tenant is often estimated. **Shared ownership:** security incidents (Security), customer communications (Support), corrective actions (Delivery). **Owner questions:** Who has authority to declare a major incident or a failover? Who approves external wording?

---

## 7. Sales

**Owner:** Chief Revenue Officer (Sales Operations for process and data). **Adjacent families:** Marketing (leads), Finance (billing, revenue, commissions), Legal (contracts), Customer Support and Customer Success (post-sale), Security (assurance), product management (roadmap).

### 7.1 Lead and Account Management
*Role/system:* sales development and account executives; CRM. *Lifecycle:* lead → qualified → converted or disqualified; account prospect → customer → former customer.

- **Lead qualification.** O: sales time spent on real prospects. R: lead ↔ source, company, contact, score, owner. T: qualify an inbound lead [company size, need, existing account match, consent]. Now: current status and owner. As-of: the source and campaign at creation, for attribution.
- **Account and contact data.** O: one trustworthy customer record. R: account ↔ parent company, contacts, owner, territory, contracts. T: merge duplicate accounts [matching identifiers, open opportunities, linked contracts and cases]. Now: the current hierarchy. As-of: the account owner on the date a deal closed.
- **Territory and assignment.** O: clear, fair ownership. R: territory ↔ rule, representative, accounts, effective dates. T: reassign accounts after a departure [territory rules, open opportunities, quota impact]. Now: the current owner. As-of: the owner at booking, which decides commission.

### 7.2 Opportunity and Forecast
*Role/system:* account executive and sales manager; CRM. *Lifecycle:* open → stages → commit → closed won or lost.

- **Opportunity management.** O: deals progressed with accurate data. R: opportunity ↔ account, contacts, products, amount, stage, close date. T: prepare a deal review [stage history, next steps, stakeholders, risks]. Now: the current stage and amount. As-of: the stage and amount at an earlier forecast date.
- **Forecasting.** O: a reliable quarterly number. R: forecast ↔ opportunities, category, submitter, snapshot. T: explain forecast movement since last week [two snapshots, changed deals]. Now: the live pipeline. As-of: frozen weekly snapshots, which are the only way to answer what was forecast.
- **Win and loss analysis (historical).** O: learning from outcomes. R: closed opportunity ↔ reason, competitor, cycle length. T: analyse losses to one competitor [closed-lost deals, reasons, segments]. Now: not applicable. As-of: the closed outcomes over a fixed period.

### 7.3 Quote to Contract
*Role/system:* deal desk; quoting tool and contract repository. *Lifecycle:* quote → approval → negotiation → signature → booking → handoff.

- **Quoting and pricing.** O: accurate quotes within pricing policy. R: quote ↔ opportunity, price book, products, discount, term. T: build a renewal quote with uplift [current contract, price book, uplift rule]. Now: the current price book. As-of: the price book version the quote used.
- **Discount and non-standard approval (exceptional; shared with Finance and Legal).** O: exceptions consciously approved. R: approval ↔ quote, discount level, non-standard terms, approver chain. T: route a deep-discount request [discount, margin, approval matrix, precedent]. Now: pending approvals. As-of: the matrix and approver authority at approval time.
- **Contract execution and booking (shared with Finance).** O: signed contract correctly booked for billing. R: contract ↔ order form, signatories, start date, products, billing terms. T: validate a booking [signed document, quote match, start date, purchase order from customer]. Now: active contract. As-of: the terms as signed, before amendments.
- **Sales-to-delivery handoff (shared with Support and Customer Success).** O: the customer is onboarded with promises known. R: handoff ↔ account, commitments, contacts, entitlement. T: summarise commitments made during the sale [notes, non-standard terms, promised dates]. Now: open onboarding tasks. As-of: what was promised at signature.

### 7.4 Renewals, Expansion and Compensation
*Role/system:* account manager and sales operations; CRM and commission tool. *Lifecycle:* renewal opened → risk assessed → negotiated → renewed, changed or churned.

- **Renewal management.** O: revenue retained. R: renewal ↔ contract, end date, usage, health signals, open cases. T: assess renewal risk [usage trend, support history, incidents, sponsor changes]. Now: current health. As-of: the health and usage when the last renewal was signed.
- **Expansion and amendment.** O: growth captured correctly mid-term. R: amendment ↔ contract, added products, co-term date. T: quote added seats co-termed to the contract end [contract, seats, proration]. Now: current entitlement. As-of: entitlement before the amendment.
- **Churn and downgrade (exceptional).** O: losses recorded with reasons and clean exit. R: churn record ↔ account, reason, end date, data-return obligation. T: process a non-renewal [notice received date, notice clause, end date, offboarding steps]. Now: accounts under notice. As-of: whether notice arrived within the contract window.
- **Quota and commission (shared with Finance).** O: accurate, trusted variable pay. R: commission ↔ booking, representative, plan, split, clawback. T: resolve a commission dispute [booking date, owner at booking, plan version, split agreement]. Now: the current plan. As-of: the plan and ownership on the booking date.

**Gaps:** verbal or emailed commitments are not on the contract record; partner and reseller deals are inconsistently modelled. **Shared ownership:** booking (Finance), entitlements (Support), assurance answers (Security), renewals (Customer Success, if separate). **Owner questions:** Is the CRM or the billing system authoritative for the customer hierarchy? Does Sales or Customer Success own renewals?

---

## 8. Software Delivery

**Owner:** VP Engineering (with Head of Product for prioritisation). **Adjacent families:** Incident Operations (reliability, changes), Security (secure development), Customer Support (defects), Sales (roadmap commitments), Finance (cloud cost, capitalisation), Procurement (tooling).

### 8.1 Planning and Backlog
*Role/system:* product manager and engineering manager; issue tracker and roadmap tool. *Lifecycle:* idea → refined → committed → in progress → done → released.

- **Roadmap and prioritisation.** O: agreed, explainable priorities. R: initiative ↔ goal, epic, customer requests, owner, target date. T: assess a customer-committed feature date [commitment, scope, capacity, dependencies]. Now: the current roadmap. As-of: the roadmap shared with a customer on a past date.
- **Work item management.** O: work is tracked from request to done. R: work item ↔ epic, assignee, status history, linked code and cases. T: summarise an epic's progress [items, statuses, blockers, scope changes]. Now: current status. As-of: the scope at sprint start versus at the end.
- **Defect management (shared with Support).** O: defects fixed according to impact. R: defect ↔ severity, affected versions, linked cases, fix release. T: prioritise a defect [customer count, severity, workaround, linked revenue]. Now: open defects. As-of: which versions were affected and when the fix shipped.

### 8.2 Build and Review
*Role/system:* engineers; source control and continuous integration. *Lifecycle:* branch → commit → review → merge → build → artefact.

- **Code review.** O: every change is reviewed before merge. R: change request ↔ author, reviewers, approvals, checks, work item. T: verify a merged change had independent approval [change, approvers, author, branch rules]. Now: open reviews. As-of: the branch-protection rules at merge time.
- **Build and test.** O: reproducible, tested artefacts. R: build ↔ commit, test results, artefact, dependencies. T: diagnose a build that fails intermittently [failure history, test, recent changes]. Now: the latest build status. As-of: exactly which commit and dependencies produced a given artefact.
- **Dependency and secret hygiene (shared with Security).** O: no known-vulnerable components or exposed secrets. R: repository ↔ dependency list, finding, secret detection event. T: find all services using a vulnerable library [dependency lists, versions, deployments]. Now: present usage. As-of: which deployed versions contained it during the exposure window.

### 8.3 Release and Change
*Role/system:* release manager or owning team; deployment pipeline, feature-flag service, change record. *Lifecycle:* proposed → approved → deployed → verified → rolled back (exception).

- **Deployment.** O: frequent, safe releases. R: deployment ↔ artefact, environment, deployer, time, change record. T: answer what is running in production for a service [deployments, environment, artefact]. Now: the live version. As-of: the version live at a given moment, which incident analysis depends on.
- **Change approval (shared with Incident Operations and Security).** O: risky changes are assessed and audited. R: change ↔ risk level, approver, window, test evidence. T: approve a change during a freeze [freeze policy, risk, business reason, approver]. Now: scheduled changes. As-of: the approvals attached at deployment time.
- **Rollback and hotfix (exceptional).** O: bad releases reversed quickly. R: rollback ↔ deployment, incident, cause, follow-up. T: decide rollback versus forward fix [impact, data migrations, time to fix]. Now: release health. As-of: the sequence of deployments around the incident.
- **Feature flags and customer rollout (shared with Support and Sales).** O: controlled exposure of features. R: flag ↔ feature, tenant targeting, state history, owner. T: answer whether a customer had a feature enabled when they reported a problem [flag history, tenant, time]. Now: the current flag state. As-of: the flag state at the reported time.
- **Release communication.** O: customers and staff know what changed. R: release note ↔ release, features, fixed defects, audience. T: draft notes for a release [merged items, fixed defects, customer-visible changes]. Now: the upcoming release. As-of: the notes for a past version.

### 8.4 Platform, Environments and Engineering Health
*Role/system:* platform team; cloud accounts, infrastructure definitions, cost tool, metrics. *Lifecycle:* provision → configure → operate → scale → decommission.

- **Environment and infrastructure management.** O: consistent, owned environments. R: resource ↔ service, environment, definition, owner, cost tag. T: find resources that drifted from their definition [definitions, live state, change log]. Now: live configuration. As-of: the configuration before an unrecorded change.
- **Cloud cost management (shared with Finance).** O: spend attributed and controlled. R: cost ↔ resource, tag, team, budget. T: attribute a cost spike [billing data, tags, deployments, usage]. Now: month-to-date spend. As-of: the closed month's allocation.
- **Technical debt and end-of-life (historical).** O: ageing components retired on plan. R: component ↔ version, support end date, dependent services, owner. T: plan a database version upgrade [version, end date, dependents, test coverage]. Now: components past support. As-of: the versions in use when a decision was deferred.
- **Delivery metrics.** O: visible flow and stability trends. R: metric ↔ team, deployments, incidents, lead times. T: report change-failure rate per team [deployments, linked incidents, period]. Now: rolling figures. As-of: fixed-period figures with team membership as it was then.

**Gaps:** emergency changes made directly in production may lack records; ownership of shared libraries and internal tools is often unassigned. **Shared ownership:** vulnerabilities (Security), change risk (Incident Operations), defects (Support), cloud cost (Finance). **Owner questions:** Who can override a release freeze? Does the product or engineering lead own customer-committed dates?

---

## Cross-Domain Summary

**Shared records that need one named owner**

- **Customer or account:** Sales, Finance, Support.
- **Contract and entitlement:** Sales, Finance, Support, Legal.
- **Worker and identity:** HR, Security.
- **Vendor:** Procurement, Finance, Security.
- **Service and owning team:** Delivery, Incident Operations, Security.
- **Change or deployment:** Delivery, Incident Operations.

**End-to-end flows that cross domains**

1. **Lead to cash:** lead → opportunity → quote → contract → invoice → revenue → renewal (Sales, Finance, Support).
2. **Request to pay:** request → risk review → contract → PO → receipt → invoice → payment (Procurement, Security, Finance).
3. **Hire to retire:** requisition → offer → onboarding → access → payroll → change → offboarding (HR, Finance, Security).
4. **Outage to credit:** alert → incident → customer notice → cases → review → credit → corrective action (Incident Operations, Support, Finance, Delivery).
5. **Vulnerability to fix:** finding → work item → change → deployment → verification, or risk acceptance (Security, Delivery).
6. **Defect to release:** case → escalation → defect → fix → release → customer confirmation (Support, Delivery).

**Recurring point-in-time requirements**

- **Effective-dated records:** contracts, prices, policies, job data and approval matrices need version history.
- **Frozen snapshots:** forecasts, access reviews, recurring-revenue figures and period closes cannot be rebuilt from current data.
- **Event-time state:** deployed version, feature-flag state, on-call person and entitlements must be recoverable for any past moment.
- **Knowledge-time versus event-time:** incident and breach decisions must be judged on what was known then, not what was learned later.

**Gaps not owned by any of the eight domains**

- Legal, Marketing, product management, Customer Success and internal IT are adjacent families here and may need their own inventories.
- Data and analytics ownership (metric definitions, master data) has no home.
- Records retention and legal hold span every domain without a single owner.
