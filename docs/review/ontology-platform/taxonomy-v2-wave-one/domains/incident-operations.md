# Incident Operations

**Accountable domain:** Incident Operations

**Proposed ontology families:** Service reliability, incident command, impact and recovery

Owns operational impact and coordinated response. Security owns confidentiality investigations; Support supplies account-specific delivery evidence.

### Detection and On-Call

**Included work:** Monitoring and alerting, On-call scheduling, Paging and escalation, Alert Storm Suppression & Telemetry Blind-Spot Recovery

**Accountable roles and proposed sources:**
- Role/system: on-call engineer; monitoring and paging system. Lifecycle: signal → alert → page → acknowledge → resolve or escalate.
- Role / Source System: SRE / On-Call Engineer / Observability Stack (Datadog/Prometheus) + Paging (PagerDuty) | Lifecycle: Instrumented -> Alerting -> Paged -> Acknowledged -> Resolved/Tuned

**Adjacent ownership boundary:** Owns operational impact and coordinated response. Security owns confidentiality investigations; Support supplies account-specific delivery evidence.

#### Monitoring and alerting

**Monitoring and alerting** — alert ↔ service, rule, threshold, runbook, owning team. 

Candidate accountable role: on-call engineer

Single-task capability; further task discrimination is untested.

- **TASK-F6.1.1** · tune a noisy alert
  - tune a noisy alert [firing history, actionability, service objective]. Now: currently firing alerts. As-of: the rule and threshold when an alert fired or failed to fire. Proposed records: alert ↔ service, rule, threshold, runbook, owning team.

#### On-call scheduling

**On-call scheduling** — schedule ↔ service, person, rotation, override, escalation policy. 

Candidate accountable role: on-call engineer

- **TASK-F6.1.2** · fill a coverage gap
  - fill a coverage gap [schedule, leave records, eligible responders]. Now: who is on call now. As-of: who was on call at incident start. Proposed records: schedule ↔ service, person, rotation, override, escalation policy.
- **TASK-N6.1.2** · Audit weekly noisy alerts, maintain follow-the-sun overrides, and verify escalation paths
  - Audit weekly noisy alerts, maintain follow-the-sun overrides, and verify escalation paths (*Facts:* responder availability, MTTA, false-page rate, service ownership mapping; *Current vs PIT:* Current=who is on-call right now; PIT=who was paged, acknowledged, and escalated during a past outage window). Proposed records: `ServiceCatalog -> EscalationPolicy -> OnCallSchedule -> Responder -> PagerAlert`.
- **INC-OPS-13** · On-call & service-owner lookup
  - Who is on call for the billing API right now, and who is the escalation contact? Earlier evidence requirement: active on-call rota/schedule service-to-team ownership mapping escalation policy contacts

#### Paging and escalation

**Paging and escalation** — page ↔ alert, responder, acknowledgement time, escalation step. 

Candidate accountable role: on-call engineer

- **TASK-F6.1.3** · review a missed page
  - review a missed page [page log, schedule, contact methods]. Now: unacknowledged pages. As-of: the acknowledgement timeline. Proposed records: page ↔ alert, responder, acknowledgement time, escalation step.
- **INC-OPS-03** · Cross-team paging & comms alignment
  - Are the right service owners engaged, is Support synced on external messaging, and does Security need to join? Earlier evidence requirement: declared pdlc:OWNED_BY (Component|Incident -> pdlc:Team|core:Entity, core_intent_weights.who_is); support.escalated_to.recorded -> support:SupportTicket -[ESCALATED_TO]-> incops:R01Incident (support:escalation); security:AccessGrant (no incident/triage link)
- **INC-OPS-05a** · Unacknowledged critical alert check
  - Which critical alerts are still awaiting acknowledgement? Earlier evidence requirement: Alerting/paging records lacking acknowledgment within threshold

#### Alert Storm Suppression & Telemetry Blind-Spot Recovery

**Alert Storm Suppression & Telemetry Blind-Spot Recovery** — `TelemetryPipeline -> AlertStorm -> DedupRule/Mute -> FallbackHealthCheck -> Incident`. 

Candidate accountable role: SRE

Single-task capability; further task discrimination is untested.

- **TASK-N6.1.3** · Detect broken metrics ingestion or silence cascading downstream alerts to isolate root symptom
  - Detect broken metrics ingestion or silence cascading downstream alerts to isolate root symptom (*Facts:* collector health, synthetic probe status, dependency graph, active mute rules; *Current vs PIT:* Current=live pipeline health and active silences; PIT=telemetry gap timestamps where SLA/monitoring data was incomplete). Proposed records: `TelemetryPipeline -> AlertStorm -> DedupRule/Mute -> FallbackHealthCheck -> Incident`.

