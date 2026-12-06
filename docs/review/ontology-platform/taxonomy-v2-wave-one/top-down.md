# Business areas, capabilities and their proposed ontology

## Finance

**Accountable domain:** Finance

**Proposed ontology families:** Accounting, billing, treasury and planning

Owns financial recognition and settlement. Sales supplies accepted commercial terms; Procurement supplies orders and receipts; HR supplies approved pay inputs.

### General Ledger and Close

**Included work:** Journal posting, Account reconciliation, Period close and lock, Prior-period adjustment (exceptional), Payroll, Commission & Equity Expense Accruals, Internal-Use Software Capitalization (ASC 350-40)

**Accountable roles and proposed sources:**
- Role/system: Controller; ERP general ledger. Lifecycle: period open → journal → reconcile → review → close → lock → reopen (exception).
- Role / Source System: AP Lead & Accounting Manager / AP Automation + ERP | Lifecycle: Accrued/Invoiced -> Matched -> Approved -> Disbursed -> Reconciled

**Adjacent ownership boundary:** Owns financial recognition and settlement. Sales supplies accepted commercial terms; Procurement supplies orders and receipts; HR supplies approved pay inputs.

- **Journal posting** — journal entry ↔ account, entity, cost centre, preparer, approver, supporting document. 
- **Account reconciliation** — account ↔ subledger balance, bank statement, reconciling items, sign-off. 
- **Period close and lock** — close task ↔ owner, dependency, period, status. 
- **Prior-period adjustment (exceptional)** — adjustment ↔ original entry, reason, approver, restated report. 
- **Payroll, Commission & Equity Expense Accruals** — `PayrollRun/CommissionStatement/EquityGrant -> AmortizationSchedule -> GLJournal`. 
- **Internal-Use Software Capitalization (ASC 350-40)** — `Epic/Project -> DevPhase -> EngineeringEffortEstimate -> CapitalizedAsset -> Amortization`. 

### Order-to-Cash

**Included work:** Invoicing, Revenue recognition, Collections and dunning, Credits, refunds and write-offs (exceptional; shared with Support), Cash application

**Accountable roles and proposed sources:**
- Role/system: Billing operations and revenue accountant; billing system plus ERP receivables. Lifecycle: contract → invoice → payment → recognition → renewal, credit or write-off.
- Cash application lead; AR subledger and remittance feed; receive → match → allocate → reconcile

**Adjacent ownership boundary:** Owns financial recognition and settlement. Sales supplies accepted commercial terms; Procurement supplies orders and receipts; HR supplies approved pay inputs.

- **Invoicing** — invoice ↔ customer, contract, subscription, price, tax, billing contact. 
- **Revenue recognition** — contract ↔ performance obligation, schedule, deferred balance, invoice. 
- **Collections and dunning** — invoice ↔ payment, due date, dunning step, dispute, account owner. 
- **Credits, refunds and write-offs (exceptional; shared with Support)** — credit memo ↔ invoice, reason, originating case or incident, approver. 
- **Cash application** — Customer receipt → bank transaction → allocation → customer invoice; unapplied amount and currency 

### Accounts Payable and Expenses

**Included work:** Invoice matching (shared with Procurement), Payment run, Expense reimbursement, Payables ledger and aging

**Accountable roles and proposed sources:**
- Role/system: AP lead; ERP payables and expense tool. Lifecycle: invoice received → matched → approved → scheduled → paid → voided or disputed.
- Accounts payable lead; AP subledger and settlements; post → age → settle → snapshot

**Adjacent ownership boundary:** Owns financial recognition and settlement. Sales supplies accepted commercial terms; Procurement supplies orders and receipts; HR supplies approved pay inputs.

- **Invoice matching (shared with Procurement)** — vendor invoice ↔ PO, receipt, vendor, tolerance, approver. 
- **Payment run** — payment ↔ invoice, vendor bank details, batch, approver. 
- **Expense reimbursement** — expense report ↔ employee, receipt, policy rule, manager, cost centre. 
- **Payables ledger and aging** — Vendor bill and due date → outstanding payable → settlement history and aging snapshot 

### Planning and Metrics

**Included work:** Budget and headcount plan (shared with HR), Variance analysis, Recurring-revenue metrics (shared with Sales)

**Accountable roles and proposed sources:**
- Role/system: FP&A; planning tool fed by ERP, CRM and HR system. Lifecycle: budget → forecast → actuals → variance → reforecast.

**Adjacent ownership boundary:** Owns financial recognition and settlement. Sales supplies accepted commercial terms; Procurement supplies orders and receipts; HR supplies approved pay inputs.

