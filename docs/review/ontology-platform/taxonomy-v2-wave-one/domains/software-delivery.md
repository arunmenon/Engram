# Software Delivery

**Accountable domain:** Software Delivery

**Proposed ontology families:** Requirements, code, verification, release and runtime changes

Owns change and deployment evidence. Sales owns customer commitments; Incident Operations determines incident impact.

### Planning and Backlog

**Included work:** Roadmap and prioritisation, Work item management, Defect management (shared with Support), Technical Design Reviews (RFCs), API Versioning & Deprecation, Unplanned Sev-1 / Security Roadmap Interrupts

**Accountable roles and proposed sources:**
- Role/system: product manager and engineering manager; issue tracker and roadmap tool. Lifecycle: idea → refined → committed → in progress → done → released.
- Role / Source System: Product Manager & Staff Engineer / Roadmap Tool + Issue Tracker (Jira/Linear) + RFC Repo | Lifecycle: Proposed -> Scoped -> Prioritized -> Committed -> Delivered/Deferred

**Adjacent ownership boundary:** Owns change and deployment evidence. Sales owns customer commitments; Incident Operations determines incident impact.

#### Roadmap and prioritisation

**Roadmap and prioritisation** — initiative ↔ goal, epic, customer requests, owner, target date. 

Candidate accountable role: product manager and engineering manager

- **TASK-F8.1.1** · assess a customer-committed feature date
  - assess a customer-committed feature date [commitment, scope, capacity, dependencies]. Now: the current roadmap. As-of: the roadmap shared with a customer on a past date. Proposed records: initiative ↔ goal, epic, customer requests, owner, target date.
- **TASK-N8.1.1** · Lock quarterly roadmap balancing enterprise feature commitments against reliability/security backlog
  - Lock quarterly roadmap balancing enterprise feature commitments against reliability/security backlog (*Facts:* squad capacity, ARR-weighted requests, contractual due dates, error-budget status; *Current vs PIT:* Current=live committed sprint/quarter scope; PIT=original quarterly plan baseline vs end-of-quarter delivered scope for predictability review). Proposed records: `RoadmapItem -> Epic -> SquadCapacity -> CustomerCommitment(CRM) -> TargetQuarter`.
- **SWD-REL-02** · External demand & commitment alignment
  - Which active engineering items back Sales commitments, escalated Support bugs, or SEV-1 postmortem actions—and are any slipping? Earlier evidence requirement: sales:commitment_delivery (sales.fulfilled_by_release.recorded, FULFILLED_BY_RELEASE SalesCommitment->pdlc:Release); sales:dealchange (generic.handoff.logged, LINKED_CHANGE R01Deal->pdlc:Change); support:escalation (support.escalated_to.recorded, ESCALATED_TO SupportTicket->incops:R01Incident); incops:deployment_history (incops.associated_deployment.recorded, ASSOCIATED_DEPLOYMENT incops:R01Incident->pdlc:Deployment); pdlc.ticket.created|pdlc.ticket.updated (WorkItem lifecycle, work_type)

#### Work item management

**Work item management** — work item ↔ epic, assignee, status history, linked code and cases. 

Candidate accountable role: product manager and engineering manager

- **TASK-F8.1.2** · summarise an epic's progress
  - summarise an epic's progress [items, statuses, blockers, scope changes]. Now: current status. As-of: the scope at sprint start versus at the end. Proposed records: work item ↔ epic, assignee, status history, linked code and cases.
- **SWD-REL-01** · Requirement-to-production status lookup
  - Where is requirement X—what code implements it, is it deployed to production, and is it enabled for customers? Earlier evidence requirement: pdlc:trace (max_depth:5); pdlc.requirement.changed; pdlc.ticket.created|pdlc.ticket.updated (IMPLEMENTS WorkItem->Requirement); pdlc.change.created|pdlc.change.updated|pdlc.change.merged|pdlc.change.committed (IMPLEMENTS Change->WorkItem); pdlc.service.deployed|pdlc.change.merged (DEPLOYS Deployment->Change, DEPLOYED_TO Deployment->Component, Deployment.environment); pdlc.release.published (INCLUDES Release->Change)