### Incident Response

**Included work:** Declaration and severity, Coordination and mitigation, Major incident and disaster recovery (exceptional), Third-party outage (exceptional; shared with Procurement), Dual-Track Security/Availability Escalation

**Accountable roles and proposed sources:**
- Role/system: incident commander; incident management tool and chat channel. Lifecycle: declared → triaged → mitigating → mitigated → resolved → closed.
- Role / Source System: Incident Commander (IC) & Comms Lead / Incident Platform (incident.io) + Status Page | Lifecycle: Declared -> Mobilized -> Mitigated -> Resolved -> Closed

**Adjacent ownership boundary:** Owns operational impact and coordinated response. Security owns confidentiality investigations; Support supplies account-specific delivery evidence.

#### Declaration and severity

**Declaration and severity** — incident ↔ severity, affected services, commander, start time. 

Candidate accountable role: incident commander

- **TASK-F6.2.1** · classify severity
  - classify severity [customer impact, scope, service objectives, data risk]. Now: current severity. As-of: the severity at each stage, because it changes during an incident. Proposed records: incident ↔ severity, affected services, commander, start time.
- **INC-OPS-05b** · Undeclared customer-visible outage check
  - Did monitoring record a customer-visible outage without a corresponding incident declaration? Earlier evidence requirement: External APM/error-rate/synthetic telemetry correlated with absence of incident record
- **INC-OPS-09** · Near-miss & partial-degradation capture
  - Which near-misses or self-healed degradations narrowly avoided major outage and still need follow-up fixes? Earlier evidence requirement: none (no near-miss, self-healed degradation, or follow-up fix tracking schema in any of the 8 packs)

#### Coordination and mitigation

**Coordination and mitigation** — incident ↔ timeline, roles, actions, related changes, runbooks. 

Candidate accountable role: incident commander

- **INC-OPS-02** · Recent-change correlation
  - identify the likely triggering change [incident start, recent deployments, configuration changes, dependencies]. Now: mitigation status. As-of: the system state and deployed versions at incident start. Proposed records: incident ↔ timeline, roles, actions, related changes, runbooks.
  - What deploys, feature-flag flips, or config/infra changes hit service X in the 24 hours before symptoms began? Earlier evidence requirement: pdlc.service.deployed -> pdlc:Deployment(environment,artifact_id,started_at) -[DEPLOYED_TO]-> pdlc:Component(catalog_name) and -[DEPLOYS]-> pdlc:Change(repo,number); incops.associated_deployment.recorded -> incops:R01Incident -[ASSOCIATED_DEPLOYMENT]-> pdlc:Deployment (incops:deployment_history); pdlc.incident.detected -> pdlc:Incident -[AFFECTS]-> pdlc:Component and -[OCCURRED_ON]-> pdlc:Deployment
- **TASK-N6.2.1** · Declare Sev-1 outage, assign Tech/Comms leads, correlate recent deploys, and execute traffic shift/rollback
  - Declare Sev-1 outage, assign Tech/Comms leads, correlate recent deploys, and execute traffic shift/rollback (*Facts:* customer impact scope, blast radius, recent change timeline, mitigation hypothesis; *Current vs PIT:* Current=live incident state and active mitigation owner; PIT=minute-by-minute immutable incident timeline of state transitions and system conditions). Proposed records: `Incident -> Severity -> ICRoles -> AffectedServices -> DeployEvent -> MitigationAction`.
- **INC-OPS-01** · Active incident state & blast-radius view
  - What production incidents are active, who is IC, what customer capabilities are degraded, and what is the mitigation plan? Earlier evidence requirement: incops.incident.opened/updated/resolved -> incops:R01Incident(status,service,region,severity,summary,message); pdlc.incident.detected/resolved -> pdlc:Incident(lifecycle:detected|resolved,AFFECTS->pdlc:Component); declared pdlc:OWNED_BY & pdlc:DEPENDS_ON
- **INC-OPS-04** · Recorded mitigation options and actions taken
  - Which mitigation options were recorded, and which action was taken? Earlier evidence requirement: A source for each mitigation option and the recorded action taken.

#### Major incident and disaster recovery (exceptional)

**Major incident and disaster recovery (exceptional)** — incident ↔ recovery plan, backups, executive contact, vendor escalation. 

Candidate accountable role: incident commander

Single-task capability; further task discrimination is untested.

- **TASK-F6.2.3** · decide a regional failover
  - decide a regional failover [replication state, data-loss exposure, runbook, authority]. Now: recovery progress. As-of: the last consistent recovery point. Proposed records: incident ↔ recovery plan, backups, executive contact, vendor escalation.

