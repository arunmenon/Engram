# Security

**Candidate business owner:** Security

**Proposed ontology families:** Identity, security operations, vulnerability and assurance

Owns technical risk and access enforcement. HR supplies effective employment changes; Incident Operations coordinates availability response.

Proposed records and relationships. Tenant-pack verification belongs to Wave 2.

**Owner:** Chief Information Security Officer. **Adjacent families:** HR (identity lifecycle), Software Delivery (secure development, vulnerabilities), Incident Operations (shared response), Procurement (vendor risk), Sales and Support (customer assurance), Legal (privacy).
**Owner:** Chief Information Security Officer (CISO) / VP of Security | **Adjacent Families:** Software Delivery, Incident Operations, Human Resources, Procurement, Sales

## Identity and Access

### Access provisioning

*Role/system:* identity team; identity provider and access-request workflow. *Lifecycle:* request → approve → provision → review → revoke.

**Proposed records and links** — grant ↔ identity, role, system, approver, justification, expiry.

- **F4.1.1** · approve production database access. [F4.1.1](../discovery/fable.md#L134)
  - [requester role, justification, data sensitivity, duration]. Now: current entitlements. As-of: who had access to a system on a past date.
- **SEC-ACC-01** · What systems, roles, and privileged groups can this identity access right now—directly or via inherited groups? (preserved legacy wording).
  - Required evidence: hr.employment.recorded -> hr:Employee(employee_id); security.accessgrant.recorded -> security:AccessGrant(grant_id, resource, granted_on, revoked_on); security.granted_to.recorded -> security:GRANTED_TO(AccessGrant->hr:Employee); security.retrieval.intents.access_holder(GRANTED_TO:5)
- **SEC-ACC-02** · Who currently holds admin or production-data access to system X, and on what basis? (preserved legacy wording).
  - Required evidence: security.accessgrant.recorded -> security:AccessGrant(grant_id, resource, granted_on, revoked_on); security.granted_to.recorded -> security:GRANTED_TO(AccessGrant->hr:Employee); security.retrieval.intents.access_holder(GRANTED_TO:5)
- **SEC-ACC-03** · Who requested and approved this access grant, under what justification/ticket, and when does it expire? (preserved legacy wording).
  - Required evidence: security.accessgrant.recorded -> security:AccessGrant(grant_id, resource, granted_on, revoked_on) (only existing grant node; lacks all four requested attributes)
- **SEC-ACC-14** · Where is my request for read access to the prod analytics DB, and whose approval is it waiting on? (preserved legacy wording).
  - Required evidence: pre-grant access request record target system and workflow status pending approver assignment

### Access review

*Role/system:* identity team; identity provider and access-request workflow. *Lifecycle:* request → approve → provision → review → revoke.

**Proposed records and links** — review ↔ system, reviewer, entitlement snapshot, decisions.

- **F4.1.2** · run a quarterly review of privileged roles. [F4.1.2](../discovery/fable.md#L135)
  - [snapshot, managers, last use]. Now: live entitlements. As-of: the snapshot reviewed, which must be frozen.
  - Same job, additional example: Conduct quarterly access recertification for production, ERP, and HRIS systems. [N4.1.2](../discovery/neon.md#L106)
  - (*Facts:* in-scope user/role snapshot, HRIS active/transfer status, reviewer sign-off, remediation SLA; *Current vs PIT:* Current=open uncertified/revocation items; PIT=immutable entitlement snapshot exported at campaign start and attested disposition at campaign close).
  - Additional proposed evidence: `UARCampaign -> SystemEntitlement -> ManagerAttestation -> RevocationTicket -> AuditEvidence`.
- **SEC-ACC-05** · Can one person both approve a purchase and release its payment? (preserved legacy wording).
  - Required evidence: security:GRANTED_TO(AccessGrant->hr:Employee); procure:APPROVED_BY(Approval->hr:Employee); finance:BILLED_AGAINST(VendorInvoice->procure:PurchaseOrder) and VendorInvoice.settled_on; pdlc:REVIEWS(Review->Change) and pdlc:DEPLOYS(Deployment->Change)
- **SEC-ACC-06** · Which live entitlements in target systems have no matching approved request (direct manual grant)? (preserved legacy wording).
  - Required evidence: security.accessgrant.recorded -> security:AccessGrant(grant_id, resource, granted_on, revoked_on) (single grant stream; no request/approval or target-system reconciliation model)
- **SEC-ACC-09a** · Which shared accounts lack a responsible owner? (preserved legacy wording).
  - Required evidence: Account ownership metadata joined against active HR worker status
- **SEC-ACC-09b** · Which service credentials have gone unused beyond the permitted interval? (preserved legacy wording).
  - Required evidence: Last-used authentication/activity timestamps vs inactivity threshold
- **SEC-ACC-09c** · Which credentials missed their required rotation date? (preserved legacy wording).
  - Required evidence: Secret/key creation or last-rotation timestamps vs rotation policy
- **SEC-ACC-11a** · Which access-review campaigns have passed their due dates? (preserved legacy wording).
  - Required evidence: Recertification campaign schedules, due dates, and reviewer completion state
- **SEC-ACC-11b** · Which revoke decisions from the last access review were actually carried out? (preserved legacy wording).
  - Required evidence: Reviewer 'revoke' decisions reconciled against target-system deprovisioning state
- **SEC-ACC-12** · Who had access to customer production store X during window T1–T2, and who authorized it? (preserved legacy wording).
  - Required evidence: security.accessgrant.recorded -> security:AccessGrant(grant_id, resource, granted_on, revoked_on); security.granted_to.recorded -> security:GRANTED_TO(AccessGrant->hr:Employee); security.retrieval.intents.access_holder(GRANTED_TO:5)

### Joiner, mover, leaver enforcement (shared with HR)

*Role/system:* identity team; identity provider and access-request workflow. *Lifecycle:* request → approve → provision → review → revoke.

**Proposed records and links** — identity ↔ worker record, status, accounts.

- **SEC-ACC-07** · find accounts still active after termination. [F4.1.3](../discovery/fable.md#L136)
  - [termination list, account states, cut-off times]. Now: orphaned accounts now. As-of: the delay between termination and revocation.
- **SEC-ACC-07** · Do any separated employees or expired contractors still hold active accounts, SSO sessions, API tokens, or SSH keys past SLA? (preserved legacy wording).
  - Required evidence: hr.employment.recorded -> hr:Employee(employee_id, employment_status, effective_on); security.accessgrant.recorded -> security:AccessGrant(grant_id, resource, granted_on, revoked_on); security.granted_to.recorded -> security:GRANTED_TO(AccessGrant->hr:Employee); security.requires hr>=1.0
- **SEC-ACC-08** · Which employees moved teams in the last 90 days yet still retain entitlements from their prior role? (preserved legacy wording).
  - Required evidence: hr.employment.recorded -> hr:Employee(employee_id, employment_status, effective_on); security:GRANTED_TO(AccessGrant->hr:Employee)
- **SEC-ACC-10** · Were privileged entitlements suspended for workers on extended leave, and are they tracked for clean restoration? (preserved legacy wording).
  - Required evidence: hr.employment.recorded -> hr:Employee(employee_id, employment_status, effective_on); security.accessgrant.recorded -> security:AccessGrant(grant_id, resource, granted_on, revoked_on); security:GRANTED_TO(AccessGrant->hr:Employee)
- **SEC-ACC-13** · Across the audit period, what share of terminations and denied recertifications met our revocation SLA? (preserved legacy wording).
  - Required evidence: hr.employment.recorded -> hr:Employee(employee_id, employment_status, effective_on); security.accessgrant.recorded -> security:AccessGrant(grant_id, granted_on, revoked_on); security:GRANTED_TO(AccessGrant->hr:Employee)

### Emergency access (exceptional)

*Role/system:* identity team; identity provider and access-request workflow. *Lifecycle:* request → approve → provision → review → revoke.

**Proposed records and links** — emergency grant ↔ incident, approver, session log, expiry.

- **F4.1.4** · review an emergency session after use. [F4.1.4](../discovery/fable.md#L137)
  - [session log, incident, actions taken]. Now: active emergency grants. As-of: what was done during the session.
- **N4.1.1** · Grant time-boxed production admin role via break-glass/JIT workflow. [N4.1.1](../discovery/neon.md#L105)
  - (*Facts:* requestor identity, ticket/incident link, approver, session TTL, MFA/device posture; *Current vs PIT:* Current=active group memberships and live JIT leases; PIT=who held privileged access to a given production resource at exact timestamp `T`).
  - Additional proposed evidence: `Identity -> Role/Group -> Application/ProdResource -> AccessRequest -> JITSession`.
- **SEC-ACC-04a** · When was this emergency privilege actually used, and when did it expire? (preserved legacy wording).
  - Required evidence: IAM elevation grant logs, usage timestamps, and auto-expiry events
- **SEC-ACC-04b** · Which declared incident authorized that emergency elevation? (preserved legacy wording).
  - Required evidence: Cross-check of elevation justification/ticket IDs against valid Incident Ops records

### Compromised Identity Containment & Emergency Offboarding

**Role / Source System:** IAM & CorpSec Lead / IdP (Okta) + MDM + PAM | **Lifecycle:** `Requested -> Approved -> Provisioned -> Reviewed -> Revoked`

**Proposed records and links** — `Identity -> Device(MDM) -> ActiveSession/Token -> ContainmentAction -> SecIncident`.

- **N4.1.3** · Revoke OAuth/SSO tokens, remote-wipe lost laptop, and rotate exposed credentials. [N4.1.3](../discovery/neon.md#L107)
  - (*Facts:* device serial/encryption status, active refresh tokens, SSH/API keys, last geolocation; *Current vs PIT:* Current=locked account and wiped device state; PIT=pre-containment active sessions, tokens, and file/API access prior to kill timestamp).

## Detection and Security Incident Response

### Alert triage

*Role/system:* security operations analyst; log analytics and case tool. *Lifecycle:* alert → triage → investigate → contain → eradicate → recover → lessons.

**Proposed records and links** — alert ↔ rule, asset, identity, severity, case.

- **F4.2.1** · triage an impossible-travel sign-in. [F4.2.1](../discovery/fable.md#L142)
  - [sign-in events, device, user travel, prior alerts]. Now: the open queue. As-of: the events and rule version at alert time.
  - Same job, additional example: Triage high-severity impossible-travel or IAM privilege-escalation alert. [N4.3.1](../discovery/neon.md#L119)
  - (*Facts:* auth logs, EDR process tree, source IP reputation, user travel/change context; *Current vs PIT:* Current=live alert queue and active detection rule version; PIT=raw immutable log events and rule logic active when the alert fired).
  - Additional proposed evidence: `TelemetryEvent -> DetectionRule -> SecurityAlert -> InvestigationCase -> FalsePositiveTuning`.

### Security incident handling (shared with Incident Operations)

*Role/system:* security operations analyst; log analytics and case tool. *Lifecycle:* alert → triage → investigate → contain → eradicate → recover → lessons.

**Proposed records and links** — case ↔ timeline, affected assets and data, actions, evidence custody.

- **F4.2.2** · scope a compromised credential. [F4.2.2](../discovery/fable.md#L143)
  - [credential, access logs, systems reached, time window]. Now: containment status. As-of: what the credential could reach during the exposure window.
- **N4.3.2** · Lead suspected tenant data exfiltration response, quantify exposed records, and trigger legal notice clock. [N4.3.2](../discovery/neon.md#L120)
  - (*Facts:* compromise timeline, accessed tables/logs, affected customer contracts/DPAs, statutory clocks; *Current vs PIT:* Current=containment phase and notification status; PIT=exact tenant data state, access logs, and contractual notification SLA active at breach time).
  - Additional proposed evidence: `SecurityIncident -> ForensicArtifact -> AffectedTenants -> LegalAssessment -> BreachNotice`.

### Breach notification decision (exceptional; shared with Legal and Support)

*Role/system:* security operations analyst; log analytics and case tool. *Lifecycle:* alert → triage → investigate → contain → eradicate → recover → lessons.

**Proposed records and links** — incident ↔ data categories, affected customers, contract and legal deadlines.

- **F4.2.3** · determine who must be notified. [F4.2.3](../discovery/fable.md#L144)
  - [affected tenants, contract clauses, jurisdiction, discovery time]. Now: notification status. As-of: the facts known at each decision point.

### Historical Log Retention & Threat Retro-Hunting

**Role / Source System:** SecOps Lead / SIEM/SOAR + EDR + IR Case Manager | **Lifecycle:** `Detected -> Triaged -> Contained -> Eradicated -> Recovered -> Post-Incident`

**Proposed records and links** — `ThreatIntelIOC -> LogArchive -> HuntQuery -> HistoricalMatch -> RetroCase`.

- **N4.3.3** · Sweep 180–365 days of immutable cloud/auth logs for newly published adversary IOCs. [N4.3.3](../discovery/neon.md#L121)
  - (*Facts:* IOC hashes/domains/IPs, log retention coverage, query scope, hit correlation; *Current vs PIT:* Current=known clean/compromised host status; PIT=historical activity recorded months earlier reconstructed under today's threat intelligence).

## Vulnerability and Asset Management

### Asset inventory

*Role/system:* vulnerability manager; scanners and asset inventory. *Lifecycle:* discover → assess → assign → remediate → verify → accept (exception).

**Proposed records and links** — asset ↔ owner team, environment, data classification, service.

- **F4.3.1** · find the owner of an unrecognised host. [F4.3.1](../discovery/fable.md#L149)
  - [host identifiers, cloud account, deployment record]. Now: live assets. As-of: assets that existed on a past date, given that cloud resources are short-lived.

### Vulnerability remediation (shared with Software Delivery)

*Role/system:* vulnerability manager; scanners and asset inventory. *Lifecycle:* discover → assess → assign → remediate → verify → accept (exception).

**Proposed records and links** — finding ↔ asset, severity, due date, ticket, fix deployment.

- **F4.3.2** · report overdue critical findings. [F4.3.2](../discovery/fable.md#L150)
  - [findings, policy deadlines, owners]. Now: open findings. As-of: exposure on the date a vulnerability was disclosed.
- **N4.2.1** · Triage weekly scanner findings, deduplicate by service owner, and escalate overdue criticals. [N4.2.1](../discovery/neon.md#L112)
  - (*Facts:* CVSS/exploitability, internet exposure, SLA due date, owning repo/team; *Current vs PIT:* Current=live open vulnerability backlog and SLA breach count; PIT=vulnerability exposure window and mean-time-to-remediate for a past quarter/audit period).
  - Additional proposed evidence: `Vulnerability(CVE) -> Asset/Service -> Severity/EPSS -> RemediationTicket -> CodeOwner`.

### Risk acceptance (exceptional)

*Role/system:* vulnerability manager; scanners and asset inventory. *Lifecycle:* discover → assess → assign → remediate → verify → accept (exception).

**Proposed records and links** — exception ↔ finding, justification, approver, expiry, compensating control.

- **F4.3.3** · renew an expiring exception. [F4.3.3](../discovery/fable.md#L151)
  - [original rationale, current exposure, approver]. Now: active exceptions. As-of: whether an exception was valid at audit time.
- **N4.2.3** · Inventory exposure to a newly disclosed critical library 0-day and issue temporary WAF waiver. [N4.2.3](../discovery/neon.md#L114)
  - (*Facts:* SBOM package versions, deployed container digests, compensating WAF rule, waiver expiration; *Current vs PIT:* Current=unpatched live workloads and active waivers; PIT=exact fleet exposure at advisory disclosure vs full remediation timestamp).
  - Additional proposed evidence: `Advisory -> SBOM/AssetInventory -> MitigationControl -> RiskException -> CISOApproval`.

### Threat Modeling, Architecture Review & Penetration Testing

**Role / Source System:** AppSec & CloudSec Lead / CNAPP + SAST/DAST/SCA + Vuln Tracker | **Lifecycle:** `Detected -> Triaged -> Assigned -> Remediated/Accepted -> Verified`

**Proposed records and links** — `RFC/Feature -> ThreatModel -> PenTestReport -> Finding -> RetestCertificate`.

- **N4.2.2** · Review multi-tenant auth architecture change and track annual pen-test retest closure. [N4.2.2](../discovery/neon.md#L113)
  - (*Facts:* trust boundaries, data flows, pen-test findings, compensating controls, retest proof; *Current vs PIT:* Current=open pen-test findings and latest clean letter of attestation; PIT=design assumptions and accepted residual risks at feature launch date).

## Governance, Risk and Compliance

### Policy management

*Role/system:* compliance lead; policy and control repository. *Lifecycle:* policy → control → test → evidence → audit → remediate.

**Proposed records and links** — policy ↔ version, owner, effective date, acknowledgement.

- **F4.4.1** · publish a revised policy. [F4.4.1](../discovery/fable.md#L156)
  - [changes, approver, effective date, audience]. Now: the current version. As-of: the version in effect when an event occurred.

### Control testing and audit

*Role/system:* compliance lead; policy and control repository. *Lifecycle:* policy → control → test → evidence → audit → remediate.

**Proposed records and links** — control ↔ test, evidence, period, finding, remediation.

- **F4.4.2** · collect change-management evidence for a sample. [F4.4.2](../discovery/fable.md#L157)
  - [sampled changes, approvals, deployment records]. Now: control status. As-of: operation of the control throughout the audit period.
- **N4.4.1** · Monitor control drift and assemble Type II audit evidence package. [N4.4.1](../discovery/neon.md#L126)
  - (*Facts:* control owner, test pass/fail history, exception explanations, audit observation window; *Current vs PIT:* Current=live control passing rate today; PIT=continuous operating effectiveness evidence across the 12-month Type II audit window).
  - Additional proposed evidence: `FrameworkRequirement -> InternalControl -> AutomatedTest -> EvidenceArtifact -> AuditReport`.

### Customer security assurance (shared with Sales)

*Role/system:* compliance lead; policy and control repository. *Lifecycle:* policy → control → test → evidence → audit → remediate.

**Proposed records and links** — questionnaire ↔ answer library, evidence, opportunity, approver.

- **F4.4.3** · answer a prospect's questionnaire. [F4.4.3](../discovery/fable.md#L158)
  - [approved answers, current certifications, exceptions]. Now: the current posture. As-of: what was stated to a customer at signing.
  - Same job, additional example: Complete enterprise prospect SIG/CAIQ questionnaire and share pen-test/SOC 2 under NDA. [N4.4.2](../discovery/neon.md#L127)
  - (*Facts:* verified NDA status, current control answers, architecture/sub-processor list, deal deadline; *Current vs PIT:* Current=latest certified posture and active sub-processors; PIT=exact security representations made to a specific customer at contract signing).
  - Additional proposed evidence: `Opportunity/Account -> SecurityQuestionnaire -> ApprovedAnswerBank -> NDA -> TrustPortalAccess`.

### Privacy and data-subject requests (shared with Legal and Support)

*Role/system:* compliance lead; policy and control repository. *Lifecycle:* policy → control → test → evidence → audit → remediate.

**Proposed records and links** — request ↔ subject, systems holding data, deadline, response.

- **F4.4.4** · fulfil a deletion request. [F4.4.4](../discovery/fable.md#L159)
  - [identity verification, data locations, retention holds]. Now: open requests. As-of: the data held at request time.
  - Same job, additional example: Fulfill verified GDPR erasure request across SaaS prod DBs, backups, and sub-processors within 30 days. [N4.4.3](../discovery/neon.md#L128)
  - (*Facts:* requester identity verification, tenant/controller authority, data store inventory, legal-hold conflicts; *Current vs PIT:* Current=open DSR SLA countdown and active data locations; PIT=point-in-time proof of deletion execution and lawful retention exceptions).
  - Additional proposed evidence: `VendorAssessment/DSRRequest -> DataMap -> SubProcessor -> ExecutionProof -> ClosureNotice`.