- **Budget and headcount plan (shared with HR)** — budget line ↔ cost centre, position, plan version, owner. 
- **Variance analysis** — actual ↔ budget line, driver, commentary. 
- **Recurring-revenue metrics (shared with Sales)** — subscription ↔ customer, contract, movement type (new, expansion, contraction, churn). 

### Treasury, Tax and Audit

**Included work:** Cash positioning, Indirect tax determination, Audit evidence, Statutory tax filing

**Accountable roles and proposed sources:**
- Role/system: Treasurer or tax lead; bank portals, tax engine, control repository. Lifecycle: position → file or attest → evidence → remediate.
- Tax lead; Tax filing register; identify obligation → prepare → submit → acknowledge

**Adjacent ownership boundary:** Owns financial recognition and settlement. Sales supplies accepted commercial terms; Procurement supplies orders and receipts; HR supplies approved pay inputs.

- **Cash positioning** — bank account ↔ balance, forecast inflow and outflow, entity. 
- **Indirect tax determination** — invoice line ↔ jurisdiction, customer tax status, rate, exemption certificate. 
- **Audit evidence** — control ↔ evidence, period, performer, exception. 
- **Statutory tax filing** — Tax entity → jurisdiction → return period → liability → filing and acknowledgement 

## Procurement

**Accountable domain:** Procurement

**Proposed ontology families:** Sourcing, supplier governance, purchasing and receiving

Owns purchasing decisions and supplier lifecycle. Security assesses risk; Legal approves legal terms; Finance executes disbursement.

### Intake and Sourcing

**Included work:** Purchase request intake, Vendor selection, Emergency purchase (exceptional), Approval authority and delegation

**Accountable roles and proposed sources:**
- Role/system: requester and buyer; intake or procure-to-pay tool. Lifecycle: request → triage → sourcing → selection → approval.
- Procurement approvals owner; Approval policy and delegation register; delegate → approve → expire → audit

**Adjacent ownership boundary:** Owns purchasing decisions and supplier lifecycle. Security assesses risk; Legal approves legal terms; Finance executes disbursement.

- **Purchase request intake** — request ↔ requester, cost centre, budget line, category, approver chain. 
- **Vendor selection** — sourcing event ↔ candidates, quotes, evaluation scores, decision. 
- **Emergency purchase (exceptional)** — request ↔ exception reason, approver, after-the-fact PO. 
- **Approval authority and delegation** — PO or contract amendment → approval → signer → effective delegation, scope, spend limit and currency 

### Vendor Management

**Included work:** Vendor onboarding, Vendor risk assessment (shared with Security), Vendor performance and offboarding

**Accountable roles and proposed sources:**
- Role/system: vendor manager; vendor master in ERP plus risk register. Lifecycle: onboard → assess → active → review → offboard.

**Adjacent ownership boundary:** Owns purchasing decisions and supplier lifecycle. Security assesses risk; Legal approves legal terms; Finance executes disbursement.

- **Vendor onboarding** — vendor ↔ legal entity, tax ID, bank details, contacts, owner. 
- **Vendor risk assessment (shared with Security)** — vendor ↔ assessment, data categories, findings, review date. 
- **Vendor performance and offboarding** — vendor ↔ service-level results, issues, contract, access grants. 

### Contracts and Renewals

**Included work:** Contract record management, Renewal management, Licence and subscription tracking (shared with IT/Security)

**Accountable roles and proposed sources:**
- Role/system: contract manager; contract repository. Lifecycle: draft → negotiate → sign → active → amend → renew or terminate.

**Adjacent ownership boundary:** Owns purchasing decisions and supplier lifecycle. Security assesses risk; Legal approves legal terms; Finance executes disbursement.

- **Contract record management** — contract ↔ vendor, amendments, term, notice period, owner, price schedule. 
- **Renewal management** — contract ↔ renewal date, notice deadline, usage, business owner. 
- **Licence and subscription tracking (shared with IT/Security)** — licence ↔ contract, assigned user, last use. 

### Purchase Orders and Receiving

**Included work:** PO issuance and change, Receipt confirmation

**Accountable roles and proposed sources:**
- Role/system: buyer; ERP purchasing. Lifecycle: PO created → approved → sent → received → invoiced → closed.

**Adjacent ownership boundary:** Owns purchasing decisions and supplier lifecycle. Security assesses risk; Legal approves legal terms; Finance executes disbursement.

- **PO issuance and change** — PO ↔ request, vendor, lines, approver, change history. 
- **Receipt confirmation** — receipt ↔ PO line, receiver, date, quantity or milestone. 

## Human Resources

**Accountable domain:** Human Resources

**Proposed ontology families:** Talent, workforce records, rewards and employee relations

Owns employment and eligibility facts. Finance owns disbursement; identity administrators own technical access changes.

### Talent Acquisition

