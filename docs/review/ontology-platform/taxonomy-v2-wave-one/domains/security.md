# Security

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

#### Access provisioning

**Access provisioning** — grant ↔ identity, role, system, approver, justification, expiry. Time-bounded authorization → technical grant → principal and resource. Disclosure policy is a separate requirement.

Candidate accountable role: identity team

- **TASK-F4.1.1** · approve production database access
  - approve production database access [requester role, justification, data sensitivity, duration]. Now: current entitlements. As-of: who had access to a system on a past date. Proposed records: grant ↔ identity, role, system, approver, justification, expiry.
- **SEC-ACC-01** · Subject effective-access footprint
  - What systems, roles, and privileged groups can this identity access right now—directly or via inherited groups? Earlier evidence requirement: hr.employment.recorded -> hr:Employee(employee_id); security.accessgrant.recorded -> security:AccessGrant(grant_id, resource, granted_on, revoked_on); security.granted_to.recorded -> security:GRANTED_TO(AccessGrant->hr:Employee); security.retrieval.intents.access_holder(GRANTED_TO:5)
- **SEC-ACC-02** · System/resource privilege roster
  - Who currently holds admin or production-data access to system X, and on what basis? Earlier evidence requirement: security.accessgrant.recorded -> security:AccessGrant(grant_id, resource, granted_on, revoked_on); security.granted_to.recorded -> security:GRANTED_TO(AccessGrant->hr:Employee); security.retrieval.intents.access_holder(GRANTED_TO:5)
- **SEC-ACC-03** · Grant approval & expiry provenance
  - Who requested and approved this access grant, under what justification/ticket, and when does it expire? Earlier evidence requirement: security.accessgrant.recorded -> security:AccessGrant(grant_id, resource, granted_on, revoked_on) (only existing grant node; lacks all four requested attributes)
- **SEC-ACC-12** · Point-in-time access reconstruction
  - Who had access to customer production store X during window T1–T2, and who authorized it? Earlier evidence requirement: security.accessgrant.recorded -> security:AccessGrant(grant_id, resource, granted_on, revoked_on); security.granted_to.recorded -> security:GRANTED_TO(AccessGrant->hr:Employee); security.retrieval.intents.access_holder(GRANTED_TO:5)
- **SEC-ACC-14** · Pending access request status
  - Where is my request for read access to the prod analytics DB, and whose approval is it waiting on? Earlier evidence requirement: pre-grant access request record target system and workflow status pending approver assignment

#### Access review

**Access review** — review ↔ system, reviewer, entitlement snapshot, decisions. 

Candidate accountable role: identity team

- **TASK-F4.1.2** · run a quarterly review of privileged roles
  - run a quarterly review of privileged roles [snapshot, managers, last use]. Now: live entitlements. As-of: the snapshot reviewed, which must be frozen. Proposed records: review ↔ system, reviewer, entitlement snapshot, decisions.
  - Conduct quarterly access recertification for production, ERP, and HRIS systems (*Facts:* in-scope user/role snapshot, HRIS active/transfer status, reviewer sign-off, remediation SLA; *Current vs PIT:* Current=open uncertified/revocation items; PIT=immutable entitlement snapshot exported at campaign start and attested disposition at campaign close). Proposed records: `UARCampaign -> SystemEntitlement -> ManagerAttestation -> RevocationTicket -> AuditEvidence`.
- **SEC-ACC-05** · Segregation-of-duties (SoD) conflict check
  - Can one person both approve a purchase and release its payment? Earlier evidence requirement: security:GRANTED_TO(AccessGrant->hr:Employee); procure:APPROVED_BY(Approval->hr:Employee); finance:BILLED_AGAINST(VendorInvoice->procure:PurchaseOrder) and VendorInvoice.settled_on; pdlc:REVIEWS(Review->Change) and pdlc:DEPLOYS(Deployment->Change)
- **SEC-ACC-06** · Out-of-band / unapproved privilege drift
  - Which live entitlements in target systems have no matching approved request (direct manual grant)? Earlier evidence requirement: security.accessgrant.recorded -> security:AccessGrant(grant_id, resource, granted_on, revoked_on) (single grant stream; no request/approval or target-system reconciliation model)
- **SEC-ACC-11a** · Overdue access recertification campaign status
  - Which access-review campaigns have passed their due dates? Earlier evidence requirement: Recertification campaign schedules, due dates, and reviewer completion state
- **SEC-ACC-11b** · Recertification revoke-decision execution check
  - Which revoke decisions from the last access review were actually carried out? Earlier evidence requirement: Reviewer 'revoke' decisions reconciled against target-system deprovisioning state