- **SWD-REL-04** · Blocked work & cross-team dependency triage
  - Which in-flight deliverables are stalled on upstream services, migrations, security reviews, or unreviewed PRs? Earlier evidence requirement: Declared only for dependencies/ownership: pdlc DEPENDS_ON (WorkItem|Component->WorkItem|Component, kind:blocks|needs), OWNED_BY, Team, pdlc:impact (direction:inbound, DEPENDS_ON:5); projected partial evidence only for unreviewed PRs: pdlc:completeness (plugin:missing_links, REVIEWS:4), pdlc.change.created (Change lifecycle=open), pdlc.change.reviewed (REVIEWS Review->Change), pdlc.ticket.created|pdlc.ticket.updated (WorkItem lifecycle=in_progress)
- **SWD-REL-11** · Silent deferral & scope-drop check
  - Which committed items were silently de-scoped or pushed across releases without notifying Sales or Support? Earlier evidence requirement: None for scope-drop history or stakeholder notifications; partial schemas only: sales.salescommitment.recorded (SalesCommitment), sales.fulfilled_by_release.recorded (FULFILLED_BY_RELEASE SalesCommitment->pdlc:Release), pdlc.ticket.closed (WorkItem.resolution, lifecycle=cancelled), pdlc.release.published (Release INCLUDES Change)

#### Defect management (shared with Support)

**Defect management (shared with Support)** — defect ↔ severity, affected versions, linked cases, fix release. 

Candidate accountable role: product manager and engineering manager

Single-task capability; further task discrimination is untested.

- **TASK-F8.1.3** · prioritise a defect
  - prioritise a defect [customer count, severity, workaround, linked revenue]. Now: open defects. As-of: which versions were affected and when the fix shipped. Proposed records: defect ↔ severity, affected versions, linked cases, fix release.

#### Technical Design Reviews (RFCs), API Versioning & Deprecation

**Technical Design Reviews (RFCs), API Versioning & Deprecation** — `RFC -> ArchitectureDecisionRecord -> APISchemaVersion -> DeprecationNotice -> AffectedTenants`. 

Candidate accountable role: Product Manager & Staff Engineer

Single-task capability; further task discrimination is untested.

- **TASK-N8.1.2** · Approve multi-tenant schema migration RFC and announce 6-month v1 API deprecation
  - Approve multi-tenant schema migration RFC and announce 6-month v1 API deprecation (*Facts:* backward-compatibility plan, migration rollback steps, tenants calling v1 endpoints, notice period; *Current vs PIT:* Current=active supported API versions and live tenant callers; PIT=architectural constraints and schema state recorded when the decision was approved). Proposed records: `RFC -> ArchitectureDecisionRecord -> APISchemaVersion -> DeprecationNotice -> AffectedTenants`.

#### Unplanned Sev-1 / Security Roadmap Interrupts

**Unplanned Sev-1 / Security Roadmap Interrupts** — `InterruptTrigger(Incident/CVE) -> DisplacedEpic -> CommitmentImpact -> StakeholderNotice`. 

Candidate accountable role: Product Manager & Staff Engineer

Single-task capability; further task discrimination is untested.

- **TASK-N8.1.3** · Reallocate squad mid-sprint to remediate critical multi-tenant bug and renegotiate slipped customer dates
  - Reallocate squad mid-sprint to remediate critical multi-tenant bug and renegotiate slipped customer dates (*Facts:* severity/SLA deadline, displaced deliverables, affected Sales/CS commitments; *Current vs PIT:* Current=active reprioritized sprint board; PIT=original commitment baseline and documented cause of schedule slip). Proposed records: `InterruptTrigger(Incident/CVE) -> DisplacedEpic -> CommitmentImpact -> StakeholderNotice`.

### Build and Review

**Included work:** Code review, Build and test, Dependency and secret hygiene (shared with Security)

**Accountable roles and proposed sources:**
- Role/system: engineers; source control and continuous integration. Lifecycle: branch → commit → review → merge → build → artefact.