**Included work:** Requisition management, Candidate pipeline, Offer management

**Accountable roles and proposed sources:**
- Role/system: recruiter and hiring manager; applicant tracking system. Lifecycle: requisition → sourcing → interview → offer → accept → hire or close.

**Adjacent ownership boundary:** Owns employment and eligibility facts. Finance owns disbursement; identity administrators own technical access changes.

- **Requisition management** — requisition ↔ position, budget line, hiring manager, level, location. 
- **Candidate pipeline** — candidate ↔ application, stage, interviewer feedback, requisition. 
- **Offer management** — offer ↔ candidate, level, band, approver, start date. 

### Employee Records and Lifecycle

**Included work:** Onboarding (shared with Security and IT), Job and organisation change, Offboarding (shared with Security, Finance, IT), Contractor and contingent workers (shared with Procurement), Worker identity and service continuity

**Accountable roles and proposed sources:**
- Role/system: HR operations; HR information system (authoritative for worker identity). Lifecycle: pre-hire → onboard → active → change → leave → terminate → rehire.
- HR operations lead; HR identity and assignment history; link person → open interval → transition → validate prior service

**Adjacent ownership boundary:** Owns employment and eligibility facts. Finance owns disbursement; identity administrators own technical access changes.

- **Onboarding (shared with Security and IT)** — worker ↔ position, manager, start date, equipment, access bundle. 
- **Job and organisation change** — worker ↔ position, manager, department, effective-dated job record. 
- **Offboarding (shared with Security, Finance, IT)** — worker ↔ termination date, reason, assets, access, final pay items. 
- **Contractor and contingent workers (shared with Procurement)** — contractor ↔ vendor, sponsor, statement of work, end date, access. 
- **Worker identity and service continuity** — Person → employment or contract intervals → identity transition → effective eligibility policy 

### Compensation, Payroll and Benefits

**Included work:** Payroll processing (shared with Finance), Compensation review cycle, Retroactive pay correction (exceptional), Benefits and leave, Equity award administration, Workplace accommodations

**Accountable roles and proposed sources:**
- Role/system: compensation and payroll specialists; payroll system and benefits provider. Lifecycle: plan → change → calculate → approve → pay → correct.
- Compensation lead; Equity administration system; authorize award → grant → vest → exercise or cancel
- HR benefits lead; Restricted accommodations register; request → approve → implement → review

**Adjacent ownership boundary:** Owns employment and eligibility facts. Finance owns disbursement; identity administrators own technical access changes.

- **Payroll processing (shared with Finance)** — pay run ↔ worker, salary, deductions, time off, tax jurisdiction. 
- **Compensation review cycle** — proposal ↔ worker, band, rating, budget pool, approver. 
- **Retroactive pay correction (exceptional)** — correction ↔ original pay run, effective date, reason. 
- **Benefits and leave** — worker ↔ plan, dependants, leave request, balance, policy. Person → employment intervals → effective benefit policy → eligibility decision.
- **Equity award administration** — Person → award approval → vesting schedule → cancellation/exercise; finance books expense 
- **Workplace accommodations** — Restricted request → approved adjustment → effective interval and reviewer 

### Performance, Learning and Employee Relations

**Included work:** Performance cycle, Mandatory training (shared with Security), Employee relations case (exceptional, restricted), Investigation preservation and legal holds

**Accountable roles and proposed sources:**
- Role/system: HR business partner; performance tool, learning system, restricted case file. Lifecycle: goal → review → calibrate → outcome; case open → investigate → resolve.
- Employee relations lead; Restricted case and hold register; issue hold → notify → acknowledge → release

**Adjacent ownership boundary:** Owns employment and eligibility facts. Finance owns disbursement; identity administrators own technical access changes.

- **Performance cycle** — review ↔ worker, reviewer, period, rating, goals. 
- **Mandatory training (shared with Security)** — assignment ↔ worker, course, due date, completion. 
- **Employee relations case (exceptional, restricted)** — case ↔ parties, allegations, evidence, outcome, access list. 
- **Investigation preservation and legal holds** — Restricted case → hold instruction → custodian → acknowledgement and release 

## Security

**Accountable domain:** Security

**Proposed ontology families:** Identity, security operations, vulnerability and assurance

Owns technical risk and access enforcement. HR supplies effective employment changes; Incident Operations coordinates availability response.

### Identity and Access

**Included work:** Access provisioning, Access review, Joiner, mover, leaver enforcement (shared with HR), Emergency access (exceptional), Compromised Identity Containment & Emergency Offboarding, Service identity and credential lifecycle, Endpoint and device management

