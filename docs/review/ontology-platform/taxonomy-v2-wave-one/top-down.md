# Read the proposed ontology from the top down

Each domain lists its business areas and proposed sources. Capabilities underneath identify the records and relationships a search would need. Open the full domain view to inspect task-level examples and competing source evidence.

## Finance

**Business owner:** Finance. **Ontology families:** Accounting, billing, treasury and planning.

Owns financial recognition and settlement. Sales supplies accepted commercial terms; Procurement supplies orders and receipts; HR supplies approved pay inputs.

[Inspect the tasks](domains/finance.md)

### General Ledger and Close

*Role/system:* Controller; ERP general ledger. *Lifecycle:* period open → journal → reconcile → review → close → lock → reopen (exception).
**Role / Source System:** AP Lead & Accounting Manager / AP Automation + ERP | **Lifecycle:** `Accrued/Invoiced -> Matched -> Approved -> Disbursed -> Reconciled`

- **Journal posting** — journal entry ↔ account, entity, cost centre, preparer, approver, supporting document.
- **Account reconciliation** — account ↔ subledger balance, bank statement, reconciling items, sign-off.
- **Period close and lock** — close task ↔ owner, dependency, period, status.
- **Prior-period adjustment (exceptional)** — adjustment ↔ original entry, reason, approver, restated report.
- **Payroll, Commission & Equity Expense Accruals** — `PayrollRun/CommissionStatement/EquityGrant -> AmortizationSchedule -> GLJournal`.
- **Internal-Use Software Capitalization (ASC 350-40)** — `Epic/Project -> DevPhase -> EngineeringEffortEstimate -> CapitalizedAsset -> Amortization`.

### Order-to-Cash

*Role/system:* Billing operations and revenue accountant; billing system plus ERP receivables. *Lifecycle:* contract → invoice → payment → recognition → renewal, credit or write-off.

- **Invoicing** — invoice ↔ customer, contract, subscription, price, tax, billing contact.
- **Revenue recognition** — contract ↔ performance obligation, schedule, deferred balance, invoice.
- **Collections and dunning** — invoice ↔ payment, due date, dunning step, dispute, account owner.
- **Credits, refunds and write-offs (exceptional; shared with Support)** — credit memo ↔ invoice, reason, originating case or incident, approver.

### Accounts Payable and Expenses

*Role/system:* AP lead; ERP payables and expense tool. *Lifecycle:* invoice received → matched → approved → scheduled → paid → voided or disputed.

- **Invoice matching (shared with Procurement)** — vendor invoice ↔ PO, receipt, vendor, tolerance, approver.
- **Payment run** — payment ↔ invoice, vendor bank details, batch, approver.
- **Expense reimbursement** — expense report ↔ employee, receipt, policy rule, manager, cost centre.

### Planning and Metrics

*Role/system:* FP&A; planning tool fed by ERP, CRM and HR system. *Lifecycle:* budget → forecast → actuals → variance → reforecast.

- **Budget and headcount plan (shared with HR)** — budget line ↔ cost centre, position, plan version, owner.
- **Variance analysis** — actual ↔ budget line, driver, commentary.
- **Recurring-revenue metrics (shared with Sales)** — subscription ↔ customer, contract, movement type (new, expansion, contraction, churn).

### Treasury, Tax and Audit

*Role/system:* Treasurer or tax lead; bank portals, tax engine, control repository. *Lifecycle:* position → file or attest → evidence → remediate.

- **Cash positioning** — bank account ↔ balance, forecast inflow and outflow, entity.
- **Indirect tax determination** — invoice line ↔ jurisdiction, customer tax status, rate, exemption certificate.
- **Audit evidence** — control ↔ evidence, period, performer, exception.

## Procurement

**Business owner:** Procurement. **Ontology families:** Sourcing, supplier governance, purchasing and receiving.

Owns purchasing decisions and supplier lifecycle. Security assesses risk; Legal approves legal terms; Finance executes disbursement.

[Inspect the tasks](domains/procurement.md)

### Intake and Sourcing

*Role/system:* requester and buyer; intake or procure-to-pay tool. *Lifecycle:* request → triage → sourcing → selection → approval.

- **Purchase request intake** — request ↔ requester, cost centre, budget line, category, approver chain.
- **Vendor selection** — sourcing event ↔ candidates, quotes, evaluation scores, decision.
- **Emergency purchase (exceptional)** — request ↔ exception reason, approver, after-the-fact PO.

### Vendor Management

*Role/system:* vendor manager; vendor master in ERP plus risk register. *Lifecycle:* onboard → assess → active → review → offboard.