**Adjacent ownership boundary:** Owns change and deployment evidence. Sales owns customer commitments; Incident Operations determines incident impact.

#### Code review

**Code review** — change request ↔ author, reviewers, approvals, checks, work item. 

Candidate accountable role: engineers

- **TASK-F8.2.1** · verify a merged change had independent approval
  - verify a merged change had independent approval [change, approvers, author, branch rules]. Now: open reviews. As-of: the branch-protection rules at merge time. Proposed records: change request ↔ author, reviewers, approvals, checks, work item.
- **SWD-REL-03** · Orphaned code / unlinked change check
  - Which merged PRs or deployed changes lack a linked requirement, bug, or incident justifying why they exist? Earlier evidence requirement: pdlc:completeness (plugin:missing_links, weights IMPLEMENTS:5); pdlc.change.merged (Change lifecycle=merged, IMPLEMENTS Change->WorkItem via jira regex); pdlc.change.created|pdlc.change.updated (IMPLEMENTS Change->WorkItem via work_items); pdlc.service.deployed (DEPLOYS Deployment->Change); pdlc.ticket.created|pdlc.ticket.updated (WorkItem.work_type=bug, IMPLEMENTS WorkItem->Requirement)

#### Build and test

**Build and test** — build ↔ commit, test results, artefact, dependencies. 

Candidate accountable role: engineers

- **TASK-F8.2.2** · diagnose a build that fails intermittently
  - diagnose a build that fails intermittently [failure history, test, recent changes]. Now: the latest build status. As-of: exactly which commit and dependencies produced a given artefact. Proposed records: build ↔ commit, test results, artefact, dependencies.
- **TASK-N8.2.1** · Merge peer-reviewed PR after passing unit/integration/SAST/SCA checks into immutable container image
  - Merge peer-reviewed PR after passing unit/integration/SAST/SCA checks into immutable container image (*Facts:* commit SHA, non-author reviewer identity, test pass matrix, vulnerability scan status, SBOM; *Current vs PIT:* Current=latest main-branch build status; PIT=exact commit, reviewer, test logs, and dependency SBOM tied to a specific released artifact). Proposed records: `WorkItem -> PullRequest -> CodeReview -> CIPipelineRun -> SignedArtifact/SBOM`.

#### Dependency and secret hygiene (shared with Security)

**Dependency and secret hygiene (shared with Security)** — repository ↔ dependency list, finding, secret detection event. 

Candidate accountable role: engineers

- **TASK-F8.2.3** · find all services using a vulnerable library
  - find all services using a vulnerable library [dependency lists, versions, deployments]. Now: present usage. As-of: which deployed versions contained it during the exposure window. Proposed records: repository ↔ dependency list, finding, secret detection event.
- **TASK-N8.4.3** · Rebuild and roll patched base container images across all services within 48 hours of critical runtime CVE
  - Rebuild and roll patched base container images across all services within 48 hours of critical runtime CVE (*Facts:* affected image digests, service tier criticality, automated rebuild status, residual exceptions; *Current vs PIT:* Current=percentage of fleet running patched images; PIT=exact fleet patch-level state at advisory disclosure and SLA deadline). Proposed records: `BaseImage/Cluster -> DependencyGraph -> SecurityAdvisory -> RolloutWave -> VerificationStatus`.

### Release and Change

**Included work:** Deployment, Change approval (shared with Incident Operations and Security), Rollback and hotfix (exceptional), Feature flags and customer rollout (shared with Support and Sales), Release communication

**Accountable roles and proposed sources:**
- Role/system: release manager or owning team; deployment pipeline, feature-flag service, change record. Lifecycle: proposed → approved → deployed → verified → rolled back (exception).

**Adjacent ownership boundary:** Owns change and deployment evidence. Sales owns customer commitments; Incident Operations determines incident impact.

#### Deployment

**Deployment** — deployment ↔ artefact, environment, deployer, time, change record. Release → immutable artifact digest → deployment and environment → rollback interval.

Candidate accountable role: release manager or owning team