**Accountable roles and proposed sources:**
- Role/system: identity team; identity provider and access-request workflow. Lifecycle: request → approve → provision → review → revoke.
- Role / Source System: IAM & CorpSec Lead / IdP (Okta) + MDM + PAM | Lifecycle: Requested -> Approved -> Provisioned -> Reviewed -> Revoked
- Identity security lead; Identity and secrets inventory; assign owner → issue → rotate → expire
- Endpoint security lead; Device inventory and endpoint management; enroll → observe posture → contain → recover

**Adjacent ownership boundary:** Owns technical risk and access enforcement. HR supplies effective employment changes; Incident Operations coordinates availability response.

- **Access provisioning** — grant ↔ identity, role, system, approver, justification, expiry. Time-bounded authorization → technical grant → principal and resource. Disclosure policy is a separate requirement.
- **Access review** — review ↔ system, reviewer, entitlement snapshot, decisions. 
- **Joiner, mover, leaver enforcement (shared with HR)** — identity ↔ worker record, status, accounts. 
- **Emergency access (exceptional)** — emergency grant ↔ incident, approver, session log, expiry. 
- **Compromised Identity Containment & Emergency Offboarding** — `Identity -> Device(MDM) -> ActiveSession/Token -> ContainmentAction -> SecIncident`. 
- **Service identity and credential lifecycle** — Non-human identity → owner → credential, expiry, rotation and last use 
- **Endpoint and device management** — Assigned device → inventory → posture, containment action and remediation evidence 

### Detection and Security Incident Response

**Included work:** Alert triage, Security incident handling (shared with Incident Operations), Breach notification decision (exceptional; shared with Legal and Support), Historical Log Retention & Threat Retro-Hunting

**Accountable roles and proposed sources:**
- Role/system: security operations analyst; log analytics and case tool. Lifecycle: alert → triage → investigate → contain → eradicate → recover → lessons.
- Role / Source System: SecOps Lead / SIEM/SOAR + EDR + IR Case Manager | Lifecycle: Detected -> Triaged -> Contained -> Eradicated -> Recovered -> Post-Incident

**Adjacent ownership boundary:** Owns technical risk and access enforcement. HR supplies effective employment changes; Incident Operations coordinates availability response.

- **Alert triage** — alert ↔ rule, asset, identity, severity, case. 
- **Security incident handling (shared with Incident Operations)** — case ↔ timeline, affected assets and data, actions, evidence custody. 
- **Breach notification decision (exceptional; shared with Legal and Support)** — incident ↔ data categories, affected customers, contract and legal deadlines. 
- **Historical Log Retention & Threat Retro-Hunting** — `ThreatIntelIOC -> LogArchive -> HuntQuery -> HistoricalMatch -> RetroCase`. 

### Vulnerability and Asset Management

**Included work:** Asset inventory, Vulnerability remediation (shared with Software Delivery), Risk acceptance (exceptional), Threat Modeling, Architecture Review & Penetration Testing

**Accountable roles and proposed sources:**
- Role/system: vulnerability manager; scanners and asset inventory. Lifecycle: discover → assess → assign → remediate → verify → accept (exception).
- Role / Source System: AppSec & CloudSec Lead / CNAPP + SAST/DAST/SCA + Vuln Tracker | Lifecycle: Detected -> Triaged -> Assigned -> Remediated/Accepted -> Verified

**Adjacent ownership boundary:** Owns technical risk and access enforcement. HR supplies effective employment changes; Incident Operations coordinates availability response.

- **Asset inventory** — asset ↔ owner team, environment, data classification, service. 
- **Vulnerability remediation (shared with Software Delivery)** — finding ↔ asset, severity, due date, ticket, fix deployment. 
- **Risk acceptance (exceptional)** — exception ↔ finding, justification, approver, expiry, compensating control. 
- **Threat Modeling, Architecture Review & Penetration Testing** — `RFC/Feature -> ThreatModel -> PenTestReport -> Finding -> RetestCertificate`. 

### Governance, Risk and Compliance

**Included work:** Policy management, Control testing and audit, Customer security assurance (shared with Sales), Privacy and data-subject requests (shared with Legal and Support), Supplier security assurance

**Accountable roles and proposed sources:**
- Role/system: compliance lead; policy and control repository. Lifecycle: policy → control → test → evidence → audit → remediate.
- Third-party security lead; Supplier assurance register; assess → document findings → accept or remediate → reassess

**Adjacent ownership boundary:** Owns technical risk and access enforcement. HR supplies effective employment changes; Incident Operations coordinates availability response.

- **Policy management** — policy ↔ version, owner, effective date, acknowledgement. 
- **Control testing and audit** — control ↔ test, evidence, period, finding, remediation. 
- **Customer security assurance (shared with Sales)** — questionnaire ↔ answer library, evidence, opportunity, approver. 
- **Privacy and data-subject requests (shared with Legal and Support)** — request ↔ subject, systems holding data, deadline, response. 
- **Supplier security assurance** — Supplier → data exposure → assessment → findings and risk decision 