- **Vendor onboarding** — vendor ↔ legal entity, tax ID, bank details, contacts, owner.
- **Vendor risk assessment (shared with Security)** — vendor ↔ assessment, data categories, findings, review date.
- **Vendor performance and offboarding** — vendor ↔ service-level results, issues, contract, access grants.

### Contracts and Renewals

*Role/system:* contract manager; contract repository. *Lifecycle:* draft → negotiate → sign → active → amend → renew or terminate.

- **Contract record management** — contract ↔ vendor, amendments, term, notice period, owner, price schedule.
- **Renewal management** — contract ↔ renewal date, notice deadline, usage, business owner.
- **Licence and subscription tracking (shared with IT/Security)** — licence ↔ contract, assigned user, last use.

### Purchase Orders and Receiving

*Role/system:* buyer; ERP purchasing. *Lifecycle:* PO created → approved → sent → received → invoiced → closed.

- **PO issuance and change** — PO ↔ request, vendor, lines, approver, change history.
- **Receipt confirmation** — receipt ↔ PO line, receiver, date, quantity or milestone.

## Human Resources

**Business owner:** Human Resources. **Ontology families:** Talent, workforce records, rewards and employee relations.

Owns employment and eligibility facts. Finance owns disbursement; identity administrators own technical access changes.

[Inspect the tasks](domains/human-resources.md)

### Talent Acquisition

*Role/system:* recruiter and hiring manager; applicant tracking system. *Lifecycle:* requisition → sourcing → interview → offer → accept → hire or close.

- **Requisition management** — requisition ↔ position, budget line, hiring manager, level, location.
- **Candidate pipeline** — candidate ↔ application, stage, interviewer feedback, requisition.
- **Offer management** — offer ↔ candidate, level, band, approver, start date.

### Employee Records and Lifecycle

*Role/system:* HR operations; HR information system (authoritative for worker identity). *Lifecycle:* pre-hire → onboard → active → change → leave → terminate → rehire.

- **Onboarding (shared with Security and IT)** — worker ↔ position, manager, start date, equipment, access bundle.
- **Job and organisation change** — worker ↔ position, manager, department, effective-dated job record.
- **Offboarding (shared with Security, Finance, IT)** — worker ↔ termination date, reason, assets, access, final pay items.
- **Contractor and contingent workers (shared with Procurement)** — contractor ↔ vendor, sponsor, statement of work, end date, access.

### Compensation, Payroll and Benefits

*Role/system:* compensation and payroll specialists; payroll system and benefits provider. *Lifecycle:* plan → change → calculate → approve → pay → correct.

- **Payroll processing (shared with Finance)** — pay run ↔ worker, salary, deductions, time off, tax jurisdiction.
- **Compensation review cycle** — proposal ↔ worker, band, rating, budget pool, approver.
- **Retroactive pay correction (exceptional)** — correction ↔ original pay run, effective date, reason.
- **Benefits and leave** — worker ↔ plan, dependants, leave request, balance, policy.

### Performance, Learning and Employee Relations

*Role/system:* HR business partner; performance tool, learning system, restricted case file. *Lifecycle:* goal → review → calibrate → outcome; case open → investigate → resolve.

- **Performance cycle** — review ↔ worker, reviewer, period, rating, goals.
- **Mandatory training (shared with Security)** — assignment ↔ worker, course, due date, completion.
- **Employee relations case (exceptional, restricted)** — case ↔ parties, allegations, evidence, outcome, access list.

## Security

**Business owner:** Security. **Ontology families:** Identity, security operations, vulnerability and assurance.

Owns technical risk and access enforcement. HR supplies effective employment changes; Incident Operations coordinates availability response.

[Inspect the tasks](domains/security.md)

### Identity and Access

*Role/system:* identity team; identity provider and access-request workflow. *Lifecycle:* request → approve → provision → review → revoke.
**Role / Source System:** IAM & CorpSec Lead / IdP (Okta) + MDM + PAM | **Lifecycle:** `Requested -> Approved -> Provisioned -> Reviewed -> Revoked`

- **Access provisioning** — grant ↔ identity, role, system, approver, justification, expiry.
- **Access review** — review ↔ system, reviewer, entitlement snapshot, decisions.
- **Joiner, mover, leaver enforcement (shared with HR)** — identity ↔ worker record, status, accounts.
- **Emergency access (exceptional)** — emergency grant ↔ incident, approver, session log, expiry.
- **Compromised Identity Containment & Emergency Offboarding** — `Identity -> Device(MDM) -> ActiveSession/Token -> ContainmentAction -> SecIncident`.

### Detection and Security Incident Response