- **SWD-REL-10** · Point-in-time production state & change audit
  - answer what is running in production for a service [deployments, environment, artefact]. Now: the live version. As-of: the version live at a given moment, which incident analysis depends on. Proposed records: deployment ↔ artefact, environment, deployer, time, change record.
  - What exact build, config, and feature-flag state ran for service X on date D, and who authored, reviewed, and deployed each change? Earlier evidence requirement: Partial build/reviewer fields only: pdlc.service.deployed (Component(catalog_name), Deployment(environment, artifact_id, started_at), DEPLOYED_TO, DEPLOYS Deployment->Change); pdlc.change.reviewed (Review.reviewer, Review.verdict, REVIEWS Review->Change); no config, feature-flag, Change author, Deployment deployer, or point-in-time query intent in pdlc, security, or incops
- **SWD-REL-05a** · Release candidate scope & change-set lookup
  - Which changes are included in the proposed release candidate? Earlier evidence requirement: Commits, PRs, and linked issues included in release candidate R
- **SWD-REL-13** · Standard deployment history by service
  - What was deployed to the checkout service in the last 7 days, in which release, and who deployed it? Earlier evidence requirement: deployment logs by service release tag/version link deployer identity and timestamp

#### Change approval (shared with Incident Operations and Security)

**Change approval (shared with Incident Operations and Security)** — change ↔ risk level, approver, window, test evidence. Approval and applicable policy → exact artifact digest, environment, gate checks and release.

Candidate accountable role: release manager or owning team

- **TASK-F8.3.2** · approve a change during a freeze
  - approve a change during a freeze [freeze policy, risk, business reason, approver]. Now: scheduled changes. As-of: the approvals attached at deployment time. Proposed records: change ↔ risk level, approver, window, test evidence.
- **TASK-N8.2.2** · Produce quarterly change-management population proving 100% peer review and CI gate enforcement
  - Produce quarterly change-management population proving 100% peer review and CI gate enforcement (*Facts:* deploy population, PR linkage, author != approver check, branch-protection audit logs; *Current vs PIT:* Current=live GitHub branch protection rules; PIT=branch protection settings and exact approval state at the moment each historical deploy occurred). Proposed records: `ProductionDeploy -> PullRequest -> Author/Approver -> BranchProtectionConfig -> AuditSample`.
- **SWD-REL-05b** · Release test & approval gate readiness check
  - Did the exact candidate commit pass every required test and approval? Earlier evidence requirement: CI test pass status and required release/change approvals
- **SWD-REL-06** · Change-control & SoD compliance check
  - Did any production deploy bypass peer review, CI checks, or separation of duties (e.g., author self-approved or pushed directly)? Earlier evidence requirement: Partial review/test/deploy links only: pdlc.service.deployed (Deployment, DEPLOYS Deployment->Change); pdlc.change.reviewed (Review.reviewer, Review.verdict, REVIEWS Review->Change); pdlc.testcaserun.finished (TestRun.outcome, TestRun.commit_sha, RAN_AGAINST TestRun->Change); pdlc:completeness (plugin:missing_links, REVIEWS:4); no SoD, author, deployer, CI-gate, or direct-push schema in pdlc or security

#### Rollback and hotfix (exceptional)

**Rollback and hotfix (exceptional)** — rollback ↔ deployment, incident, cause, follow-up. 

Candidate accountable role: release manager or owning team

- **TASK-F8.3.3** · decide rollback versus forward fix
  - decide rollback versus forward fix [impact, data migrations, time to fix]. Now: release health. As-of: the sequence of deployments around the incident. Proposed records: rollback ↔ deployment, incident, cause, follow-up.
- **TASK-N8.2.3** · Bypass standard staging soak window to deploy Sev-1 hotfix and complete mandatory 24-hour audit review
  - Bypass standard staging soak window to deploy Sev-1 hotfix and complete mandatory 24-hour audit review (*Facts:* incident ID, break-glass approver, minimal diff scope, post-deploy verification; *Current vs PIT:* Current=live patched production commit; PIT=bypassed gate record and timestamped post-facto review closure for audit defense). Proposed records: `Incident -> HotfixPR -> BreakGlassApproval -> EmergencyDeploy -> PostFactoReview`.