## Customer Support

**Accountable domain:** Customer Support

**Proposed ontology families:** Case management, entitlement, escalation and customer knowledge

Owns the support case and customer follow-up. Finance books credits and Incident Operations owns the incident timeline.

### Case Management

**Included work:** Intake and triage, Case resolution, Reopen and repeat contact (historical), Support Data Hygiene & Sensitive Payload Redaction

**Accountable roles and proposed sources:**
- Role/system: support agent; ticketing system. Lifecycle: new → triaged → in progress → waiting → solved → closed → reopened.
- Role / Source System: Knowledge Manager & Support QA Lead / Help Center CMS + QA/WFM Tool | Lifecycle: Drafted -> Reviewed -> Published -> Refreshed -> Archived

**Adjacent ownership boundary:** Owns the support case and customer follow-up. Finance books credits and Incident Operations owns the incident timeline.

- **Intake and triage** — case ↔ contact, account, entitlement, product area, priority. 
- **Case resolution** — case ↔ conversation, diagnostics, knowledge article, linked defect. 
- **Reopen and repeat contact (historical)** — case ↔ prior cases, account, root-cause code. 
- **Support Data Hygiene & Sensitive Payload Redaction** — `SupportTicket -> Attachment/Comment -> RedactionEvent -> SecurityAlert -> AuditLog`. 

### Entitlements and Service Levels

**Included work:** Entitlement verification (shared with Sales), Service-level tracking, Service-level reporting and credits (shared with Finance)

**Accountable roles and proposed sources:**
- Role/system: support operations; ticketing plus contract data from CRM. Lifecycle: entitlement defined → clock running → paused → met or breached.

**Adjacent ownership boundary:** Owns the support case and customer follow-up. Finance books credits and Incident Operations owns the incident timeline.

- **Entitlement verification (shared with Sales)** — account ↔ contract, support plan, valid dates, named contacts. 
- **Service-level tracking** — case ↔ target policy, timers, pauses, breach event. 
- **Service-level reporting and credits (shared with Finance)** — account ↔ cases, breaches, uptime, credit terms. 

### Escalation

**Included work:** Engineering escalation (shared with Software Delivery), Customer escalation (exceptional; shared with Sales), Incident-linked case handling (shared with Incident Operations)

**Accountable roles and proposed sources:**
- Role/system: escalation manager and senior engineers; ticketing linked to issue tracker. Lifecycle: escalated → accepted → investigated → fix or workaround → de-escalated.

**Adjacent ownership boundary:** Owns the support case and customer follow-up. Finance books credits and Incident Operations owns the incident timeline.

- **Engineering escalation (shared with Software Delivery)** — case ↔ defect ticket, reproduction steps, logs, affected accounts. 
- **Customer escalation (exceptional; shared with Sales)** — escalation ↔ account, executive sponsor, action plan, renewal date. 
- **Incident-linked case handling (shared with Incident Operations)** — case ↔ incident, affected service, status update. 

### Knowledge and Customer Voice

**Included work:** Knowledge maintenance, Satisfaction and feedback, Product feedback routing (shared with product management), Recurring Contact-Driver & Deflection Trend Analysis

**Accountable roles and proposed sources:**
- Role/system: knowledge manager; knowledge base and survey tool. Lifecycle: draft → review → publish → revise → retire.
- Role / Source System: Tier-3 Support & Escalation Manager / Ticketing + Issue Tracker (Jira) + Status Page | Lifecycle: Reproduced -> Linked -> Eng Assigned -> Patched -> Verified -> Communicated

**Adjacent ownership boundary:** Owns the support case and customer follow-up. Finance books credits and Incident Operations owns the incident timeline.

- **Knowledge maintenance** — article ↔ product version, owner, linked cases, review date. 
- **Satisfaction and feedback** — survey ↔ case, agent, account, score, comment. 
- **Product feedback routing (shared with product management)** — feedback ↔ account, feature request, revenue weight. 
- **Recurring Contact-Driver & Deflection Trend Analysis** — `TicketTag/RootCause -> ProductModule -> ContactVolume -> DeflectionMetric -> Period`. 

### Support Operations and Quality

**Included work:** Support workforce planning, Support quality assurance

**Accountable roles and proposed sources:**
- Support workforce lead; Contact forecast and staffing roster; forecast → schedule → observe → rebalance
- Support quality lead; Support quality system; sample → evaluate → calibrate → coach

**Adjacent ownership boundary:** Owns the support case and customer follow-up. Finance books credits and Incident Operations owns the incident timeline.