*Role/system:* security operations analyst; log analytics and case tool. *Lifecycle:* alert → triage → investigate → contain → eradicate → recover → lessons.
**Role / Source System:** SecOps Lead / SIEM/SOAR + EDR + IR Case Manager | **Lifecycle:** `Detected -> Triaged -> Contained -> Eradicated -> Recovered -> Post-Incident`

- **Alert triage** — alert ↔ rule, asset, identity, severity, case.
- **Security incident handling (shared with Incident Operations)** — case ↔ timeline, affected assets and data, actions, evidence custody.
- **Breach notification decision (exceptional; shared with Legal and Support)** — incident ↔ data categories, affected customers, contract and legal deadlines.
- **Historical Log Retention & Threat Retro-Hunting** — `ThreatIntelIOC -> LogArchive -> HuntQuery -> HistoricalMatch -> RetroCase`.

### Vulnerability and Asset Management

*Role/system:* vulnerability manager; scanners and asset inventory. *Lifecycle:* discover → assess → assign → remediate → verify → accept (exception).
**Role / Source System:** AppSec & CloudSec Lead / CNAPP + SAST/DAST/SCA + Vuln Tracker | **Lifecycle:** `Detected -> Triaged -> Assigned -> Remediated/Accepted -> Verified`

- **Asset inventory** — asset ↔ owner team, environment, data classification, service.
- **Vulnerability remediation (shared with Software Delivery)** — finding ↔ asset, severity, due date, ticket, fix deployment.
- **Risk acceptance (exceptional)** — exception ↔ finding, justification, approver, expiry, compensating control.
- **Threat Modeling, Architecture Review & Penetration Testing** — `RFC/Feature -> ThreatModel -> PenTestReport -> Finding -> RetestCertificate`.

### Governance, Risk and Compliance

*Role/system:* compliance lead; policy and control repository. *Lifecycle:* policy → control → test → evidence → audit → remediate.

- **Policy management** — policy ↔ version, owner, effective date, acknowledgement.
- **Control testing and audit** — control ↔ test, evidence, period, finding, remediation.
- **Customer security assurance (shared with Sales)** — questionnaire ↔ answer library, evidence, opportunity, approver.
- **Privacy and data-subject requests (shared with Legal and Support)** — request ↔ subject, systems holding data, deadline, response.

## Customer Support

**Business owner:** Customer Support. **Ontology families:** Case management, entitlement, escalation and customer knowledge.

Owns the support case and customer follow-up. Finance books credits and Incident Operations owns the incident timeline.

[Inspect the tasks](domains/customer-support.md)

### Case Management

*Role/system:* support agent; ticketing system. *Lifecycle:* new → triaged → in progress → waiting → solved → closed → reopened.
**Role / Source System:** Knowledge Manager & Support QA Lead / Help Center CMS + QA/WFM Tool | **Lifecycle:** `Drafted -> Reviewed -> Published -> Refreshed -> Archived`

- **Intake and triage** — case ↔ contact, account, entitlement, product area, priority.
- **Case resolution** — case ↔ conversation, diagnostics, knowledge article, linked defect.
- **Reopen and repeat contact (historical)** — case ↔ prior cases, account, root-cause code.
- **Support Data Hygiene & Sensitive Payload Redaction** — `SupportTicket -> Attachment/Comment -> RedactionEvent -> SecurityAlert -> AuditLog`.

### Entitlements and Service Levels

*Role/system:* support operations; ticketing plus contract data from CRM. *Lifecycle:* entitlement defined → clock running → paused → met or breached.

- **Entitlement verification (shared with Sales)** — account ↔ contract, support plan, valid dates, named contacts.
- **Service-level tracking** — case ↔ target policy, timers, pauses, breach event.
- **Service-level reporting and credits (shared with Finance)** — account ↔ cases, breaches, uptime, credit terms.

### Escalation

*Role/system:* escalation manager and senior engineers; ticketing linked to issue tracker. *Lifecycle:* escalated → accepted → investigated → fix or workaround → de-escalated.

- **Engineering escalation (shared with Software Delivery)** — case ↔ defect ticket, reproduction steps, logs, affected accounts.
- **Customer escalation (exceptional; shared with Sales)** — escalation ↔ account, executive sponsor, action plan, renewal date.
- **Incident-linked case handling (shared with Incident Operations)** — case ↔ incident, affected service, status update.

### Knowledge and Customer Voice

*Role/system:* knowledge manager; knowledge base and survey tool. *Lifecycle:* draft → review → publish → revise → retire.
**Role / Source System:** Tier-3 Support & Escalation Manager / Ticketing + Issue Tracker (Jira) + Status Page | **Lifecycle:** `Reproduced -> Linked -> Eng Assigned -> Patched -> Verified -> Communicated`