#### Third-party outage (exceptional; shared with Procurement)

**Third-party outage (exceptional; shared with Procurement)** — incident ↔ vendor, vendor status, contract service terms. 

Candidate accountable role: incident commander

Single-task capability; further task discrimination is untested.

- **TASK-F6.2.4** · assemble a vendor credit claim
  - assemble a vendor credit claim [outage window, contract terms, impact evidence]. Now: vendor status. As-of: the contract terms during the outage. Proposed records: incident ↔ vendor, vendor status, contract service terms.

#### Dual-Track Security/Availability Escalation

**Dual-Track Security/Availability Escalation** — `OpsIncident -> SecurityIncident -> EvidenceSnapshot -> RestrictedChannel -> LegalLead`. 

Candidate accountable role: Incident Commander (IC) & Comms Lead

Single-task capability; further task discrimination is untested.

- **TASK-N6.2.3** · Restrict incident channel access, preserve volatile memory/logs, and transfer command to Security IR
  - Restrict incident channel access, preserve volatile memory/logs, and transfer command to Security IR (*Facts:* suspicious IOCs, traffic anomalies, affected host snapshots, privilege boundaries; *Current vs PIT:* Current=active lead commander and channel ACLs; PIT=exact pivot timestamp and pre-restriction log/artifact state preserved for forensics). Proposed records: `OpsIncident -> SecurityIncident -> EvidenceSnapshot -> RestrictedChannel -> LegalLead`.

### Stakeholder Communication

**Included work:** Status page and customer notices (shared with Support), Impact assessment (shared with Sales, Support, Finance), Contractual SLA Uptime Accounting & Breach Verification

**Accountable roles and proposed sources:**
- Role/system: communications lead; status page and support tooling. Lifecycle: draft → approve → publish → update → final.
- Role / Source System: Reliability Lead & Engineering Managers / Postmortem Repo + Issue Tracker + Service Catalog | Lifecycle: Drafted -> Reviewed -> Actions Tracked -> Verified -> Archived

**Adjacent ownership boundary:** Owns operational impact and coordinated response. Security owns confidentiality investigations; Support supplies account-specific delivery evidence.

#### Status page and customer notices (shared with Support)

**Status page and customer notices (shared with Support)** — update ↔ incident, affected components, approver, publication time. Message version → supersedes earlier notice → intended recipient → transmission and delivery receipt.

Candidate accountable role: communications lead

- **TASK-F6.3.1** · draft an update
  - draft an update [confirmed impact, mitigation, next update time]. Now: the live status. As-of: what was published at each time. Proposed records: update ↔ incident, affected components, approver, publication time.
- **TASK-N6.2.2** · Publish 30-minute external status updates and issue RFO (Reason for Outage) summary to enterprise accounts
  - Publish 30-minute external status updates and issue RFO (Reason for Outage) summary to enterprise accounts (*Facts:* verified impact scope, workaround, next update ETA, legal/comms review for RFO; *Current vs PIT:* Current=live banner on public status page; PIT=exact disclosures and timestamps published externally during the incident). Proposed records: `Incident -> StatusPageUpdate -> AffectedTenants -> SupportMacro -> ExecBriefing`.
- **INC-OPS-06b** · Incident status-update cadence check
  - Were the promised customer updates sent on schedule? Earlier evidence requirement: Timestamps of published status updates vs severity comms cadence policy
- **SUP-TKT-06b** · Impacted-customer incident update delivery check
  - Which affected customers received the incident update? Earlier evidence requirement: Outbound customer message logs compared against latest incident update timestamp

#### Impact assessment (shared with Sales, Support, Finance)

**Impact assessment (shared with Sales, Support, Finance)** — incident ↔ tenants, service terms, cases, credits. 

Candidate accountable role: communications lead

- **TASK-F6.3.2** · list customers who breached contractual uptime this month
  - list customers who breached contractual uptime this month [downtime per tenant, contract thresholds]. Now: the running estimate. As-of: the final impact figure once the incident is closed. Proposed records: incident ↔ tenants, service terms, cases, credits.
- **SLS-DL-09b** · Pre-renewal customer outage impact summary
  - Which outages affected this customer in the period before renewal? Earlier evidence requirement: Incident Ops historical outage impact records for renewing account

#### Contractual SLA Uptime Accounting & Breach Verification

**Contractual SLA Uptime Accounting & Breach Verification** — `Incident -> MaintenanceWindow -> TenantImpactLog -> MonthlyUptimeLedger -> CreditClaim`. 