- **TASK-N8.3.2** · Trigger automated rollback on p99 latency spike and verify backward-compatible DB schema state
  - Trigger automated rollback on p99 latency spike and verify backward-compatible DB schema state (*Facts:* previous known-good artifact, expand/contract migration phase, active freeze window; *Current vs PIT:* Current=active healthy version in prod; PIT=exact duration the faulty artifact served traffic and which tenants were exposed). Proposed records: `DeployEvent -> CanaryBreach -> RollbackExecution -> SchemaMigrationState -> FreezePolicy`.
- **SWD-REL-07** · Emergency hotfix & post-hoc review tracking
  - Which hotfixes bypassed normal release gates during an incident, and were retrospective reviews and tests completed? Earlier evidence requirement: Partial incident/deploy/review links only: incops:deployment_history (incops.associated_deployment.recorded, ASSOCIATED_DEPLOYMENT incops:R01Incident->pdlc:Deployment); pdlc.incident.detected (OCCURRED_ON Incident->Deployment); pdlc.service.deployed (DEPLOYS Deployment->Change); pdlc.change.reviewed (REVIEWS Review->Change); pdlc.testcaserun.finished (TestRun.finished_at, RAN_AGAINST TestRun->Change); declared REMEDIATES (Change->Incident) has no writer
- **SWD-REL-09** · Rollback & partial-rollout drift check
  - Was release R cleanly rolled back across all regions/tenants, or are some customers stuck on a half-migrated or broken state? Earlier evidence requirement: Declared without writers: pdlc.service.rolledback (no projection rule), Deployment lifecycle state rolled_back (no transition writer), DEPLOYS Deployment->Release (no projection writer); projected partial symbols only: pdlc.release.published (Release INCLUDES Change), pdlc.change.merged (REVERTS Change->Change); no region, tenant, customer, or migration-state schema on Deployment/Release

#### Feature flags and customer rollout (shared with Support and Sales)

**Feature flags and customer rollout (shared with Support and Sales)** — flag ↔ feature, tenant targeting, state history, owner. 

Candidate accountable role: release manager or owning team

- **TASK-F8.3.4** · answer whether a customer had a feature enabled when they reported a problem
  - answer whether a customer had a feature enabled when they reported a problem [flag history, tenant, time]. Now: the current flag state. As-of: the flag state at the reported time. Proposed records: flag ↔ feature, tenant targeting, state history, owner.
- **TASK-N8.3.1** · Roll out new billing/analytics module via 5% canary -> beta tenants -> general availability
  - Roll out new billing/analytics module via 5% canary -> beta tenants -> general availability (*Facts:* canary error/latency deltas, tenant opt-in/freeze flags, flag targeting rules; *Current vs PIT:* Current=live deployed version and active flag evaluation per tenant; PIT=exact software version and feature-flag state active for tenant `X` at timestamp `T`). Proposed records: `Release -> DeploymentWave -> FeatureFlag -> TenantCohort -> HealthMetrics`.
- **SWD-REL-08** · Feature-flag, config & infra change visibility
  - What production behavior changed via feature-flag flips, env config, or DB migrations outside a standard app release? Earlier evidence requirement: None: no feature-flag, runtime/env config, IaC, or DB migration node, edge, event, or field exists in pdlc, incops, or any of the eight supplied packs

#### Release communication

**Release communication** — release note ↔ release, features, fixed defects, audience. 

Candidate accountable role: release manager or owning team

- **TASK-F8.3.5** · draft notes for a release
  - draft notes for a release [merged items, fixed defects, customer-visible changes]. Now: the upcoming release. As-of: the notes for a past version. Proposed records: release note ↔ release, features, fixed defects, audience.
  - Publish customer-facing changelog and notify Support of behavior changes and resolved defect tickets (*Facts:* shipped ticket IDs, breaking-change flags, docs links, affected tiers; *Current vs PIT:* Current=live public changelog; PIT=exact feature set available in production as of any prior release date). Proposed records: `Release -> LinkedEpics/Bugs -> ReleaseNotes -> SupportEnablement -> CustomerChangelog`.