- **Knowledge maintenance** — article ↔ product version, owner, linked cases, review date.
- **Satisfaction and feedback** — survey ↔ case, agent, account, score, comment.
- **Product feedback routing (shared with product management)** — feedback ↔ account, feature request, revenue weight.
- **Recurring Contact-Driver & Deflection Trend Analysis** — `TicketTag/RootCause -> ProductModule -> ContactVolume -> DeflectionMetric -> Period`.

## Incident Operations

**Business owner:** Incident Operations. **Ontology families:** Service reliability, incident command, impact and recovery.

Owns operational impact and coordinated response. Security owns confidentiality investigations; Support supplies account-specific delivery evidence.

[Inspect the tasks](domains/incident-operations.md)

### Detection and On-Call

*Role/system:* on-call engineer; monitoring and paging system. *Lifecycle:* signal → alert → page → acknowledge → resolve or escalate.
**Role / Source System:** SRE / On-Call Engineer / Observability Stack (Datadog/Prometheus) + Paging (PagerDuty) | **Lifecycle:** `Instrumented -> Alerting -> Paged -> Acknowledged -> Resolved/Tuned`

- **Monitoring and alerting** — alert ↔ service, rule, threshold, runbook, owning team.
- **On-call scheduling** — schedule ↔ service, person, rotation, override, escalation policy.
- **Paging and escalation** — page ↔ alert, responder, acknowledgement time, escalation step.
- **Alert Storm Suppression & Telemetry Blind-Spot Recovery** — `TelemetryPipeline -> AlertStorm -> DedupRule/Mute -> FallbackHealthCheck -> Incident`.

### Incident Response

*Role/system:* incident commander; incident management tool and chat channel. *Lifecycle:* declared → triaged → mitigating → mitigated → resolved → closed.
**Role / Source System:** Incident Commander (IC) & Comms Lead / Incident Platform (incident.io) + Status Page | **Lifecycle:** `Declared -> Mobilized -> Mitigated -> Resolved -> Closed`

- **Declaration and severity** — incident ↔ severity, affected services, commander, start time.
- **Coordination and mitigation** — incident ↔ timeline, roles, actions, related changes, runbooks.
- **Major incident and disaster recovery (exceptional)** — incident ↔ recovery plan, backups, executive contact, vendor escalation.
- **Third-party outage (exceptional; shared with Procurement)** — incident ↔ vendor, vendor status, contract service terms.
- **Dual-Track Security/Availability Escalation** — `OpsIncident -> SecurityIncident -> EvidenceSnapshot -> RestrictedChannel -> LegalLead`.

### Stakeholder Communication

*Role/system:* communications lead; status page and support tooling. *Lifecycle:* draft → approve → publish → update → final.
**Role / Source System:** Reliability Lead & Engineering Managers / Postmortem Repo + Issue Tracker + Service Catalog | **Lifecycle:** `Drafted -> Reviewed -> Actions Tracked -> Verified -> Archived`

- **Status page and customer notices (shared with Support)** — update ↔ incident, affected components, approver, publication time.
- **Impact assessment (shared with Sales, Support, Finance)** — incident ↔ tenants, service terms, cases, credits.
- **Contractual SLA Uptime Accounting & Breach Verification** — `Incident -> MaintenanceWindow -> TenantImpactLog -> MonthlyUptimeLedger -> CreditClaim`.

### Learning and Reliability

*Role/system:* reliability engineer; review documents, issue tracker, service catalogue. *Lifecycle:* review drafted → reviewed → actions tracked → verified.

- **Post-incident review** — review ↔ incident, timeline, contributing factors, actions.
- **Corrective action tracking (shared with Software Delivery)** — action ↔ review, owner, due date, linked work item.
- **Service objectives and trend analysis (historical)** — service ↔ objective, measurements, incidents, error allowance.
- **Service catalogue and runbooks** — service ↔ owning team, dependencies, runbook, tier.

## Sales

**Business owner:** Sales. **Ontology families:** CRM, pipeline, commercial terms, renewal and compensation.

Owns commercial commitments and bookings. Software Delivery supplies shipment evidence and Finance owns accounting treatment.

[Inspect the tasks](domains/sales.md)

### Lead and Account Management

*Role/system:* sales development and account executives; CRM. *Lifecycle:* lead → qualified → converted or disqualified; account prospect → customer → former customer.

- **Lead qualification** — lead ↔ source, company, contact, score, owner.
- **Account and contact data** — account ↔ parent company, contacts, owner, territory, contracts.
- **Territory and assignment** — territory ↔ rule, representative, accounts, effective dates.

