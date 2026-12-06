# Revised business task trees

These are candidate jobs for the synthetic tenant. Read each tree from domain to capability to task. Stable IDs trace each leaf to discovery, review and its evidence requirement. Owner sign-off is pending.

## Finance

- **Invoice Intake, Coding & Lookup**
  - FIN-AP-01 · Invoice status & routing lookup
  - FIN-AP-02 · GL & cost-center coding verification
  - FIN-AP-03 · Duplicate & resubmitted bill check
  - FIN-AP-12a · Point-in-time AP aging reconstruction
  - FIN-AP-14 · Current open payables & aging view
- **Matching, Verification & Exception Resolution**
  - FIN-AP-04 · 3-way match (PO / receipt / invoice)
  - FIN-AP-05 · Non-PO & orphan invoice triage
  - FIN-AP-06 · Vendor billing dispute & short-pay tracking
- **Payment Execution, Credits & Fraud Control**
  - FIN-AP-07 · Payment-run prioritization & cash timing
  - FIN-AP-08 · Payment return & remittance tracing
  - FIN-AP-09 · Unapplied credit memos & overpayments
  - FIN-AP-10 · Vendor bank-detail change verification
  - FIN-AP-12b · Disbursement approver audit
  - FIN-AP-13a · Unauthorized payment authority check
  - FIN-AP-13b · Split-payment threshold evasion check
- **Period Close & Accruals**
  - FIN-AP-11 · Unbilled period-end accrual estimation
  - FIN-AP-12c · Post-close AP changes audit

## Procurement

- **Requisition Intake & Pre-Approval Gating**
  - PRC-PO-01 · Purchase request status & bottleneck lookup
  - PRC-PO-02a · Required PO approval matrix lookup
  - PRC-PO-02b · Approver current active-role verification
  - PRC-PO-03 · Vendor compliance prerequisite check
- **PO Issuance, Amendments & Commitments**
  - PRC-PO-04 · Open PO commitment & burn-down view
  - PRC-PO-05 · PO change order & amendment lineage
  - PRC-PO-06 · Split-requisition threshold bypass check
  - PRC-PO-11a · Historical vendor spend approver audit
  - PRC-PO-11b · Historical vendor contract version lineage
  - PRC-PO-11c · Historical PO unit-rate pricing audit
  - PRC-PO-13 · Single PO approval provenance
  - PRC-PO-14 · Historical approval authority
- **Receipting, Renewals & Spend Exceptions**
  - PRC-PO-07 · Goods/service receipt confirmation
  - PRC-PO-08 · Retroactive / shadow-IT maverick spend triage
  - PRC-PO-09 · Auto-renewal & opt-out notice tracking
  - PRC-PO-10 · Stale open PO & encumbrance cleanup
- **Vendor governance · scope pending**
  - PRC-PO-12 · Duplicate tool / category overlap check

## Human Resources

- **Worker Lookup & Current Org State**
  - HR-EMP-01 · Worker classification lookup
  - HR-EMP-02a · Manager reporting-tree lookup
  - HR-EMP-02b · Cost-center budget authority lookup
  - HR-EMP-03 · Managerless or unallocated worker check
  - HR-EMP-11 · Point-in-time employment & org reconstruction
  - HR-EMP-14 · Current headcount & roster by org dimension
  - HR-EMP-15 · Recorded employment status
- **Joiner, Mover & Leaver (JML) Transitions**
  - HR-EMP-04 · Upcoming start-date & onboarding readiness
  - HR-EMP-05 · Role, team, or classification transfer tracking
  - HR-EMP-06 · Separation effective-time & urgency handoff
  - HR-EMP-07 · No-show, rescinded offer, or start-date slip
  - HR-EMP-12 · Audit late entries against HR effective dates
  - HR-EMP-13 · Rehire & contractor-to-FTE identity linkage
- **Non-Standard Workers, Leave & Compliance**
  - HR-EMP-08 · Contingent/contractor engagement-end tracking
  - HR-EMP-09a · Leave of absence (LOA) state & return date
  - HR-EMP-09b · Active approval-delegate lookup
  - HR-EMP-10 · Mandatory employment record completeness

## Security

- **Access Inventory & Provenance Lookup**
  - SEC-ACC-01 · Subject effective-access footprint
  - SEC-ACC-02 · System/resource privilege roster
  - SEC-ACC-03 · Grant approval & expiry provenance
  - SEC-ACC-12 · Point-in-time access reconstruction
  - SEC-ACC-14 · Pending access request status
- **Elevated Access, SoD & Drift Control**
  - SEC-ACC-04a · Break-glass & JIT elevation usage and expiry check
  - SEC-ACC-04b · Break-glass elevation incident-linkage check
  - SEC-ACC-05 · Segregation-of-duties (SoD) conflict check
  - SEC-ACC-06 · Out-of-band / unapproved privilege drift
- **Revocation, Lifecycle Hygiene & Non-Human Access**
  - SEC-ACC-07 · Terminated-worker revocation verification
  - SEC-ACC-08 · Role-transfer privilege creep check
  - SEC-ACC-09a · Ownerless service/shared account check
  - SEC-ACC-09b · Dormant account & token usage check
  - SEC-ACC-09c · Unrotated credential & key policy check
  - SEC-ACC-10 · Leave-of-absence privilege suspension
  - SEC-ACC-13 · Revocation SLA compliance history