- **Support workforce planning** — Support queue → demand interval → staffing plan → actual manned hours 
- **Support quality assurance** — Interaction sample → rubric version → reviewer and calibration result 

## Incident Operations

**Accountable domain:** Incident Operations

**Proposed ontology families:** Service reliability, incident command, impact and recovery

Owns operational impact and coordinated response. Security owns confidentiality investigations; Support supplies account-specific delivery evidence.

### Detection and On-Call

**Included work:** Monitoring and alerting, On-call scheduling, Paging and escalation, Alert Storm Suppression & Telemetry Blind-Spot Recovery

**Accountable roles and proposed sources:**
- Role/system: on-call engineer; monitoring and paging system. Lifecycle: signal → alert → page → acknowledge → resolve or escalate.
- Role / Source System: SRE / On-Call Engineer / Observability Stack (Datadog/Prometheus) + Paging (PagerDuty) | Lifecycle: Instrumented -> Alerting -> Paged -> Acknowledged -> Resolved/Tuned

**Adjacent ownership boundary:** Owns operational impact and coordinated response. Security owns confidentiality investigations; Support supplies account-specific delivery evidence.

- **Monitoring and alerting** — alert ↔ service, rule, threshold, runbook, owning team. 
- **On-call scheduling** — schedule ↔ service, person, rotation, override, escalation policy. 
- **Paging and escalation** — page ↔ alert, responder, acknowledgement time, escalation step. 
- **Alert Storm Suppression & Telemetry Blind-Spot Recovery** — `TelemetryPipeline -> AlertStorm -> DedupRule/Mute -> FallbackHealthCheck -> Incident`. 

### Incident Response

**Included work:** Declaration and severity, Coordination and mitigation, Major incident and disaster recovery (exceptional), Third-party outage (exceptional; shared with Procurement), Dual-Track Security/Availability Escalation

**Accountable roles and proposed sources:**
- Role/system: incident commander; incident management tool and chat channel. Lifecycle: declared → triaged → mitigating → mitigated → resolved → closed.
- Role / Source System: Incident Commander (IC) & Comms Lead / Incident Platform (incident.io) + Status Page | Lifecycle: Declared -> Mobilized -> Mitigated -> Resolved -> Closed

**Adjacent ownership boundary:** Owns operational impact and coordinated response. Security owns confidentiality investigations; Support supplies account-specific delivery evidence.

- **Declaration and severity** — incident ↔ severity, affected services, commander, start time. 
- **Coordination and mitigation** — incident ↔ timeline, roles, actions, related changes, runbooks. 
- **Major incident and disaster recovery (exceptional)** — incident ↔ recovery plan, backups, executive contact, vendor escalation. 
- **Third-party outage (exceptional; shared with Procurement)** — incident ↔ vendor, vendor status, contract service terms. 
- **Dual-Track Security/Availability Escalation** — `OpsIncident -> SecurityIncident -> EvidenceSnapshot -> RestrictedChannel -> LegalLead`. 

### Stakeholder Communication

**Included work:** Status page and customer notices (shared with Support), Impact assessment (shared with Sales, Support, Finance), Contractual SLA Uptime Accounting & Breach Verification

**Accountable roles and proposed sources:**
- Role/system: communications lead; status page and support tooling. Lifecycle: draft → approve → publish → update → final.
- Role / Source System: Reliability Lead & Engineering Managers / Postmortem Repo + Issue Tracker + Service Catalog | Lifecycle: Drafted -> Reviewed -> Actions Tracked -> Verified -> Archived

**Adjacent ownership boundary:** Owns operational impact and coordinated response. Security owns confidentiality investigations; Support supplies account-specific delivery evidence.

- **Status page and customer notices (shared with Support)** — update ↔ incident, affected components, approver, publication time. Message version → supersedes earlier notice → intended recipient → transmission and delivery receipt.
- **Impact assessment (shared with Sales, Support, Finance)** — incident ↔ tenants, service terms, cases, credits. 
- **Contractual SLA Uptime Accounting & Breach Verification** — `Incident -> MaintenanceWindow -> TenantImpactLog -> MonthlyUptimeLedger -> CreditClaim`. 

### Learning and Reliability

**Included work:** Post-incident review, Corrective action tracking (shared with Software Delivery), Service objectives and trend analysis (historical), Service catalogue and runbooks, Live error-budget governance

**Accountable roles and proposed sources:**
- Role/system: reliability engineer; review documents, issue tracker, service catalogue. Lifecycle: review drafted → reviewed → actions tracked → verified.
- Reliability lead; Service objective and change records; measure → burn budget → review → freeze or release

**Adjacent ownership boundary:** Owns operational impact and coordinated response. Security owns confidentiality investigations; Support supplies account-specific delivery evidence.