#### Joiner, mover, leaver enforcement (shared with HR)

**Joiner, mover, leaver enforcement (shared with HR)** — identity ↔ worker record, status, accounts. 

Candidate accountable role: identity team

- **SEC-ACC-07** · Terminated-worker revocation verification
  - find accounts still active after termination [termination list, account states, cut-off times]. Now: orphaned accounts now. As-of: the delay between termination and revocation. Proposed records: identity ↔ worker record, status, accounts.
  - Do any separated employees or expired contractors still hold active accounts, SSO sessions, API tokens, or SSH keys past SLA? Earlier evidence requirement: hr.employment.recorded -> hr:Employee(employee_id, employment_status, effective_on); security.accessgrant.recorded -> security:AccessGrant(grant_id, resource, granted_on, revoked_on); security.granted_to.recorded -> security:GRANTED_TO(AccessGrant->hr:Employee); security.requires hr>=1.0
- **SEC-ACC-08** · Role-transfer privilege creep check
  - Which employees moved teams in the last 90 days yet still retain entitlements from their prior role? Earlier evidence requirement: hr.employment.recorded -> hr:Employee(employee_id, employment_status, effective_on); security:GRANTED_TO(AccessGrant->hr:Employee)
- **SEC-ACC-10** · Leave-of-absence privilege suspension
  - Were privileged entitlements suspended for workers on extended leave, and are they tracked for clean restoration? Earlier evidence requirement: hr.employment.recorded -> hr:Employee(employee_id, employment_status, effective_on); security.accessgrant.recorded -> security:AccessGrant(grant_id, resource, granted_on, revoked_on); security:GRANTED_TO(AccessGrant->hr:Employee)
- **SEC-ACC-13** · Revocation SLA compliance history
  - Across the audit period, what share of terminations and denied recertifications met our revocation SLA? Earlier evidence requirement: hr.employment.recorded -> hr:Employee(employee_id, employment_status, effective_on); security.accessgrant.recorded -> security:AccessGrant(grant_id, granted_on, revoked_on); security:GRANTED_TO(AccessGrant->hr:Employee)

#### Emergency access (exceptional)

**Emergency access (exceptional)** — emergency grant ↔ incident, approver, session log, expiry. 

Candidate accountable role: identity team

- **TASK-F4.1.4** · review an emergency session after use
  - review an emergency session after use [session log, incident, actions taken]. Now: active emergency grants. As-of: what was done during the session. Proposed records: emergency grant ↔ incident, approver, session log, expiry.
- **TASK-N4.1.1** · Grant time-boxed production admin role via break-glass/JIT workflow
  - Grant time-boxed production admin role via break-glass/JIT workflow (*Facts:* requestor identity, ticket/incident link, approver, session TTL, MFA/device posture; *Current vs PIT:* Current=active group memberships and live JIT leases; PIT=who held privileged access to a given production resource at exact timestamp `T`). Proposed records: `Identity -> Role/Group -> Application/ProdResource -> AccessRequest -> JITSession`.
- **SEC-ACC-04a** · Break-glass & JIT elevation usage and expiry check
  - When was this emergency privilege actually used, and when did it expire? Earlier evidence requirement: IAM elevation grant logs, usage timestamps, and auto-expiry events
- **SEC-ACC-04b** · Break-glass elevation incident-linkage check
  - Which declared incident authorized that emergency elevation? Earlier evidence requirement: Cross-check of elevation justification/ticket IDs against valid Incident Ops records

#### Compromised Identity Containment & Emergency Offboarding

**Compromised Identity Containment & Emergency Offboarding** — `Identity -> Device(MDM) -> ActiveSession/Token -> ContainmentAction -> SecIncident`. 

Candidate accountable role: IAM & CorpSec Lead

Single-task capability; further task discrimination is untested.

- **TASK-N4.1.3** · Revoke OAuth/SSO tokens, remote-wipe lost laptop, and rotate exposed credentials
  - Revoke OAuth/SSO tokens, remote-wipe lost laptop, and rotate exposed credentials (*Facts:* device serial/encryption status, active refresh tokens, SSH/API keys, last geolocation; *Current vs PIT:* Current=locked account and wiped device state; PIT=pre-containment active sessions, tokens, and file/API access prior to kill timestamp). Proposed records: `Identity -> Device(MDM) -> ActiveSession/Token -> ContainmentAction -> SecIncident`.

#### Service identity and credential lifecycle

**Service identity and credential lifecycle** — Non-human identity → owner → credential, expiry, rotation and last use 

Candidate accountable role: Identity security lead