- **SWD-REL-05c** · Release stakeholder briefing handoff check
  - Who needed to be briefed before cutover, and who received the briefing? Earlier evidence requirement: Customer-facing change flags and Support/Sales briefing readiness

### Platform, Environments and Engineering Health

**Included work:** Environment and infrastructure management, Cloud cost management (shared with Finance), Technical debt and end-of-life (historical), Delivery metrics

**Accountable roles and proposed sources:**
- Role/system: platform team; cloud accounts, infrastructure definitions, cost tool, metrics. Lifecycle: provision → configure → operate → scale → decommission.

**Adjacent ownership boundary:** Owns change and deployment evidence. Sales owns customer commitments; Incident Operations determines incident impact.

#### Environment and infrastructure management

**Environment and infrastructure management** — resource ↔ service, environment, definition, owner, cost tag. 

Candidate accountable role: platform team

- **TASK-F8.4.1** · find resources that drifted from their definition
  - find resources that drifted from their definition [definitions, live state, change log]. Now: live configuration. As-of: the configuration before an unrecorded change. Proposed records: resource ↔ service, environment, definition, owner, cost tag.
- **TASK-N8.4.1** · Provision new regional EU cluster via Terraform with KMS encryption and residency policies
  - Provision new regional EU cluster via Terraform with KMS encryption and residency policies (*Facts:* IaC plan diff, security policy-as-code checks, network segmentation, residency rules; *Current vs PIT:* Current=live cloud resource topology and drift status; PIT=infrastructure configuration state deployed during a past compliance audit or incident). Proposed records: `IaCModule -> CloudResource -> Environment/Region -> TenantIsolationBoundary -> DriftCheck`.

#### Cloud cost management (shared with Finance)

**Cloud cost management (shared with Finance)** — cost ↔ resource, tag, team, budget. 

Candidate accountable role: platform team

- **TASK-F8.4.2** · attribute a cost spike
  - attribute a cost spike [billing data, tags, deployments, usage]. Now: month-to-date spend. As-of: the closed month's allocation. Proposed records: cost ↔ resource, tag, team, budget.
- **TASK-N8.4.2** · Attribute monthly cloud spend to COGS vs R&D and recommend annual cloud commit sizing to Procurement/Finance
  - Attribute monthly cloud spend to COGS vs R&D and recommend annual cloud commit sizing to Procurement/Finance (*Facts:* resource tags, untagged spend %, traffic growth forecast, active savings plans; *Current vs PIT:* Current=live daily burn rate and commit utilization; PIT=historical cost-per-active-tenant trend and COGS split closed in prior quarters). Proposed records: `CloudAccount -> CostTag(Service/Env/Tenant) -> UsageLineItem -> Commitment(RI/SP) -> COGSReport`.

#### Technical debt and end-of-life (historical)

**Technical debt and end-of-life (historical)** — component ↔ version, support end date, dependent services, owner. 

Candidate accountable role: platform team

Single-task capability; further task discrimination is untested.

- **TASK-F8.4.3** · plan a database version upgrade
  - plan a database version upgrade [version, end date, dependents, test coverage]. Now: components past support. As-of: the versions in use when a decision was deferred. Proposed records: component ↔ version, support end date, dependent services, owner.

#### Delivery metrics

**Delivery metrics** — metric ↔ team, deployments, incidents, lead times. 

Candidate accountable role: platform team

- **TASK-F8.4.4** · report change-failure rate per team
  - report change-failure rate per team [deployments, linked incidents, period]. Now: rolling figures. As-of: fixed-period figures with team membership as it was then. Proposed records: metric ↔ team, deployments, incidents, lead times.
- **SWD-REL-12a** · Release hotfix & rollback rework trend
  - How often did releases require a hotfix or rollback last quarter? Earlier evidence requirement: Historical release records linked to subsequent hotfixes or rollbacks
- **SWD-REL-12b** · Delivery lead-time bottleneck analysis
  - At which delivery stage did work wait longest across this quarter's releases? Earlier evidence requirement: Stage timestamps across dev, review, test, and deploy showing queue delays