- **Access recertification**
  - SEC-ACC-11a · Overdue access recertification campaign status
  - SEC-ACC-11b · Recertification revoke-decision execution check

## Customer Support

- **Queue Triage, Routing & SLA Control**
  - SUP-TKT-01 · Account & ticket operational lookup
  - SUP-TKT-02 · SLA breach & at-risk triage
  - SUP-TKT-03 · Unassigned, bouncing, or stalled-ticket check
  - SUP-TKT-11 · Historical account support & SLA attainment
  - SUP-TKT-14 · Applicable customer service terms
- **Cross-Domain Escalation & Handoff**
  - SUP-TKT-04 · Defect escalation tracking
  - SUP-TKT-05 · Multi-account symptom clustering & incident trigger
  - SUP-TKT-06a · Active-incident ticket linkage lookup
  - SUP-TKT-06b · Impacted-customer incident update delivery check
  - SUP-TKT-07 · VIP & renewal-risk escalation alert
  - SUP-TKT-12 · Repeat-defect & escalation-driver trend
- **Resolution Quality & Overlooked Channels**
  - SUP-TKT-08 · Reopened & premature-closure review
  - SUP-TKT-09 · Back-channel / untracked escalation capture
  - SUP-TKT-10 · Promised workaround & follow-up closure
  - SUP-TKT-13 · Known-issue & prior-resolution match

## Incident Operations

- **Detection, Declaration & Active Command**
  - INC-OPS-01 · Active incident state & blast-radius view
  - INC-OPS-02 · Recent-change correlation
  - INC-OPS-03 · Cross-team paging & comms alignment
  - INC-OPS-10 · Exact incident timeline & impact audit
  - INC-OPS-13 · On-call & service-owner lookup
- **Mitigation, Exposure & Silent-Failure Checks**
  - INC-OPS-04 · Recorded mitigation options and actions taken
  - INC-OPS-05a · Unacknowledged critical alert check
  - INC-OPS-05b · Undeclared customer-visible outage check
  - INC-OPS-06a · Enterprise uptime SLA exposure check
  - INC-OPS-06b · Incident status-update cadence check
  - INC-OPS-14 · Recorded root cause for one incident
- **Postmortems & Action-Item Accountability**
  - INC-OPS-07 · Postmortem completion & timeliness check
  - INC-OPS-08 · Postmortem action-item rot check
  - INC-OPS-09 · Near-miss & partial-degradation capture
  - INC-OPS-11 · Repeat-incident & systemic-cause trend
  - INC-OPS-12 · Change-triggered vs external outage split

## Sales

- **Deal Pipeline, Terms & Commercial Approvals**
  - SLS-DL-01 · Active deal state & close-blocker lookup
  - SLS-DL-02 · Non-standard commercial & SLA term gate
  - SLS-DL-03 · Slipped & stalled commit-deal review
  - SLS-DL-12a · Closed-lost win/loss reason analysis
- **Delivery Commitment Governance & Handoff**
  - SLS-DL-04 · Customer delivery commitment register
  - SLS-DL-05 · Unbacked / unapproved commitment check
  - SLS-DL-06 · Post-close handoff completeness
  - SLS-DL-07 · Commitment-slip revenue/churn alert
  - SLS-DL-11 · Historical contract & commitment lineage
- **Renewals & Overlooked Promises**
  - SLS-DL-08 · Side-channel / RFP promise capture
  - SLS-DL-09a · Pre-renewal delivery-promise fulfillment check
  - SLS-DL-09b · Pre-renewal customer outage impact summary
  - SLS-DL-09c · Pre-renewal open escalation impact check
  - SLS-DL-10 · Contingent billing / acceptance-clause tracking
  - SLS-DL-12b · Missed-commitment churn pattern analysis
  - SLS-DL-13 · Upcoming renewal pipeline

## Software Delivery

- **Requirement Intake & End-to-End Traceability**
  - SWD-REL-01 · Requirement-to-production status lookup
  - SWD-REL-02 · External demand & commitment alignment
  - SWD-REL-03 · Orphaned code / unlinked change check
  - SWD-REL-11 · Silent deferral & scope-drop check
- **Delivery Execution & Release Readiness**
  - SWD-REL-04 · Blocked work & cross-team dependency triage
  - SWD-REL-05a · Release candidate scope & change-set lookup
  - SWD-REL-05b · Release test & approval gate readiness check
  - SWD-REL-05c · Release stakeholder briefing handoff check
  - SWD-REL-12b · Delivery lead-time bottleneck analysis
- **Change Control, Deployment & Runtime Rollout**
  - SWD-REL-06 · Change-control & SoD compliance check
  - SWD-REL-07 · Emergency hotfix & post-hoc review tracking
  - SWD-REL-08 · Feature-flag, config & infra change visibility
  - SWD-REL-09 · Rollback & partial-rollout drift check
  - SWD-REL-10 · Point-in-time production state & change audit
  - SWD-REL-12a · Release hotfix & rollback rework trend
  - SWD-REL-13 · Standard deployment history by service