Candidate accountable role: Reliability Lead & Engineering Managers

- **TASK-N6.3.2** · Certify monthly uptime percentage per region/tier and validate enterprise SLA breach claim
  - Certify monthly uptime percentage per region/tier and validate enterprise SLA breach claim (*Facts:* verified customer-facing outage minutes, scheduled maintenance exclusions, custom SLA clauses; *Current vs PIT:* Current=MTD uptime budget; PIT=locked monthly uptime calculation for a specific historical billing month). Proposed records: `Incident -> MaintenanceWindow -> TenantImpactLog -> MonthlyUptimeLedger -> CreditClaim`.
- **INC-OPS-06a** · Enterprise uptime SLA exposure check
  - Which customers' uptime commitments were breached during this incident? Earlier evidence requirement: Incident customer-impact duration compared against contractual uptime SLA

### Learning and Reliability

**Included work:** Post-incident review, Corrective action tracking (shared with Software Delivery), Service objectives and trend analysis (historical), Service catalogue and runbooks, Live error-budget governance

**Accountable roles and proposed sources:**
- Role/system: reliability engineer; review documents, issue tracker, service catalogue. Lifecycle: review drafted → reviewed → actions tracked → verified.
- Role / Source System: SRE / On-Call Engineer / Observability Stack (Datadog/Prometheus) + Paging (PagerDuty) | Lifecycle: Instrumented -> Alerting -> Paged -> Acknowledged -> Resolved/Tuned

**Adjacent ownership boundary:** Owns operational impact and coordinated response. Security owns confidentiality investigations; Support supplies account-specific delivery evidence.

#### Post-incident review

**Post-incident review** — review ↔ incident, timeline, contributing factors, actions. 

Candidate accountable role: reliability engineer

- **TASK-F6.4.1** · build a timeline
  - build a timeline [alerts, chat log, deployments, actions]. Now: draft review. As-of: the facts as known during the incident versus those learned later. Proposed records: review ↔ incident, timeline, contributing factors, actions.
- **TASK-N6.3.1** · Facilitate blameless review within 5 business days and track high-priority preventive actions to closure
  - Facilitate blameless review within 5 business days and track high-priority preventive actions to closure (*Facts:* timeline, 5-whys/contributing factors, detection/mitigation gaps, action owners/due dates; *Current vs PIT:* Current=open overdue postmortem action items; PIT=system architecture and assumptions documented as true when the incident occurred). Proposed records: `Incident -> PostmortemDoc -> ContributingFactors -> ActionItem(Jira) -> PrioritySLA`.
- **INC-OPS-07** · Postmortem completion & timeliness check
  - Which SEV-1/SEV-2 incidents from the past 30 days still lack a completed, reviewed postmortem? Earlier evidence requirement: incops:R01Incident(severity,resolution_summary,confirmed_root_cause); pdlc:Incident(severity,lifecycle:detected|mitigated|resolved|postmortem_done) via pdlc.incident.detected/resolved
- **INC-OPS-10** · Exact incident timeline & impact audit
  - What happened minute-by-minute in INC-X—detection, declaration, mitigation, and exact customer-impact window? Earlier evidence requirement: incops.incident.opened/updated/resolved -> incops:R01Incident(scope,incident_key,status,message,root_cause_note,resolution_summary,update_seq); pdlc.incident.detected/resolved -> pdlc:Incident(incident_id,lifecycle:detected|resolved); declared pdlc.incident.reported (no projection) and lifecycle state mitigated (no writer)
- **INC-OPS-12** · Change-triggered vs external outage split
  - What share of recent incidents were caused by our own releases/config changes vs third-party dependencies? Earlier evidence requirement: incops.associated_deployment.recorded -> incops:R01Incident -[ASSOCIATED_DEPLOYMENT]-> pdlc:Deployment (incops:deployment_history) & incops:R01Incident.confirmed_root_cause; pdlc.incident.detected -> pdlc:Incident -[OCCURRED_ON]-> pdlc:Deployment; pdlc.service.deployed -> pdlc:Deployment -[DEPLOYS]-> pdlc:Change; pdlc.release.published -> pdlc:Release -[INCLUDES]-> pdlc:Change; declared pdlc:ATTRIBUTED_TO (no writer)
- **INC-OPS-14** · Recorded root cause for one incident
  - What cause did the investigation confirm for this incident? Earlier evidence requirement: A permitted matching incident and its confirmed_root_cause with the source resolution event. If absent, report no recorded confirmed cause.

#### Corrective action tracking (shared with Software Delivery)