- **Post-incident review** — review ↔ incident, timeline, contributing factors, actions. 
- **Corrective action tracking (shared with Software Delivery)** — action ↔ review, owner, due date, linked work item. 
- **Service objectives and trend analysis (historical)** — service ↔ objective, measurements, incidents, error allowance. 
- **Service catalogue and runbooks** — service ↔ owning team, dependencies, runbook, tier. 
- **Live error-budget governance** — Service → objective → rolling observation window → burn rate → freeze decision 

### Operational Resilience and Continuity

**Included work:** Recovery exercises and continuity

**Accountable roles and proposed sources:**
- Resilience lead; Continuity plans and drill records; plan → exercise → measure → remediate

**Adjacent ownership boundary:** Owns operational impact and coordinated response. Security owns confidentiality investigations; Support supplies account-specific delivery evidence.

- **Recovery exercises and continuity** — Recovery plan → drill → restore evidence, recovery time and corrective action 

## Sales

**Accountable domain:** Sales

**Proposed ontology families:** CRM, pipeline, commercial terms, renewal and compensation

Owns commercial commitments and bookings. Software Delivery supplies shipment evidence and Finance owns accounting treatment.

### Lead and Account Management

**Included work:** Lead qualification, Account and contact data, Territory and assignment

**Accountable roles and proposed sources:**
- Role/system: sales development and account executives; CRM. Lifecycle: lead → qualified → converted or disqualified; account prospect → customer → former customer.

**Adjacent ownership boundary:** Owns commercial commitments and bookings. Software Delivery supplies shipment evidence and Finance owns accounting treatment.

- **Lead qualification** — lead ↔ source, company, contact, score, owner. 
- **Account and contact data** — account ↔ parent company, contacts, owner, territory, contracts. 
- **Territory and assignment** — territory ↔ rule, representative, accounts, effective dates. 

### Opportunity and Forecast

**Included work:** Opportunity management, Forecasting, Win and loss analysis (historical)

**Accountable roles and proposed sources:**
- Role/system: account executive and sales manager; CRM. Lifecycle: open → stages → commit → closed won or lost.

**Adjacent ownership boundary:** Owns commercial commitments and bookings. Software Delivery supplies shipment evidence and Finance owns accounting treatment.

- **Opportunity management** — opportunity ↔ account, contacts, products, amount, stage, close date. 
- **Forecasting** — forecast ↔ opportunities, category, submitter, snapshot. 
- **Win and loss analysis (historical)** — closed opportunity ↔ reason, competitor, cycle length. 

### Quote to Contract

**Included work:** Quoting and pricing, Discount and non-standard approval (exceptional; shared with Finance and Legal), Contract execution and booking (shared with Finance), Sales-to-delivery handoff (shared with Support and Customer Success)

**Accountable roles and proposed sources:**
- Role/system: deal desk; quoting tool and contract repository. Lifecycle: quote → approval → negotiation → signature → booking → handoff.

**Adjacent ownership boundary:** Owns commercial commitments and bookings. Software Delivery supplies shipment evidence and Finance owns accounting treatment.

- **Quoting and pricing** — quote ↔ opportunity, price book, products, discount, term. 
- **Discount and non-standard approval (exceptional; shared with Finance and Legal)** — approval ↔ quote, discount level, non-standard terms, approver chain. 
- **Contract execution and booking (shared with Finance)** — contract ↔ order form, signatories, start date, products, billing terms. 
- **Sales-to-delivery handoff (shared with Support and Customer Success)** — handoff ↔ account, commitments, contacts, entitlement. 

### Renewals, Expansion and Compensation

**Included work:** Renewal management, Expansion and amendment, Churn and downgrade (exceptional), Quota and commission (shared with Finance)

**Accountable roles and proposed sources:**
- Role/system: account manager and sales operations; CRM and commission tool. Lifecycle: renewal opened → risk assessed → negotiated → renewed, changed or churned.

**Adjacent ownership boundary:** Owns commercial commitments and bookings. Software Delivery supplies shipment evidence and Finance owns accounting treatment.

- **Renewal management** — renewal ↔ contract, end date, usage, health signals, open cases. Renewal → applicable contract → delivery commitment → work item → released version → customer acceptance.
- **Expansion and amendment** — amendment ↔ contract, added products, co-term date. 
- **Churn and downgrade (exceptional)** — churn record ↔ account, reason, end date, data-return obligation. 
- **Quota and commission (shared with Finance)** — commission ↔ booking, representative, plan, split, clawback. 

### Customer Onboarding Handoff

**Included work:** Customer-success handoff and onboarding