- **SEC-ACC-09a** · Ownerless service/shared account check
  - Which shared accounts lack a responsible owner? Earlier evidence requirement: Account ownership metadata joined against active HR worker status
- **SEC-ACC-09b** · Dormant account & token usage check
  - Which service credentials have gone unused beyond the permitted interval? Earlier evidence requirement: Last-used authentication/activity timestamps vs inactivity threshold
- **SEC-ACC-09c** · Unrotated credential & key policy check
  - Which credentials missed their required rotation date? Earlier evidence requirement: Secret/key creation or last-rotation timestamps vs rotation policy
- **TASK-C09** · Which service credentials lack a current owner or rotation receipt?
  - Which service credentials lack a current owner or rotation receipt? Proposed records: Non-human identity → owner → credential, expiry, rotation and last use

#### Endpoint and device management

**Endpoint and device management** — Assigned device → inventory → posture, containment action and remediation evidence 

Candidate accountable role: Endpoint security lead

Single-task capability; further task discrimination is untested.

- **TASK-C08** · Which managed device still needs containment confirmation?
  - Which managed device still needs containment confirmation? Proposed records: Assigned device → inventory → posture, containment action and remediation evidence

### Detection and Security Incident Response

**Included work:** Alert triage, Security incident handling (shared with Incident Operations), Breach notification decision (exceptional; shared with Legal and Support), Historical Log Retention & Threat Retro-Hunting

**Accountable roles and proposed sources:**
- Role/system: security operations analyst; log analytics and case tool. Lifecycle: alert → triage → investigate → contain → eradicate → recover → lessons.
- Role / Source System: SecOps Lead / SIEM/SOAR + EDR + IR Case Manager | Lifecycle: Detected -> Triaged -> Contained -> Eradicated -> Recovered -> Post-Incident

**Adjacent ownership boundary:** Owns technical risk and access enforcement. HR supplies effective employment changes; Incident Operations coordinates availability response.

#### Alert triage

**Alert triage** — alert ↔ rule, asset, identity, severity, case. 

Candidate accountable role: security operations analyst

Single-task capability; further task discrimination is untested.

- **TASK-F4.2.1** · triage an impossible-travel sign-in
  - triage an impossible-travel sign-in [sign-in events, device, user travel, prior alerts]. Now: the open queue. As-of: the events and rule version at alert time. Proposed records: alert ↔ rule, asset, identity, severity, case.
  - Triage high-severity impossible-travel or IAM privilege-escalation alert (*Facts:* auth logs, EDR process tree, source IP reputation, user travel/change context; *Current vs PIT:* Current=live alert queue and active detection rule version; PIT=raw immutable log events and rule logic active when the alert fired). Proposed records: `TelemetryEvent -> DetectionRule -> SecurityAlert -> InvestigationCase -> FalsePositiveTuning`.

#### Security incident handling (shared with Incident Operations)

**Security incident handling (shared with Incident Operations)** — case ↔ timeline, affected assets and data, actions, evidence custody. 

Candidate accountable role: security operations analyst

- **TASK-F4.2.2** · scope a compromised credential
  - scope a compromised credential [credential, access logs, systems reached, time window]. Now: containment status. As-of: what the credential could reach during the exposure window. Proposed records: case ↔ timeline, affected assets and data, actions, evidence custody.
- **TASK-N4.3.2** · Lead suspected tenant data exfiltration response, quantify exposed records, and trigger legal notice clock
  - Lead suspected tenant data exfiltration response, quantify exposed records, and trigger legal notice clock (*Facts:* compromise timeline, accessed tables/logs, affected customer contracts/DPAs, statutory clocks; *Current vs PIT:* Current=containment phase and notification status; PIT=exact tenant data state, access logs, and contractual notification SLA active at breach time). Proposed records: `SecurityIncident -> ForensicArtifact -> AffectedTenants -> LegalAssessment -> BreachNotice`.

#### Breach notification decision (exceptional; shared with Legal and Support)

**Breach notification decision (exceptional; shared with Legal and Support)** — incident ↔ data categories, affected customers, contract and legal deadlines. 

Candidate accountable role: security operations analyst

Single-task capability; further task discrimination is untested.

- **TASK-F4.2.3** · determine who must be notified
  - determine who must be notified [affected tenants, contract clauses, jurisdiction, discovery time]. Now: notification status. As-of: the facts known at each decision point. Proposed records: incident ↔ data categories, affected customers, contract and legal deadlines.

#### Historical Log Retention & Threat Retro-Hunting

**Historical Log Retention & Threat Retro-Hunting** — `ThreatIntelIOC -> LogArchive -> HuntQuery -> HistoricalMatch -> RetroCase`. 