### Opportunity and Forecast

*Role/system:* account executive and sales manager; CRM. *Lifecycle:* open → stages → commit → closed won or lost.

- **Opportunity management** — opportunity ↔ account, contacts, products, amount, stage, close date.
- **Forecasting** — forecast ↔ opportunities, category, submitter, snapshot.
- **Win and loss analysis (historical)** — closed opportunity ↔ reason, competitor, cycle length.

### Quote to Contract

*Role/system:* deal desk; quoting tool and contract repository. *Lifecycle:* quote → approval → negotiation → signature → booking → handoff.

- **Quoting and pricing** — quote ↔ opportunity, price book, products, discount, term.
- **Discount and non-standard approval (exceptional; shared with Finance and Legal)** — approval ↔ quote, discount level, non-standard terms, approver chain.
- **Contract execution and booking (shared with Finance)** — contract ↔ order form, signatories, start date, products, billing terms.
- **Sales-to-delivery handoff (shared with Support and Customer Success)** — handoff ↔ account, commitments, contacts, entitlement.

### Renewals, Expansion and Compensation

*Role/system:* account manager and sales operations; CRM and commission tool. *Lifecycle:* renewal opened → risk assessed → negotiated → renewed, changed or churned.

- **Renewal management** — renewal ↔ contract, end date, usage, health signals, open cases.
- **Expansion and amendment** — amendment ↔ contract, added products, co-term date.
- **Churn and downgrade (exceptional)** — churn record ↔ account, reason, end date, data-return obligation.
- **Quota and commission (shared with Finance)** — commission ↔ booking, representative, plan, split, clawback.

## Software Delivery

**Business owner:** Software Delivery. **Ontology families:** Requirements, code, verification, release and runtime changes.

Owns change and deployment evidence. Sales owns customer commitments; Incident Operations determines incident impact.

[Inspect the tasks](domains/software-delivery.md)

### Planning and Backlog

*Role/system:* product manager and engineering manager; issue tracker and roadmap tool. *Lifecycle:* idea → refined → committed → in progress → done → released.
**Role / Source System:** Product Manager & Staff Engineer / Roadmap Tool + Issue Tracker (Jira/Linear) + RFC Repo | **Lifecycle:** `Proposed -> Scoped -> Prioritized -> Committed -> Delivered/Deferred`

- **Roadmap and prioritisation** — initiative ↔ goal, epic, customer requests, owner, target date.
- **Work item management** — work item ↔ epic, assignee, status history, linked code and cases.
- **Defect management (shared with Support)** — defect ↔ severity, affected versions, linked cases, fix release.
- **Technical Design Reviews (RFCs), API Versioning & Deprecation** — `RFC -> ArchitectureDecisionRecord -> APISchemaVersion -> DeprecationNotice -> AffectedTenants`.
- **Unplanned Sev-1 / Security Roadmap Interrupts** — `InterruptTrigger(Incident/CVE) -> DisplacedEpic -> CommitmentImpact -> StakeholderNotice`.

### Build and Review

*Role/system:* engineers; source control and continuous integration. *Lifecycle:* branch → commit → review → merge → build → artefact.

- **Code review** — change request ↔ author, reviewers, approvals, checks, work item.
- **Build and test** — build ↔ commit, test results, artefact, dependencies.
- **Dependency and secret hygiene (shared with Security)** — repository ↔ dependency list, finding, secret detection event.

### Release and Change

*Role/system:* release manager or owning team; deployment pipeline, feature-flag service, change record. *Lifecycle:* proposed → approved → deployed → verified → rolled back (exception).

- **Deployment** — deployment ↔ artefact, environment, deployer, time, change record.
- **Change approval (shared with Incident Operations and Security)** — change ↔ risk level, approver, window, test evidence.
- **Rollback and hotfix (exceptional)** — rollback ↔ deployment, incident, cause, follow-up.
- **Feature flags and customer rollout (shared with Support and Sales)** — flag ↔ feature, tenant targeting, state history, owner.
- **Release communication** — release note ↔ release, features, fixed defects, audience.

### Platform, Environments and Engineering Health

*Role/system:* platform team; cloud accounts, infrastructure definitions, cost tool, metrics. *Lifecycle:* provision → configure → operate → scale → decommission.

- **Environment and infrastructure management** — resource ↔ service, environment, definition, owner, cost tag.
- **Cloud cost management (shared with Finance)** — cost ↔ resource, tag, team, budget.
- **Technical debt and end-of-life (historical)** — component ↔ version, support end date, dependent services, owner.
- **Delivery metrics** — metric ↔ team, deployments, incidents, lead times.
