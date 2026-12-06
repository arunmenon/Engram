# Software Delivery

**Candidate business owner:** Software Delivery

**Proposed ontology families:** Requirements, code, verification, release and runtime changes

Owns change and deployment evidence. Sales owns customer commitments; Incident Operations determines incident impact.

Proposed records and relationships. Tenant-pack verification belongs to Wave 2.

**Owner:** VP Engineering (with Head of Product for prioritisation). **Adjacent families:** Incident Operations (reliability, changes), Security (secure development), Customer Support (defects), Sales (roadmap commitments), Finance (cloud cost, capitalisation), Procurement (tooling).
**Owner:** VP of Engineering / CTO | **Adjacent Families:** Incident Operations, Security, Customer Support, Sales, Finance, Procurement

## Planning and Backlog

### Roadmap and prioritisation

*Role/system:* product manager and engineering manager; issue tracker and roadmap tool. *Lifecycle:* idea → refined → committed → in progress → done → released.

**Proposed records and links** — initiative ↔ goal, epic, customer requests, owner, target date.

- **F8.1.1** · assess a customer-committed feature date. [F8.1.1](../discovery/fable.md#L283)
  - [commitment, scope, capacity, dependencies]. Now: the current roadmap. As-of: the roadmap shared with a customer on a past date.
- **N8.1.1** · Lock quarterly roadmap balancing enterprise feature commitments against reliability/security backlog. [N8.1.1](../discovery/neon.md#L216)
  - (*Facts:* squad capacity, ARR-weighted requests, contractual due dates, error-budget status; *Current vs PIT:* Current=live committed sprint/quarter scope; PIT=original quarterly plan baseline vs end-of-quarter delivered scope for predictability review).
  - Additional proposed evidence: `RoadmapItem -> Epic -> SquadCapacity -> CustomerCommitment(CRM) -> TargetQuarter`.
- **SWD-REL-02** · Which active engineering items back Sales commitments, escalated Support bugs, or SEV-1 postmortem actions—and are any slipping? (preserved legacy wording).
  - Required evidence: sales:commitment_delivery (sales.fulfilled_by_release.recorded, FULFILLED_BY_RELEASE SalesCommitment->pdlc:Release); sales:dealchange (generic.handoff.logged, LINKED_CHANGE R01Deal->pdlc:Change); support:escalation (support.escalated_to.recorded, ESCALATED_TO SupportTicket->incops:R01Incident); incops:deployment_history (incops.associated_deployment.recorded, ASSOCIATED_DEPLOYMENT incops:R01Incident->pdlc:Deployment); pdlc.ticket.created|pdlc.ticket.updated (WorkItem lifecycle, work_type)

### Work item management

*Role/system:* product manager and engineering manager; issue tracker and roadmap tool. *Lifecycle:* idea → refined → committed → in progress → done → released.

**Proposed records and links** — work item ↔ epic, assignee, status history, linked code and cases.

- **F8.1.2** · summarise an epic's progress. [F8.1.2](../discovery/fable.md#L284)
  - [items, statuses, blockers, scope changes]. Now: current status. As-of: the scope at sprint start versus at the end.
- **SWD-REL-01** · Where is requirement X—what code implements it, is it deployed to production, and is it enabled for customers? (preserved legacy wording).
  - Required evidence: pdlc:trace (max_depth:5); pdlc.requirement.changed; pdlc.ticket.created|pdlc.ticket.updated (IMPLEMENTS WorkItem->Requirement); pdlc.change.created|pdlc.change.updated|pdlc.change.merged|pdlc.change.committed (IMPLEMENTS Change->WorkItem); pdlc.service.deployed|pdlc.change.merged (DEPLOYS Deployment->Change, DEPLOYED_TO Deployment->Component, Deployment.environment); pdlc.release.published (INCLUDES Release->Change)
- **SWD-REL-04** · Which in-flight deliverables are stalled on upstream services, migrations, security reviews, or unreviewed PRs? (preserved legacy wording).
  - Required evidence: Declared only for dependencies/ownership: pdlc DEPENDS_ON (WorkItem|Component->WorkItem|Component, kind:blocks|needs), OWNED_BY, Team, pdlc:impact (direction:inbound, DEPENDS_ON:5); projected partial evidence only for unreviewed PRs: pdlc:completeness (plugin:missing_links, REVIEWS:4), pdlc.change.created (Change lifecycle=open), pdlc.change.reviewed (REVIEWS Review->Change), pdlc.ticket.created|pdlc.ticket.updated (WorkItem lifecycle=in_progress)
- **SWD-REL-11** · Which committed items were silently de-scoped or pushed across releases without notifying Sales or Support? (preserved legacy wording).
  - Required evidence: None for scope-drop history or stakeholder notifications; partial schemas only: sales.salescommitment.recorded (SalesCommitment), sales.fulfilled_by_release.recorded (FULFILLED_BY_RELEASE SalesCommitment->pdlc:Release), pdlc.ticket.closed (WorkItem.resolution, lifecycle=cancelled), pdlc.release.published (Release INCLUDES Change)

### Defect management (shared with Support)

*Role/system:* product manager and engineering manager; issue tracker and roadmap tool. *Lifecycle:* idea → refined → committed → in progress → done → released.

**Proposed records and links** — defect ↔ severity, affected versions, linked cases, fix release.

- **F8.1.3** · prioritise a defect. [F8.1.3](../discovery/fable.md#L285)
  - [customer count, severity, workaround, linked revenue]. Now: open defects. As-of: which versions were affected and when the fix shipped.

### Technical Design Reviews (RFCs), API Versioning & Deprecation

**Role / Source System:** Product Manager & Staff Engineer / Roadmap Tool + Issue Tracker (Jira/Linear) + RFC Repo | **Lifecycle:** `Proposed -> Scoped -> Prioritized -> Committed -> Delivered/Deferred`

**Proposed records and links** — `RFC -> ArchitectureDecisionRecord -> APISchemaVersion -> DeprecationNotice -> AffectedTenants`.

- **N8.1.2** · Approve multi-tenant schema migration RFC and announce 6-month v1 API deprecation. [N8.1.2](../discovery/neon.md#L217)
  - (*Facts:* backward-compatibility plan, migration rollback steps, tenants calling v1 endpoints, notice period; *Current vs PIT:* Current=active supported API versions and live tenant callers; PIT=architectural constraints and schema state recorded when the decision was approved).

### Unplanned Sev-1 / Security Roadmap Interrupts

**Role / Source System:** Product Manager & Staff Engineer / Roadmap Tool + Issue Tracker (Jira/Linear) + RFC Repo | **Lifecycle:** `Proposed -> Scoped -> Prioritized -> Committed -> Delivered/Deferred`

**Proposed records and links** — `InterruptTrigger(Incident/CVE) -> DisplacedEpic -> CommitmentImpact -> StakeholderNotice`.

- **N8.1.3** · Reallocate squad mid-sprint to remediate critical multi-tenant bug and renegotiate slipped customer dates. [N8.1.3](../discovery/neon.md#L218)
  - (*Facts:* severity/SLA deadline, displaced deliverables, affected Sales/CS commitments; *Current vs PIT:* Current=active reprioritized sprint board; PIT=original commitment baseline and documented cause of schedule slip).

## Build and Review

### Code review

*Role/system:* engineers; source control and continuous integration. *Lifecycle:* branch → commit → review → merge → build → artefact.

**Proposed records and links** — change request ↔ author, reviewers, approvals, checks, work item.

- **F8.2.1** · verify a merged change had independent approval. [F8.2.1](../discovery/fable.md#L290)
  - [change, approvers, author, branch rules]. Now: open reviews. As-of: the branch-protection rules at merge time.
- **SWD-REL-03** · Which merged PRs or deployed changes lack a linked requirement, bug, or incident justifying why they exist? (preserved legacy wording).
  - Required evidence: pdlc:completeness (plugin:missing_links, weights IMPLEMENTS:5); pdlc.change.merged (Change lifecycle=merged, IMPLEMENTS Change->WorkItem via jira regex); pdlc.change.created|pdlc.change.updated (IMPLEMENTS Change->WorkItem via work_items); pdlc.service.deployed (DEPLOYS Deployment->Change); pdlc.ticket.created|pdlc.ticket.updated (WorkItem.work_type=bug, IMPLEMENTS WorkItem->Requirement)

### Build and test

*Role/system:* engineers; source control and continuous integration. *Lifecycle:* branch → commit → review → merge → build → artefact.

**Proposed records and links** — build ↔ commit, test results, artefact, dependencies.

- **F8.2.2** · diagnose a build that fails intermittently. [F8.2.2](../discovery/fable.md#L291)
  - [failure history, test, recent changes]. Now: the latest build status. As-of: exactly which commit and dependencies produced a given artefact.
- **N8.2.1** · Merge peer-reviewed PR after passing unit/integration/SAST/SCA checks into immutable container image. [N8.2.1](../discovery/neon.md#L223)
  - (*Facts:* commit SHA, non-author reviewer identity, test pass matrix, vulnerability scan status, SBOM; *Current vs PIT:* Current=latest main-branch build status; PIT=exact commit, reviewer, test logs, and dependency SBOM tied to a specific released artifact).
  - Additional proposed evidence: `WorkItem -> PullRequest -> CodeReview -> CIPipelineRun -> SignedArtifact/SBOM`.

### Dependency and secret hygiene (shared with Security)

*Role/system:* engineers; source control and continuous integration. *Lifecycle:* branch → commit → review → merge → build → artefact.

**Proposed records and links** — repository ↔ dependency list, finding, secret detection event.

- **F8.2.3** · find all services using a vulnerable library. [F8.2.3](../discovery/fable.md#L292)
  - [dependency lists, versions, deployments]. Now: present usage. As-of: which deployed versions contained it during the exposure window.
- **N8.4.3** · Rebuild and roll patched base container images across all services within 48 hours of critical runtime CVE. [N8.4.3](../discovery/neon.md#L239)
  - (*Facts:* affected image digests, service tier criticality, automated rebuild status, residual exceptions; *Current vs PIT:* Current=percentage of fleet running patched images; PIT=exact fleet patch-level state at advisory disclosure and SLA deadline).
  - Additional proposed evidence: `BaseImage/Cluster -> DependencyGraph -> SecurityAdvisory -> RolloutWave -> VerificationStatus`.

## Release and Change

### Deployment

*Role/system:* release manager or owning team; deployment pipeline, feature-flag service, change record. *Lifecycle:* proposed → approved → deployed → verified → rolled back (exception).

**Proposed records and links** — deployment ↔ artefact, environment, deployer, time, change record.

- **SWD-REL-10** · answer what is running in production for a service. [F8.3.1](../discovery/fable.md#L297)
  - [deployments, environment, artefact]. Now: the live version. As-of: the version live at a given moment, which incident analysis depends on.
- **SWD-REL-10** · What exact build, config, and feature-flag state ran for service X on date D, and who authored, reviewed, and deployed each change? (preserved legacy wording).
  - Required evidence: Partial build/reviewer fields only: pdlc.service.deployed (Component(catalog_name), Deployment(environment, artifact_id, started_at), DEPLOYED_TO, DEPLOYS Deployment->Change); pdlc.change.reviewed (Review.reviewer, Review.verdict, REVIEWS Review->Change); no config, feature-flag, Change author, Deployment deployer, or point-in-time query intent in pdlc, security, or incops
- **SWD-REL-05a** · Which changes are included in the proposed release candidate? (preserved legacy wording).
  - Required evidence: Commits, PRs, and linked issues included in release candidate R
- **SWD-REL-13** · What was deployed to the checkout service in the last 7 days, in which release, and who deployed it? (preserved legacy wording).
  - Required evidence: deployment logs by service release tag/version link deployer identity and timestamp

### Change approval (shared with Incident Operations and Security)

*Role/system:* release manager or owning team; deployment pipeline, feature-flag service, change record. *Lifecycle:* proposed → approved → deployed → verified → rolled back (exception).

**Proposed records and links** — change ↔ risk level, approver, window, test evidence.

- **F8.3.2** · approve a change during a freeze. [F8.3.2](../discovery/fable.md#L298)
  - [freeze policy, risk, business reason, approver]. Now: scheduled changes. As-of: the approvals attached at deployment time.
- **N8.2.2** · Produce quarterly change-management population proving 100% peer review and CI gate enforcement. [N8.2.2](../discovery/neon.md#L224)
  - (*Facts:* deploy population, PR linkage, author != approver check, branch-protection audit logs; *Current vs PIT:* Current=live GitHub branch protection rules; PIT=branch protection settings and exact approval state at the moment each historical deploy occurred).
  - Additional proposed evidence: `ProductionDeploy -> PullRequest -> Author/Approver -> BranchProtectionConfig -> AuditSample`.
- **SWD-REL-05b** · Did the exact candidate commit pass every required test and approval? (preserved legacy wording).
  - Required evidence: CI test pass status and required release/change approvals
- **SWD-REL-06** · Did any production deploy bypass peer review, CI checks, or separation of duties (e.g., author self-approved or pushed directly)? (preserved legacy wording).
  - Required evidence: Partial review/test/deploy links only: pdlc.service.deployed (Deployment, DEPLOYS Deployment->Change); pdlc.change.reviewed (Review.reviewer, Review.verdict, REVIEWS Review->Change); pdlc.testcaserun.finished (TestRun.outcome, TestRun.commit_sha, RAN_AGAINST TestRun->Change); pdlc:completeness (plugin:missing_links, REVIEWS:4); no SoD, author, deployer, CI-gate, or direct-push schema in pdlc or security

### Rollback and hotfix (exceptional)

*Role/system:* release manager or owning team; deployment pipeline, feature-flag service, change record. *Lifecycle:* proposed → approved → deployed → verified → rolled back (exception).

**Proposed records and links** — rollback ↔ deployment, incident, cause, follow-up.

- **F8.3.3** · decide rollback versus forward fix. [F8.3.3](../discovery/fable.md#L299)
  - [impact, data migrations, time to fix]. Now: release health. As-of: the sequence of deployments around the incident.
- **N8.2.3** · Bypass standard staging soak window to deploy Sev-1 hotfix and complete mandatory 24-hour audit review. [N8.2.3](../discovery/neon.md#L225)
  - (*Facts:* incident ID, break-glass approver, minimal diff scope, post-deploy verification; *Current vs PIT:* Current=live patched production commit; PIT=bypassed gate record and timestamped post-facto review closure for audit defense).
  - Additional proposed evidence: `Incident -> HotfixPR -> BreakGlassApproval -> EmergencyDeploy -> PostFactoReview`.
- **N8.3.2** · Trigger automated rollback on p99 latency spike and verify backward-compatible DB schema state. [N8.3.2](../discovery/neon.md#L231)
  - (*Facts:* previous known-good artifact, expand/contract migration phase, active freeze window; *Current vs PIT:* Current=active healthy version in prod; PIT=exact duration the faulty artifact served traffic and which tenants were exposed).
  - Additional proposed evidence: `DeployEvent -> CanaryBreach -> RollbackExecution -> SchemaMigrationState -> FreezePolicy`.
- **SWD-REL-07** · Which hotfixes bypassed normal release gates during an incident, and were retrospective reviews and tests completed? (preserved legacy wording).
  - Required evidence: Partial incident/deploy/review links only: incops:deployment_history (incops.associated_deployment.recorded, ASSOCIATED_DEPLOYMENT incops:R01Incident->pdlc:Deployment); pdlc.incident.detected (OCCURRED_ON Incident->Deployment); pdlc.service.deployed (DEPLOYS Deployment->Change); pdlc.change.reviewed (REVIEWS Review->Change); pdlc.testcaserun.finished (TestRun.finished_at, RAN_AGAINST TestRun->Change); declared REMEDIATES (Change->Incident) has no writer
- **SWD-REL-09** · Was release R cleanly rolled back across all regions/tenants, or are some customers stuck on a half-migrated or broken state? (preserved legacy wording).
  - Required evidence: Declared without writers: pdlc.service.rolledback (no projection rule), Deployment lifecycle state rolled_back (no transition writer), DEPLOYS Deployment->Release (no projection writer); projected partial symbols only: pdlc.release.published (Release INCLUDES Change), pdlc.change.merged (REVERTS Change->Change); no region, tenant, customer, or migration-state schema on Deployment/Release

### Feature flags and customer rollout (shared with Support and Sales)

*Role/system:* release manager or owning team; deployment pipeline, feature-flag service, change record. *Lifecycle:* proposed → approved → deployed → verified → rolled back (exception).

**Proposed records and links** — flag ↔ feature, tenant targeting, state history, owner.

- **F8.3.4** · answer whether a customer had a feature enabled when they reported a problem. [F8.3.4](../discovery/fable.md#L300)
  - [flag history, tenant, time]. Now: the current flag state. As-of: the flag state at the reported time.
- **N8.3.1** · Roll out new billing/analytics module via 5% canary -> beta tenants -> general availability. [N8.3.1](../discovery/neon.md#L230)
  - (*Facts:* canary error/latency deltas, tenant opt-in/freeze flags, flag targeting rules; *Current vs PIT:* Current=live deployed version and active flag evaluation per tenant; PIT=exact software version and feature-flag state active for tenant `X` at timestamp `T`).
  - Additional proposed evidence: `Release -> DeploymentWave -> FeatureFlag -> TenantCohort -> HealthMetrics`.
- **SWD-REL-08** · What production behavior changed via feature-flag flips, env config, or DB migrations outside a standard app release? (preserved legacy wording).
  - Required evidence: None: no feature-flag, runtime/env config, IaC, or DB migration node, edge, event, or field exists in pdlc, incops, or any of the eight supplied packs

### Release communication

*Role/system:* release manager or owning team; deployment pipeline, feature-flag service, change record. *Lifecycle:* proposed → approved → deployed → verified → rolled back (exception).

**Proposed records and links** — release note ↔ release, features, fixed defects, audience.

- **F8.3.5** · draft notes for a release. [F8.3.5](../discovery/fable.md#L301)
  - [merged items, fixed defects, customer-visible changes]. Now: the upcoming release. As-of: the notes for a past version.
  - Same job, additional example: Publish customer-facing changelog and notify Support of behavior changes and resolved defect tickets. [N8.3.3](../discovery/neon.md#L232)
  - (*Facts:* shipped ticket IDs, breaking-change flags, docs links, affected tiers; *Current vs PIT:* Current=live public changelog; PIT=exact feature set available in production as of any prior release date).
  - Additional proposed evidence: `Release -> LinkedEpics/Bugs -> ReleaseNotes -> SupportEnablement -> CustomerChangelog`.
- **SWD-REL-05c** · Who needed to be briefed before cutover, and who received the briefing? (preserved legacy wording).
  - Required evidence: Customer-facing change flags and Support/Sales briefing readiness

## Platform, Environments and Engineering Health

### Environment and infrastructure management

*Role/system:* platform team; cloud accounts, infrastructure definitions, cost tool, metrics. *Lifecycle:* provision → configure → operate → scale → decommission.

**Proposed records and links** — resource ↔ service, environment, definition, owner, cost tag.

- **F8.4.1** · find resources that drifted from their definition. [F8.4.1](../discovery/fable.md#L306)
  - [definitions, live state, change log]. Now: live configuration. As-of: the configuration before an unrecorded change.
- **N8.4.1** · Provision new regional EU cluster via Terraform with KMS encryption and residency policies. [N8.4.1](../discovery/neon.md#L237)
  - (*Facts:* IaC plan diff, security policy-as-code checks, network segmentation, residency rules; *Current vs PIT:* Current=live cloud resource topology and drift status; PIT=infrastructure configuration state deployed during a past compliance audit or incident).
  - Additional proposed evidence: `IaCModule -> CloudResource -> Environment/Region -> TenantIsolationBoundary -> DriftCheck`.

### Cloud cost management (shared with Finance)

*Role/system:* platform team; cloud accounts, infrastructure definitions, cost tool, metrics. *Lifecycle:* provision → configure → operate → scale → decommission.

**Proposed records and links** — cost ↔ resource, tag, team, budget.

- **F8.4.2** · attribute a cost spike. [F8.4.2](../discovery/fable.md#L307)
  - [billing data, tags, deployments, usage]. Now: month-to-date spend. As-of: the closed month's allocation.
- **N8.4.2** · Attribute monthly cloud spend to COGS vs R&D and recommend annual cloud commit sizing to Procurement/Finance. [N8.4.2](../discovery/neon.md#L238)
  - (*Facts:* resource tags, untagged spend %, traffic growth forecast, active savings plans; *Current vs PIT:* Current=live daily burn rate and commit utilization; PIT=historical cost-per-active-tenant trend and COGS split closed in prior quarters).
  - Additional proposed evidence: `CloudAccount -> CostTag(Service/Env/Tenant) -> UsageLineItem -> Commitment(RI/SP) -> COGSReport`.

### Technical debt and end-of-life (historical)

*Role/system:* platform team; cloud accounts, infrastructure definitions, cost tool, metrics. *Lifecycle:* provision → configure → operate → scale → decommission.

**Proposed records and links** — component ↔ version, support end date, dependent services, owner.

- **F8.4.3** · plan a database version upgrade. [F8.4.3](../discovery/fable.md#L308)
  - [version, end date, dependents, test coverage]. Now: components past support. As-of: the versions in use when a decision was deferred.

### Delivery metrics

*Role/system:* platform team; cloud accounts, infrastructure definitions, cost tool, metrics. *Lifecycle:* provision → configure → operate → scale → decommission.

**Proposed records and links** — metric ↔ team, deployments, incidents, lead times.

- **F8.4.4** · report change-failure rate per team. [F8.4.4](../discovery/fable.md#L309)
  - [deployments, linked incidents, period]. Now: rolling figures. As-of: fixed-period figures with team membership as it was then.
- **SWD-REL-12a** · How often did releases require a hotfix or rollback last quarter? (preserved legacy wording).
  - Required evidence: Historical release records linked to subsequent hotfixes or rollbacks
- **SWD-REL-12b** · At which delivery stage did work wait longest across this quarter's releases? (preserved legacy wording).
  - Required evidence: Stage timestamps across dev, review, test, and deploy showing queue delays