Candidate accountable role: SecOps Lead

Single-task capability; further task discrimination is untested.

- **TASK-N4.3.3** · Sweep 180–365 days of immutable cloud/auth logs for newly published adversary IOCs
  - Sweep 180–365 days of immutable cloud/auth logs for newly published adversary IOCs (*Facts:* IOC hashes/domains/IPs, log retention coverage, query scope, hit correlation; *Current vs PIT:* Current=known clean/compromised host status; PIT=historical activity recorded months earlier reconstructed under today's threat intelligence). Proposed records: `ThreatIntelIOC -> LogArchive -> HuntQuery -> HistoricalMatch -> RetroCase`.

### Vulnerability and Asset Management

**Included work:** Asset inventory, Vulnerability remediation (shared with Software Delivery), Risk acceptance (exceptional), Threat Modeling, Architecture Review & Penetration Testing

**Accountable roles and proposed sources:**
- Role/system: vulnerability manager; scanners and asset inventory. Lifecycle: discover → assess → assign → remediate → verify → accept (exception).
- Role / Source System: AppSec & CloudSec Lead / CNAPP + SAST/DAST/SCA + Vuln Tracker | Lifecycle: Detected -> Triaged -> Assigned -> Remediated/Accepted -> Verified

**Adjacent ownership boundary:** Owns technical risk and access enforcement. HR supplies effective employment changes; Incident Operations coordinates availability response.

#### Asset inventory

**Asset inventory** — asset ↔ owner team, environment, data classification, service. 

Candidate accountable role: vulnerability manager

Single-task capability; further task discrimination is untested.

- **TASK-F4.3.1** · find the owner of an unrecognised host
  - find the owner of an unrecognised host [host identifiers, cloud account, deployment record]. Now: live assets. As-of: assets that existed on a past date, given that cloud resources are short-lived. Proposed records: asset ↔ owner team, environment, data classification, service.

#### Vulnerability remediation (shared with Software Delivery)

**Vulnerability remediation (shared with Software Delivery)** — finding ↔ asset, severity, due date, ticket, fix deployment. 

Candidate accountable role: vulnerability manager

- **TASK-F4.3.2** · report overdue critical findings
  - report overdue critical findings [findings, policy deadlines, owners]. Now: open findings. As-of: exposure on the date a vulnerability was disclosed. Proposed records: finding ↔ asset, severity, due date, ticket, fix deployment.
- **TASK-N4.2.1** · Triage weekly scanner findings, deduplicate by service owner, and escalate overdue criticals
  - Triage weekly scanner findings, deduplicate by service owner, and escalate overdue criticals (*Facts:* CVSS/exploitability, internet exposure, SLA due date, owning repo/team; *Current vs PIT:* Current=live open vulnerability backlog and SLA breach count; PIT=vulnerability exposure window and mean-time-to-remediate for a past quarter/audit period). Proposed records: `Vulnerability(CVE) -> Asset/Service -> Severity/EPSS -> RemediationTicket -> CodeOwner`.

#### Risk acceptance (exceptional)

**Risk acceptance (exceptional)** — exception ↔ finding, justification, approver, expiry, compensating control. 

Candidate accountable role: vulnerability manager

- **TASK-F4.3.3** · renew an expiring exception
  - renew an expiring exception [original rationale, current exposure, approver]. Now: active exceptions. As-of: whether an exception was valid at audit time. Proposed records: exception ↔ finding, justification, approver, expiry, compensating control.
- **TASK-N4.2.3** · Inventory exposure to a newly disclosed critical library 0-day and issue temporary WAF waiver
  - Inventory exposure to a newly disclosed critical library 0-day and issue temporary WAF waiver (*Facts:* SBOM package versions, deployed container digests, compensating WAF rule, waiver expiration; *Current vs PIT:* Current=unpatched live workloads and active waivers; PIT=exact fleet exposure at advisory disclosure vs full remediation timestamp). Proposed records: `Advisory -> SBOM/AssetInventory -> MitigationControl -> RiskException -> CISOApproval`.

#### Threat Modeling, Architecture Review & Penetration Testing

**Threat Modeling, Architecture Review & Penetration Testing** — `RFC/Feature -> ThreatModel -> PenTestReport -> Finding -> RetestCertificate`. 

Candidate accountable role: AppSec & CloudSec Lead

Single-task capability; further task discrimination is untested.

- **TASK-N4.2.2** · Review multi-tenant auth architecture change and track annual pen-test retest closure
  - Review multi-tenant auth architecture change and track annual pen-test retest closure (*Facts:* trust boundaries, data flows, pen-test findings, compensating controls, retest proof; *Current vs PIT:* Current=open pen-test findings and latest clean letter of attestation; PIT=design assumptions and accepted residual risks at feature launch date). Proposed records: `RFC/Feature -> ThreatModel -> PenTestReport -> Finding -> RetestCertificate`.

### Governance, Risk and Compliance

**Included work:** Policy management, Control testing and audit, Customer security assurance (shared with Sales), Privacy and data-subject requests (shared with Legal and Support), Supplier security assurance

**Accountable roles and proposed sources:**
- Role/system: compliance lead; policy and control repository. Lifecycle: policy → control → test → evidence → audit → remediate.
- Third-party security lead; Supplier assurance register; assess → document findings → accept or remediate → reassess

**Adjacent ownership boundary:** Owns technical risk and access enforcement. HR supplies effective employment changes; Incident Operations coordinates availability response.

#### Policy management

**Policy management** — policy ↔ version, owner, effective date, acknowledgement. 

Candidate accountable role: compliance lead

Single-task capability; further task discrimination is untested.

- **TASK-F4.4.1** · publish a revised policy
  - publish a revised policy [changes, approver, effective date, audience]. Now: the current version. As-of: the version in effect when an event occurred. Proposed records: policy ↔ version, owner, effective date, acknowledgement.

#### Control testing and audit

**Control testing and audit** — control ↔ test, evidence, period, finding, remediation. 

Candidate accountable role: compliance lead

- **TASK-F4.4.2** · collect change-management evidence for a sample
  - collect change-management evidence for a sample [sampled changes, approvals, deployment records]. Now: control status. As-of: operation of the control throughout the audit period. Proposed records: control ↔ test, evidence, period, finding, remediation.
- **TASK-N4.4.1** · Monitor control drift and assemble Type II audit evidence package
  - Monitor control drift and assemble Type II audit evidence package (*Facts:* control owner, test pass/fail history, exception explanations, audit observation window; *Current vs PIT:* Current=live control passing rate today; PIT=continuous operating effectiveness evidence across the 12-month Type II audit window). Proposed records: `FrameworkRequirement -> InternalControl -> AutomatedTest -> EvidenceArtifact -> AuditReport`.

#### Customer security assurance (shared with Sales)

**Customer security assurance (shared with Sales)** — questionnaire ↔ answer library, evidence, opportunity, approver. 

Candidate accountable role: compliance lead

Single-task capability; further task discrimination is untested.

- **TASK-F4.4.3** · answer a prospect's questionnaire
  - answer a prospect's questionnaire [approved answers, current certifications, exceptions]. Now: the current posture. As-of: what was stated to a customer at signing. Proposed records: questionnaire ↔ answer library, evidence, opportunity, approver.
  - Complete enterprise prospect SIG/CAIQ questionnaire and share pen-test/SOC 2 under NDA (*Facts:* verified NDA status, current control answers, architecture/sub-processor list, deal deadline; *Current vs PIT:* Current=latest certified posture and active sub-processors; PIT=exact security representations made to a specific customer at contract signing). Proposed records: `Opportunity/Account -> SecurityQuestionnaire -> ApprovedAnswerBank -> NDA -> TrustPortalAccess`.

#### Privacy and data-subject requests (shared with Legal and Support)

**Privacy and data-subject requests (shared with Legal and Support)** — request ↔ subject, systems holding data, deadline, response. 

Candidate accountable role: compliance lead

Single-task capability; further task discrimination is untested.

- **TASK-F4.4.4** · fulfil a deletion request
  - fulfil a deletion request [identity verification, data locations, retention holds]. Now: open requests. As-of: the data held at request time. Proposed records: request ↔ subject, systems holding data, deadline, response.
  - Fulfill verified GDPR erasure request across SaaS prod DBs, backups, and sub-processors within 30 days (*Facts:* requester identity verification, tenant/controller authority, data store inventory, legal-hold conflicts; *Current vs PIT:* Current=open DSR SLA countdown and active data locations; PIT=point-in-time proof of deletion execution and lawful retention exceptions). Proposed records: `VendorAssessment/DSRRequest -> DataMap -> SubProcessor -> ExecutionProof -> ClosureNotice`.

#### Supplier security assurance

**Supplier security assurance** — Supplier → data exposure → assessment → findings and risk decision 

Candidate accountable role: Third-party security lead

Single-task capability; further task discrimination is untested.

- **TASK-C10** · Which supplier issue needs a security decision before renewal?
  - Which supplier issue needs a security decision before renewal? Proposed records: Supplier → data exposure → assessment → findings and risk decision