**Corrective action tracking (shared with Software Delivery)** — action ↔ review, owner, due date, linked work item. 

Candidate accountable role: reliability engineer

Single-task capability; further task discrimination is untested.

- **INC-OPS-08** · Postmortem action-item rot check
  - report overdue actions from severe incidents [actions, owners, due dates]. Now: open actions. As-of: whether an action was complete before a recurrence. Proposed records: action ↔ review, owner, due date, linked work item.
  - Which high-priority corrective actions are overdue, unassigned, or silently dropped from engineering backlogs? Earlier evidence requirement: pdlc.ticket.created/updated/closed -> pdlc:WorkItem(tracker,external_key,title,work_type,resolution,lifecycle:open|in_progress|done|cancelled); declared WorkItem.priority and WorkItem.assignees (no projection writers)

#### Service objectives and trend analysis (historical)

**Service objectives and trend analysis (historical)** — service ↔ objective, measurements, incidents, error allowance. 

Candidate accountable role: reliability engineer

- **TASK-F6.4.3** · report quarterly availability per service
  - report quarterly availability per service [measurements, incident windows, exclusions]. Now: remaining error allowance. As-of: the closed period's result under the objective then defined. Proposed records: service ↔ objective, measurements, incidents, error allowance.
- **INC-OPS-11** · Repeat-incident & systemic-cause trend
  - Which services, failure modes, or unfinished action items caused repeat incidents over the last two quarters? Earlier evidence requirement: incops:R01Incident(service,confirmed_root_cause,root_cause_note); pdlc.incident.detected -> pdlc:Incident -[AFFECTS]-> pdlc:Component(catalog_name); declared pdlc:ATTRIBUTED_TO (Incident->Change|WorkItem, no writer) & pdlc:LEARNED_FROM (Lesson->Incident|Change, no writer); pdlc:WorkItem(lifecycle)

#### Service catalogue and runbooks

**Service catalogue and runbooks** — service ↔ owning team, dependencies, runbook, tier. 

Candidate accountable role: reliability engineer

Single-task capability; further task discrimination is untested.

- **TASK-F6.4.4** · find services with no current owner after a reorganisation
  - find services with no current owner after a reorganisation [catalogue, team list]. Now: current owner. As-of: the owner at the time of an incident. Proposed records: service ↔ owning team, dependencies, runbook, tier.

#### Live error-budget governance

**Live error-budget governance** — Service → objective → rolling observation window → burn rate → freeze decision 

Candidate accountable role: Reliability lead

- **TASK-N6.1.1** · Evaluate rolling 28-day error-budget burn and trigger reliability freeze if exhausted
  - Evaluate rolling 28-day error-budget burn and trigger reliability freeze if exhausted (*Facts:* request success/latency SLIs, SLO target, burn rate, owning team; *Current vs PIT:* Current=live rolling burn rate and remaining budget; PIT=historical monthly SLO attainment vs contractual uptime commitments). Proposed records: `Service -> SLI/SLO -> TelemetrySeries -> ErrorBudget -> OwningTeam`.
- **TASK-C16** · Which services are currently over their agreed burn threshold?
  - Which services are currently over their agreed burn threshold? Proposed records: Service → objective → rolling observation window → burn rate → freeze decision

### Operational Resilience and Continuity

**Included work:** Recovery exercises and continuity

**Accountable roles and proposed sources:**
- Role / Source System: Reliability Lead & Engineering Managers / Postmortem Repo + Issue Tracker + Service Catalog | Lifecycle: Drafted -> Reviewed -> Actions Tracked -> Verified -> Archived

**Adjacent ownership boundary:** Owns operational impact and coordinated response. Security owns confidentiality investigations; Support supplies account-specific delivery evidence.

#### Recovery exercises and continuity

**Recovery exercises and continuity** — Recovery plan → drill → restore evidence, recovery time and corrective action 

Candidate accountable role: Resilience lead

- **TASK-N6.3.3** · Execute semi-annual production backup restore and regional failover game day
  - Execute semi-annual production backup restore and regional failover game day (*Facts:* target RTO/RPO, backup integrity checksum, failover elapsed time, uncovered runbook gaps; *Current vs PIT:* Current=latest backup health and DR readiness grade; PIT=dated drill execution record and measured RTO/RPO retained for SOC 2/enterprise audits). Proposed records: `DRPlan -> DrillExecution -> BackupSnapshot -> MeasuredRTO/RPO -> AuditEvidence`.
- **TASK-C13** · Did the latest restore drill meet its recovery objectives?
  - Did the latest restore drill meet its recovery objectives? Proposed records: Recovery plan → drill → restore evidence, recovery time and corrective action
