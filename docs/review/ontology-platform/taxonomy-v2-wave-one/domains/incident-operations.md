# Incident Operations

**Candidate business owner:** Incident Operations

**Proposed ontology families:** Service reliability, incident command, impact and recovery

Owns operational impact and coordinated response. Security owns confidentiality investigations; Support supplies account-specific delivery evidence.

Proposed records and relationships. Tenant-pack verification belongs to Wave 2.

**Owner:** Head of Site Reliability or Operations (incident commander on rotation). **Adjacent families:** Software Delivery (changes, fixes), Security (security incidents), Customer Support (customer impact), Sales and Customer Success (key accounts), Finance (credits), Legal (contract obligations).
**Owner:** Head of SRE / Incident Operations (under VP Engineering / CTO) | **Adjacent Families:** Software Delivery, Security, Customer Support, Finance, Sales

## Detection and On-Call

### Monitoring and alerting

*Role/system:* on-call engineer; monitoring and paging system. *Lifecycle:* signal → alert → page → acknowledge → resolve or escalate.

**Proposed records and links** — alert ↔ service, rule, threshold, runbook, owning team.

- **F6.1.1** · tune a noisy alert. [F6.1.1](../discovery/fable.md#L208)
  - [firing history, actionability, service objective]. Now: currently firing alerts. As-of: the rule and threshold when an alert fired or failed to fire.

### On-call scheduling

*Role/system:* on-call engineer; monitoring and paging system. *Lifecycle:* signal → alert → page → acknowledge → resolve or escalate.

**Proposed records and links** — schedule ↔ service, person, rotation, override, escalation policy.

- **F6.1.2** · fill a coverage gap. [F6.1.2](../discovery/fable.md#L209)
  - [schedule, leave records, eligible responders]. Now: who is on call now. As-of: who was on call at incident start.
- **N6.1.2** · Audit weekly noisy alerts, maintain follow-the-sun overrides, and verify escalation paths. [N6.1.2](../discovery/neon.md#L165)
  - (*Facts:* responder availability, MTTA, false-page rate, service ownership mapping; *Current vs PIT:* Current=who is on-call right now; PIT=who was paged, acknowledged, and escalated during a past outage window).
  - Additional proposed evidence: `ServiceCatalog -> EscalationPolicy -> OnCallSchedule -> Responder -> PagerAlert`.
- **INC-OPS-13** · Who is on call for the billing API right now, and who is the escalation contact? (preserved legacy wording).
  - Required evidence: active on-call rota/schedule service-to-team ownership mapping escalation policy contacts

### Paging and escalation

*Role/system:* on-call engineer; monitoring and paging system. *Lifecycle:* signal → alert → page → acknowledge → resolve or escalate.

**Proposed records and links** — page ↔ alert, responder, acknowledgement time, escalation step.

- **F6.1.3** · review a missed page. [F6.1.3](../discovery/fable.md#L210)
  - [page log, schedule, contact methods]. Now: unacknowledged pages. As-of: the acknowledgement timeline.
- **INC-OPS-03** · Are the right service owners engaged, is Support synced on external messaging, and does Security need to join? (preserved legacy wording).
  - Required evidence: declared pdlc:OWNED_BY (Component|Incident -> pdlc:Team|core:Entity, core_intent_weights.who_is); support.escalated_to.recorded -> support:SupportTicket -[ESCALATED_TO]-> incops:R01Incident (support:escalation); security:AccessGrant (no incident/triage link)
- **INC-OPS-05a** · Which critical alerts are still awaiting acknowledgement? (preserved legacy wording).
  - Required evidence: Alerting/paging records lacking acknowledgment within threshold

### Alert Storm Suppression & Telemetry Blind-Spot Recovery

**Role / Source System:** SRE / On-Call Engineer / Observability Stack (Datadog/Prometheus) + Paging (PagerDuty) | **Lifecycle:** `Instrumented -> Alerting -> Paged -> Acknowledged -> Resolved/Tuned`

**Proposed records and links** — `TelemetryPipeline -> AlertStorm -> DedupRule/Mute -> FallbackHealthCheck -> Incident`.

- **N6.1.3** · Detect broken metrics ingestion or silence cascading downstream alerts to isolate root symptom. [N6.1.3](../discovery/neon.md#L166)
  - (*Facts:* collector health, synthetic probe status, dependency graph, active mute rules; *Current vs PIT:* Current=live pipeline health and active silences; PIT=telemetry gap timestamps where SLA/monitoring data was incomplete).

## Incident Response

### Declaration and severity

*Role/system:* incident commander; incident management tool and chat channel. *Lifecycle:* declared → triaged → mitigating → mitigated → resolved → closed.

**Proposed records and links** — incident ↔ severity, affected services, commander, start time.

- **F6.2.1** · classify severity. [F6.2.1](../discovery/fable.md#L215)
  - [customer impact, scope, service objectives, data risk]. Now: current severity. As-of: the severity at each stage, because it changes during an incident.
- **INC-OPS-05b** · Did monitoring record a customer-visible outage without a corresponding incident declaration? (preserved legacy wording).
  - Required evidence: External APM/error-rate/synthetic telemetry correlated with absence of incident record
- **INC-OPS-09** · Which near-misses or self-healed degradations narrowly avoided major outage and still need follow-up fixes? (preserved legacy wording).
  - Required evidence: none (no near-miss, self-healed degradation, or follow-up fix tracking schema in any of the 8 packs)

### Coordination and mitigation

*Role/system:* incident commander; incident management tool and chat channel. *Lifecycle:* declared → triaged → mitigating → mitigated → resolved → closed.

**Proposed records and links** — incident ↔ timeline, roles, actions, related changes, runbooks.

- **INC-OPS-02** · identify the likely triggering change. [F6.2.2](../discovery/fable.md#L216)
  - [incident start, recent deployments, configuration changes, dependencies]. Now: mitigation status. As-of: the system state and deployed versions at incident start.
- **INC-OPS-02** · What deploys, feature-flag flips, or config/infra changes hit service X in the 24 hours before symptoms began? (preserved legacy wording).
  - Required evidence: pdlc.service.deployed -> pdlc:Deployment(environment,artifact_id,started_at) -[DEPLOYED_TO]-> pdlc:Component(catalog_name) and -[DEPLOYS]-> pdlc:Change(repo,number); incops.associated_deployment.recorded -> incops:R01Incident -[ASSOCIATED_DEPLOYMENT]-> pdlc:Deployment (incops:deployment_history); pdlc.incident.detected -> pdlc:Incident -[AFFECTS]-> pdlc:Component and -[OCCURRED_ON]-> pdlc:Deployment
- **N6.2.1** · Declare Sev-1 outage, assign Tech/Comms leads, correlate recent deploys, and execute traffic shift/rollback. [N6.2.1](../discovery/neon.md#L171)
  - (*Facts:* customer impact scope, blast radius, recent change timeline, mitigation hypothesis; *Current vs PIT:* Current=live incident state and active mitigation owner; PIT=minute-by-minute immutable incident timeline of state transitions and system conditions).
  - Additional proposed evidence: `Incident -> Severity -> ICRoles -> AffectedServices -> DeployEvent -> MitigationAction`.
- **INC-OPS-04** · Which mitigation options were recorded, and which action was taken? (preserved legacy wording).
  - Required evidence: A source for each mitigation option and the recorded action taken.

### Major incident and disaster recovery (exceptional)

*Role/system:* incident commander; incident management tool and chat channel. *Lifecycle:* declared → triaged → mitigating → mitigated → resolved → closed.

**Proposed records and links** — incident ↔ recovery plan, backups, executive contact, vendor escalation.

- **F6.2.3** · decide a regional failover. [F6.2.3](../discovery/fable.md#L217)
  - [replication state, data-loss exposure, runbook, authority]. Now: recovery progress. As-of: the last consistent recovery point.
- **N6.3.3** · Execute semi-annual production backup restore and regional failover game day. [N6.3.3](../discovery/neon.md#L180)
  - (*Facts:* target RTO/RPO, backup integrity checksum, failover elapsed time, uncovered runbook gaps; *Current vs PIT:* Current=latest backup health and DR readiness grade; PIT=dated drill execution record and measured RTO/RPO retained for SOC 2/enterprise audits).
  - Additional proposed evidence: `DRPlan -> DrillExecution -> BackupSnapshot -> MeasuredRTO/RPO -> AuditEvidence`.

### Third-party outage (exceptional; shared with Procurement)

*Role/system:* incident commander; incident management tool and chat channel. *Lifecycle:* declared → triaged → mitigating → mitigated → resolved → closed.

**Proposed records and links** — incident ↔ vendor, vendor status, contract service terms.

- **F6.2.4** · assemble a vendor credit claim. [F6.2.4](../discovery/fable.md#L218)
  - [outage window, contract terms, impact evidence]. Now: vendor status. As-of: the contract terms during the outage.

### Dual-Track Security/Availability Escalation

**Role / Source System:** Incident Commander (IC) & Comms Lead / Incident Platform (incident.io) + Status Page | **Lifecycle:** `Declared -> Mobilized -> Mitigated -> Resolved -> Closed`

**Proposed records and links** — `OpsIncident -> SecurityIncident -> EvidenceSnapshot -> RestrictedChannel -> LegalLead`.

- **N6.2.3** · Restrict incident channel access, preserve volatile memory/logs, and transfer command to Security IR. [N6.2.3](../discovery/neon.md#L173)
  - (*Facts:* suspicious IOCs, traffic anomalies, affected host snapshots, privilege boundaries; *Current vs PIT:* Current=active lead commander and channel ACLs; PIT=exact pivot timestamp and pre-restriction log/artifact state preserved for forensics).

## Stakeholder Communication

### Status page and customer notices (shared with Support)

*Role/system:* communications lead; status page and support tooling. *Lifecycle:* draft → approve → publish → update → final.

**Proposed records and links** — update ↔ incident, affected components, approver, publication time.

- **F6.3.1** · draft an update. [F6.3.1](../discovery/fable.md#L223)
  - [confirmed impact, mitigation, next update time]. Now: the live status. As-of: what was published at each time.
- **N6.2.2** · Publish 30-minute external status updates and issue RFO (Reason for Outage) summary to enterprise accounts. [N6.2.2](../discovery/neon.md#L172)
  - (*Facts:* verified impact scope, workaround, next update ETA, legal/comms review for RFO; *Current vs PIT:* Current=live banner on public status page; PIT=exact disclosures and timestamps published externally during the incident).
  - Additional proposed evidence: `Incident -> StatusPageUpdate -> AffectedTenants -> SupportMacro -> ExecBriefing`.
- **INC-OPS-06b** · Were the promised customer updates sent on schedule? (preserved legacy wording).
  - Required evidence: Timestamps of published status updates vs severity comms cadence policy
- **SUP-TKT-06b** · Which affected customers received the incident update? (preserved legacy wording).
  - Required evidence: Outbound customer message logs compared against latest incident update timestamp

### Impact assessment (shared with Sales, Support, Finance)

*Role/system:* communications lead; status page and support tooling. *Lifecycle:* draft → approve → publish → update → final.

**Proposed records and links** — incident ↔ tenants, service terms, cases, credits.

- **F6.3.2** · list customers who breached contractual uptime this month. [F6.3.2](../discovery/fable.md#L224)
  - [downtime per tenant, contract thresholds]. Now: the running estimate. As-of: the final impact figure once the incident is closed.
- **INC-OPS-01** · What production incidents are active, who is IC, what customer capabilities are degraded, and what is the mitigation plan? (preserved legacy wording).
  - Required evidence: incops.incident.opened/updated/resolved -> incops:R01Incident(status,service,region,severity,summary,message); pdlc.incident.detected/resolved -> pdlc:Incident(lifecycle:detected|resolved,AFFECTS->pdlc:Component); declared pdlc:OWNED_BY & pdlc:DEPENDS_ON
- **INC-OPS-10** · What happened minute-by-minute in INC-X—detection, declaration, mitigation, and exact customer-impact window? (preserved legacy wording).
  - Required evidence: incops.incident.opened/updated/resolved -> incops:R01Incident(scope,incident_key,status,message,root_cause_note,resolution_summary,update_seq); pdlc.incident.detected/resolved -> pdlc:Incident(incident_id,lifecycle:detected|resolved); declared pdlc.incident.reported (no projection) and lifecycle state mitigated (no writer)
- **SLS-DL-09b** · Which outages affected this customer in the period before renewal? (preserved legacy wording).
  - Required evidence: Incident Ops historical outage impact records for renewing account

### Contractual SLA Uptime Accounting & Breach Verification

**Role / Source System:** Reliability Lead & Engineering Managers / Postmortem Repo + Issue Tracker + Service Catalog | **Lifecycle:** `Drafted -> Reviewed -> Actions Tracked -> Verified -> Archived`

**Proposed records and links** — `Incident -> MaintenanceWindow -> TenantImpactLog -> MonthlyUptimeLedger -> CreditClaim`.

- **N6.3.2** · Certify monthly uptime percentage per region/tier and validate enterprise SLA breach claim. [N6.3.2](../discovery/neon.md#L179)
  - (*Facts:* verified customer-facing outage minutes, scheduled maintenance exclusions, custom SLA clauses; *Current vs PIT:* Current=MTD uptime budget; PIT=locked monthly uptime calculation for a specific historical billing month).
- **INC-OPS-06a** · Which customers' uptime commitments were breached during this incident? (preserved legacy wording).
  - Required evidence: Incident customer-impact duration compared against contractual uptime SLA

## Learning and Reliability

### Post-incident review

*Role/system:* reliability engineer; review documents, issue tracker, service catalogue. *Lifecycle:* review drafted → reviewed → actions tracked → verified.

**Proposed records and links** — review ↔ incident, timeline, contributing factors, actions.

- **F6.4.1** · build a timeline. [F6.4.1](../discovery/fable.md#L229)
  - [alerts, chat log, deployments, actions]. Now: draft review. As-of: the facts as known during the incident versus those learned later.
- **N6.3.1** · Facilitate blameless review within 5 business days and track high-priority preventive actions to closure. [N6.3.1](../discovery/neon.md#L178)
  - (*Facts:* timeline, 5-whys/contributing factors, detection/mitigation gaps, action owners/due dates; *Current vs PIT:* Current=open overdue postmortem action items; PIT=system architecture and assumptions documented as true when the incident occurred).
  - Additional proposed evidence: `Incident -> PostmortemDoc -> ContributingFactors -> ActionItem(Jira) -> PrioritySLA`.
- **INC-OPS-07** · Which SEV-1/SEV-2 incidents from the past 30 days still lack a completed, reviewed postmortem? (preserved legacy wording).
  - Required evidence: incops:R01Incident(severity,resolution_summary,confirmed_root_cause); pdlc:Incident(severity,lifecycle:detected|mitigated|resolved|postmortem_done) via pdlc.incident.detected/resolved
- **INC-OPS-12** · What share of recent incidents were caused by our own releases/config changes vs third-party dependencies? (preserved legacy wording).
  - Required evidence: incops.associated_deployment.recorded -> incops:R01Incident -[ASSOCIATED_DEPLOYMENT]-> pdlc:Deployment (incops:deployment_history) & incops:R01Incident.confirmed_root_cause; pdlc.incident.detected -> pdlc:Incident -[OCCURRED_ON]-> pdlc:Deployment; pdlc.service.deployed -> pdlc:Deployment -[DEPLOYS]-> pdlc:Change; pdlc.release.published -> pdlc:Release -[INCLUDES]-> pdlc:Change; declared pdlc:ATTRIBUTED_TO (no writer)
- **INC-OPS-14** · What cause did the investigation confirm for this incident? (preserved legacy wording).
  - Required evidence: A permitted matching incident and its confirmed_root_cause with the source resolution event. If absent, report no recorded confirmed cause.

### Corrective action tracking (shared with Software Delivery)

*Role/system:* reliability engineer; review documents, issue tracker, service catalogue. *Lifecycle:* review drafted → reviewed → actions tracked → verified.

**Proposed records and links** — action ↔ review, owner, due date, linked work item.

- **INC-OPS-08** · report overdue actions from severe incidents. [F6.4.2](../discovery/fable.md#L230)
  - [actions, owners, due dates]. Now: open actions. As-of: whether an action was complete before a recurrence.
- **INC-OPS-08** · Which high-priority corrective actions are overdue, unassigned, or silently dropped from engineering backlogs? (preserved legacy wording).
  - Required evidence: pdlc.ticket.created/updated/closed -> pdlc:WorkItem(tracker,external_key,title,work_type,resolution,lifecycle:open|in_progress|done|cancelled); declared WorkItem.priority and WorkItem.assignees (no projection writers)

### Service objectives and trend analysis (historical)

*Role/system:* reliability engineer; review documents, issue tracker, service catalogue. *Lifecycle:* review drafted → reviewed → actions tracked → verified.

**Proposed records and links** — service ↔ objective, measurements, incidents, error allowance.

- **F6.4.3** · report quarterly availability per service. [F6.4.3](../discovery/fable.md#L231)
  - [measurements, incident windows, exclusions]. Now: remaining error allowance. As-of: the closed period's result under the objective then defined.
- **N6.1.1** · Evaluate rolling 28-day error-budget burn and trigger reliability freeze if exhausted. [N6.1.1](../discovery/neon.md#L164)
  - (*Facts:* request success/latency SLIs, SLO target, burn rate, owning team; *Current vs PIT:* Current=live rolling burn rate and remaining budget; PIT=historical monthly SLO attainment vs contractual uptime commitments).
  - Additional proposed evidence: `Service -> SLI/SLO -> TelemetrySeries -> ErrorBudget -> OwningTeam`.
- **INC-OPS-11** · Which services, failure modes, or unfinished action items caused repeat incidents over the last two quarters? (preserved legacy wording).
  - Required evidence: incops:R01Incident(service,confirmed_root_cause,root_cause_note); pdlc.incident.detected -> pdlc:Incident -[AFFECTS]-> pdlc:Component(catalog_name); declared pdlc:ATTRIBUTED_TO (Incident->Change|WorkItem, no writer) & pdlc:LEARNED_FROM (Lesson->Incident|Change, no writer); pdlc:WorkItem(lifecycle)

### Service catalogue and runbooks

*Role/system:* reliability engineer; review documents, issue tracker, service catalogue. *Lifecycle:* review drafted → reviewed → actions tracked → verified.

**Proposed records and links** — service ↔ owning team, dependencies, runbook, tier.

- **F6.4.4** · find services with no current owner after a reorganisation. [F6.4.4](../discovery/fable.md#L232)
  - [catalogue, team list]. Now: current owner. As-of: the owner at the time of an incident.