**Accountable roles and proposed sources:**
- Sales handoff lead; CRM and onboarding workspace; sign → assign owner → agree milestones → accept handoff

**Adjacent ownership boundary:** Owns commercial commitments and bookings. Software Delivery supplies shipment evidence and Finance owns accounting treatment.

- **Customer-success handoff and onboarding** — Signed account commitment → onboarding owner → success milestone → acceptance 

## Software Delivery

**Accountable domain:** Software Delivery

**Proposed ontology families:** Requirements, code, verification, release and runtime changes

Owns change and deployment evidence. Sales owns customer commitments; Incident Operations determines incident impact.

### Planning and Backlog

**Included work:** Roadmap and prioritisation, Work item management, Defect management (shared with Support), Technical Design Reviews (RFCs), API Versioning & Deprecation, Unplanned Sev-1 / Security Roadmap Interrupts

**Accountable roles and proposed sources:**
- Role/system: product manager and engineering manager; issue tracker and roadmap tool. Lifecycle: idea → refined → committed → in progress → done → released.
- Role / Source System: Product Manager & Staff Engineer / Roadmap Tool + Issue Tracker (Jira/Linear) + RFC Repo | Lifecycle: Proposed -> Scoped -> Prioritized -> Committed -> Delivered/Deferred

**Adjacent ownership boundary:** Owns change and deployment evidence. Sales owns customer commitments; Incident Operations determines incident impact.

- **Roadmap and prioritisation** — initiative ↔ goal, epic, customer requests, owner, target date. 
- **Work item management** — work item ↔ epic, assignee, status history, linked code and cases. 
- **Defect management (shared with Support)** — defect ↔ severity, affected versions, linked cases, fix release. 
- **Technical Design Reviews (RFCs), API Versioning & Deprecation** — `RFC -> ArchitectureDecisionRecord -> APISchemaVersion -> DeprecationNotice -> AffectedTenants`. 
- **Unplanned Sev-1 / Security Roadmap Interrupts** — `InterruptTrigger(Incident/CVE) -> DisplacedEpic -> CommitmentImpact -> StakeholderNotice`. 

### Build and Review

**Included work:** Code review, Build and test, Dependency and secret hygiene (shared with Security)

**Accountable roles and proposed sources:**
- Role/system: engineers; source control and continuous integration. Lifecycle: branch → commit → review → merge → build → artefact.

**Adjacent ownership boundary:** Owns change and deployment evidence. Sales owns customer commitments; Incident Operations determines incident impact.

- **Code review** — change request ↔ author, reviewers, approvals, checks, work item. 
- **Build and test** — build ↔ commit, test results, artefact, dependencies. 
- **Dependency and secret hygiene (shared with Security)** — repository ↔ dependency list, finding, secret detection event. 

### Release and Change

**Included work:** Deployment, Change approval (shared with Incident Operations and Security), Rollback and hotfix (exceptional), Feature flags and customer rollout (shared with Support and Sales), Release communication

**Accountable roles and proposed sources:**
- Role/system: release manager or owning team; deployment pipeline, feature-flag service, change record. Lifecycle: proposed → approved → deployed → verified → rolled back (exception).

**Adjacent ownership boundary:** Owns change and deployment evidence. Sales owns customer commitments; Incident Operations determines incident impact.

- **Deployment** — deployment ↔ artefact, environment, deployer, time, change record. Release → immutable artifact digest → deployment and environment → rollback interval.
- **Change approval (shared with Incident Operations and Security)** — change ↔ risk level, approver, window, test evidence. Approval and applicable policy → exact artifact digest, environment, gate checks and release.
- **Rollback and hotfix (exceptional)** — rollback ↔ deployment, incident, cause, follow-up. 
- **Feature flags and customer rollout (shared with Support and Sales)** — flag ↔ feature, tenant targeting, state history, owner. 
- **Release communication** — release note ↔ release, features, fixed defects, audience. 

### Platform, Environments and Engineering Health

**Included work:** Environment and infrastructure management, Cloud cost management (shared with Finance), Technical debt and end-of-life (historical), Delivery metrics

**Accountable roles and proposed sources:**
- Role/system: platform team; cloud accounts, infrastructure definitions, cost tool, metrics. Lifecycle: provision → configure → operate → scale → decommission.

**Adjacent ownership boundary:** Owns change and deployment evidence. Sales owns customer commitments; Incident Operations determines incident impact.

- **Environment and infrastructure management** — resource ↔ service, environment, definition, owner, cost tag. 
- **Cloud cost management (shared with Finance)** — cost ↔ resource, tag, team, budget. 
- **Technical debt and end-of-life (historical)** — component ↔ version, support end date, dependent services, owner. 
- **Delivery metrics** — metric ↔ team, deployments, incidents, lead times.
