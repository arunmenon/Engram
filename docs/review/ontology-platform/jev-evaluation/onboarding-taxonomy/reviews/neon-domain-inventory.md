# Bounded Business Job Inventory — First-Pass Discovery Draft

- **Context:** Synthetic mid-size B2B SaaS company (~200–600 employees, enterprise SLAs, SOC 2–style controls).
- **Status:** **Draft / Unvalidated — no domain-owner sign-off.** Not exhaustive and not a completeness claim.
- **Purpose:** Schema-independent discovery input (not a capability claim). Stable job IDs are intended for later mapping to existing pack support or visible gaps.
- **Tag legend:** `[alt-start]` alternate entry point · `[exception]` exception/negative check · `[historical]` point-in-time/audit/trend · `[handoff → X]` cross-domain seam · `[overlooked]` commonly missed operational job.

---

## 1. Finance (AP) — `FIN-AP`

- **Status:** Draft / Unvalidated (no owner sign-off)
- **Role:** AP Specialist, AP Manager, Controller (approval/close)
- **Bounded Remit:** Vendor invoice intake, coding, matching, approval verification, payment scheduling/disbursement, credit memos, AP aging, and period-end AP accruals.
- **Exclusions:** Vendor sourcing & PO creation (`Procurement`), employee payroll (`HR`/Payroll), customer billing/AR (`Finance AR`), general-ledger reporting/tax beyond AP subledger.
- **Lifecycle:** `Invoice Received → Captured & Coded → Matched / Exception Held → Approved → Scheduled → Paid / Settled → Reconciled` *(branches: `Disputed`, `Partially Paid`, `Credited/Offset`, `Voided`)*
- **Capabilities & Jobs**
  - **C1. Invoice Intake, Coding & Lookup**
    - `FIN-AP-01` — Invoice status & routing lookup `[alt-start: vendor, invoice #, PO #, bank ref, cost center]` — *"Where is this vendor's invoice right now, what is blocking it, and when will it pay?"*
    - `FIN-AP-02` — GL & cost-center coding verification `[handoff → HR/Finance]` — *"Is this bill coded to the right expense account, department, and service period before approval?"*
    - `FIN-AP-03` — Duplicate & resubmitted bill check `[exception]` — *"Have we already received, scheduled, or paid this bill under a slightly different invoice number or vendor alias?"*
  - **C2. Matching, Verification & Exception Resolution**
    - `FIN-AP-04` — 3-way match (PO / receipt / invoice) `[handoff → Procurement]` — *"Do billed prices, quantities, and tax match the approved PO and confirmed receipt within tolerance?"*
    - `FIN-AP-05` — Non-PO & orphan invoice triage `[exception] [alt-start: invoice with no PO]` — *"Which bills arrived without a valid PO or internal owner, and who can authorize or reject them?"*
    - `FIN-AP-06` — Vendor billing dispute & short-pay tracking `[exception]` — *"Which invoices are held in dispute, what amount is contested, and what evidence are we waiting on?"*
  - **C3. Payment Execution, Credits & Fraud Control**
    - `FIN-AP-07` — Payment-run prioritization & cash timing — *"Which approved invoices must enter this week's payment batch to avoid late fees or capture early-pay discounts?"*
    - `FIN-AP-08` — Payment return & remittance tracing `[exception] [alt-start: vendor non-receipt inquiry or bank return]` — *"A vendor says funds never arrived—was payment released, bounced, or routed to stale bank details?"*
    - `FIN-AP-09` — Unapplied credit memos & overpayments `[overlooked]` — *"What open vendor credits or overpayments should we offset before disbursing fresh cash?"*
    - `FIN-AP-10` — Vendor bank-detail change verification `[overlooked] [handoff → Procurement/Security]` — *"Was this vendor's remittance-account change verified out-of-band before releasing funds?"*
  - **C4. Period Close, Accruals & Audit History**
    - `FIN-AP-11` — Unbilled period-end accrual estimation `[overlooked] [handoff → Procurement]` — *"Which services were consumed this month under active POs or recurring contracts where no invoice arrived yet?"*
    - `FIN-AP-12` — Point-in-time AP aging & payment audit `[historical]` — *"What did we owe vendor X as of quarter-end, who approved each disbursement, and what changed post-close?"*
    - `FIN-AP-13` — Unauthorized or split-payment audit `[exception] [historical]` — *"Were any bills paid without required authority or split to stay beneath approval limits?"*
- **Ambiguities**
  - Whether corporate-card charges and employee T&E reimbursements sit inside AP or a separate expense domain.
  - Treatment of auto-charged cloud/SaaS invoices (post-facto matching vs direct-debit reconciliation).
  - Definition of invoice "received date" for aging/SLAs (email arrival, portal upload, or invoice date).
- **Domain-Owner Questions**
  - What price/quantity variance triggers a hard match hold vs auto-approval?
  - Who owns out-of-band verification of vendor bank changes—AP, Treasury, or Procurement?
  - Are auto-debited SaaS bills tracked in AP aging or reconciled only in bank rec?
  - Who is accountable for chasing missing goods/service receipts—AP or the business requestor/Procurement?

---

## 2. Procurement (Purchase Orders & Approval) — `PRC-PO`

- **Status:** Draft / Unvalidated (no owner sign-off)
- **Role:** Procurement Manager/Buyer, Budget Owner, Legal/Security Reviewers (consulted)
- **Bounded Remit:** Purchase requisitions, pre-purchase gating (budget/security/legal clearance status), PO issuance, approval routing, PO amendments, open-commitment tracking, renewal notice tracking, and receipt confirmation.
- **Exclusions:** Invoice payment & cash disbursement (`Finance AP`), legal redlining authoring (Legal), executing vendor security reviews (`Security`), IT hardware/SaaS seat provisioning (IT/`Security`), corporate budget setting (FP&A).
- **Lifecycle:** `Requisition Drafted → Intake Checks (Budget/Security/Legal) → Approval Routing → PO Issued → Active / Partially Received → Fulfilled / Closed` *(branches: `Rejected`, `Amended`, `Cancelled`, `Auto-Renewed`, `Retroactive PO`)*
- **Capabilities & Jobs**
  - **C1. Requisition Intake & Pre-Approval Gating**
    - `PRC-PO-01` — Purchase request status & bottleneck lookup `[alt-start: requestor, vendor, cost center, req ID]` — *"Where is my purchase request stuck—budget, security, legal, or executive approval?"*
    - `PRC-PO-02` — Approval matrix & authority validation `[handoff → HR/Finance]` — *"For this amount, category, and cost center, who must approve—and is every approver still active in that role?"*
    - `PRC-PO-03` — Vendor compliance prerequisite check `[handoff → Security/Legal]` — *"Before issuing a PO to this vendor, have security review, DPA/legal terms, and tax onboarding cleared?"*
  - **C2. PO Issuance, Amendments & Commitments**
    - `PRC-PO-04` — Open PO commitment & burn-down view `[alt-start: vendor or cost center]` — *"How much budget remains on our blanket PO with vendor X, and will current burn exhaust it before quarter-end?"*
    - `PRC-PO-05` — PO change order & amendment lineage `[historical]` — *"How did this PO's value, scope, or dates change since original approval, and was the delta re-approved?"*
    - `PRC-PO-06` — Split-requisition threshold bypass check `[exception]` — *"Were multiple smaller requisitions to the same vendor submitted close together to avoid executive or security review?"*
  - **C3. Receipting, Renewals & Spend Exceptions**
    - `PRC-PO-07` — Goods/service receipt confirmation `[handoff → Finance AP]` — *"Did the business owner confirm deliverables or seat counts were received so AP can release payment?"*
    - `PRC-PO-08` — Retroactive / shadow-IT maverick spend triage `[exception] [overlooked] [alt-start: AP non-PO bill or card charge]` — *"A team committed spend without a PO—who informally agreed, and do we issue a retroactive PO or escalate?"*
    - `PRC-PO-09` — Auto-renewal & opt-out notice tracking `[overlooked]` — *"Which SaaS contracts enter their cancellation notice window in the next 60 days, and who owns the renew/downsize/cancel decision?"*
    - `PRC-PO-10` — Stale open PO & encumbrance cleanup `[exception] [overlooked]` — *"Which old POs still tie up open budget even though work ended or the vendor stopped billing?"*
  - **C4. Vendor Spend History & Governance**
    - `PRC-PO-11` — Historical approval & pricing audit `[historical]` — *"Who approved our spend with vendor X over the past 18 months, under what contract versions, and at what unit rates?"*
    - `PRC-PO-12` — Duplicate tool / category overlap check `[alt-start: spend category/capability]` — *"Do we already have an approved vendor for this capability before onboarding another?"*
- **Ambiguities**
  - Spend threshold below which POs are optional—and whether low-dollar SaaS touching customer data still requires Procurement intake.
  - Ownership of SaaS renewal calendars (Procurement vs IT app owners vs FP&A).
  - Whether formal "receipt" applies to recurring software subscriptions or only milestone services/hardware.
- **Domain-Owner Questions**
  - Are annual SaaS renewals modeled as amendments to existing POs or net-new POs?
  - Who can grant an exception past a failed/incomplete Security or Legal gate, and must exceptions expire?
  - If an approver is on leave or departs mid-route, does approval auto-escalate or pause?
  - How are variable usage-based cloud commitments (e.g., AWS EDP) tracked against fixed PO caps?

---

## 3. HR (Employment Records) — `HR-EMP`

- **Status:** Draft / Unvalidated (no owner sign-off)
- **Role:** People Operations Specialist, HRBP, HRIS Admin, Hiring Manager (contributor)
- **Bounded Remit:** Authoritative worker lifecycle records—pre-hire/hire, worker classification (FTE/contractor/intern), reporting lines, cost-center/department, job title/level, work location/legal entity, leave of absence, transfers, offboarding/termination, and required employment compliance records.
- **Exclusions:** Pre-offer recruiting pipeline (Talent Acquisition), payroll tax/disbursement (Payroll/Finance), technical account/device provisioning (IT/`Security`), qualitative performance reviews, benefits claims administration.
- **Lifecycle:** `Offer Accepted / Pre-Hire → Active ↔ On Leave (LOA) / Transfer-Promotion → Offboarding Initiated → Terminated / Separated` *(branches: `Rescinded/No-Show`, `Converted Contractor-to-FTE`, `Rehired`, `Retroactive Correction`)*
- **Capabilities & Jobs**
  - **C1. Worker Lookup & Current Org State**
    - `HR-EMP-01` — Current employment status & profile lookup `[alt-start: name, email, employee ID, manager, Slack handle]` — *"Is this person active, on leave, or terminated, what is their worker type, and who is their manager?"*
    - `HR-EMP-02` — Reporting tree & cost-center authority lookup `[alt-start: department or cost center] [handoff → Finance/Procurement]` — *"Who reports up through manager X today, and who holds manager/budget authority for cost center Y?"*
    - `HR-EMP-03` — Managerless or unallocated worker check `[exception]` — *"Which active workers have a departed, on-leave, or missing manager or invalid cost center?"*
  - **C2. Joiner, Mover & Leaver (JML) Transitions**
    - `HR-EMP-04` — Upcoming start-date & onboarding readiness `[handoff → Security/IT]` — *"Which pre-hires start in the next 14 days, and are role, manager, entity, and start date finalized for provisioning?"*
    - `HR-EMP-05` — Role, team, or classification transfer tracking `[handoff → Security/Finance]` — *"Who changed department, role, or worker type recently so access and cost allocations can be updated?"*
    - `HR-EMP-06` — Separation effective-time & urgency handoff `[handoff → Security]` — *"What is the exact termination effective timestamp (and involuntary urgency) for worker X so access revocation aligns?"*
    - `HR-EMP-07` — No-show, rescinded offer, or start-date slip `[exception] [overlooked]` — *"A pre-hire's start date moved or offer was rescinded after provisioning kicked off—has HR updated the record to halt/reverse downstream actions?"*
  - **C3. Non-Standard Workers, Leave & Compliance**
    - `HR-EMP-08` — Contingent/contractor engagement-end tracking `[overlooked] [handoff → Procurement/Security]` — *"Which contractors or agency workers hit their contract end date this month without a recorded extension?"*
    - `HR-EMP-09` — Leave of absence (LOA) & delegation state `[overlooked] [handoff → Security/Procurement]` — *"Who is on extended leave, who is acting delegate for their approvals, and when are they due back?"*
    - `HR-EMP-10` — Mandatory employment record completeness `[exception]` — *"Which active workers are missing work authorization, signed IP/confidentiality agreements, or mandatory onboarding records?"*
  - **C4. Effective-Dated History & Audit Reconstruction**
    - `HR-EMP-11` — Point-in-time employment & org reconstruction `[historical]` — *"Who was employed in team X and reporting to manager Y on date D (e.g., during an audit or incident window)?"*
    - `HR-EMP-12` — Retroactive entry & effective-date drift audit `[historical] [overlooked]` — *"Which hires, transfers, or terminations were entered after their effective date, and what downstream systems lagged?"*
    - `HR-EMP-13` — Rehire & contractor-to-FTE identity linkage `[historical] [overlooked]` — *"Is this incoming FTE a former employee or converted contractor, and are prior and current records cleanly linked?"*
- **Ambiguities**
  - Whether contractors, consultants, and external auditors live in HR employment records or only in Procurement/IT directory.
  - Meaning of "termination date" across time zones (last working day vs payroll end date vs access cutoff).
  - Visibility boundary between operational directory fields and restricted HR fields (compensation, termination cause, medical LOA).
- **Domain-Owner Questions**
  - Which system is authoritative for contingent workers and agency staff—HRIS, Procurement, or IT?
  - During parental/medical LOA, does a worker remain `Active` for approvals/directory or shift to suspended?
  - How are immediate involuntary terminations signaled to Security ahead of normal HRIS batch syncs?
  - Does a contractor-to-FTE conversion preserve the original worker ID or create a new one?

---

## 4. Security (Access Grants) — `SEC-ACC`

- **Status:** Draft / Unvalidated (no owner sign-off)
- **Role:** IAM / Security Engineer, System/App Owner (approver), GRC / Compliance Analyst
- **Bounded Remit:** Access request intake, approval provenance, entitlement provisioning, JIT/break-glass privilege elevation, periodic recertification, revocation/deprovisioning, and audit evidence for human and non-human access to corporate and production systems.
- **Exclusions:** Authoritative employment/org dates (`HR`), threat detection/SIEM/vuln management (SecOps outside IAM), end-customer product RBAC (`Software Delivery`), physical badge logistics (Workplace, unless explicitly bundled).
- **Lifecycle:** `Requested → Approved → Provisioned / Active → Recertified / Modified → Revoked / Expired` *(branches: `Denied`, `Break-Glass/JIT Auto-Expiring`, `Suspended (LOA)`, `Orphaned / Out-of-Band`)*
- **Capabilities & Jobs**
  - **C1. Access Inventory & Provenance Lookup**
    - `SEC-ACC-01` — Subject effective-access footprint `[alt-start: person, email, worker ID, service account]` — *"What systems, roles, and privileged groups can this identity access right now—directly or via inherited groups?"*
    - `SEC-ACC-02` — System/resource privilege roster `[alt-start: prod DB, cloud account, repo, SaaS app]` — *"Who currently holds admin or production-data access to system X, and on what basis?"*
    - `SEC-ACC-03` — Grant approval & expiry provenance — *"Who requested and approved this access grant, under what justification/ticket, and when does it expire?"*
  - **C2. Elevated Access, SoD & Drift Control**
    - `SEC-ACC-04` — Break-glass & JIT elevation review `[exception] [handoff → Incident Operations]` — *"Which emergency production elevations were used this week, did all auto-expire, and does each tie to a valid incident?"*
    - `SEC-ACC-05` — Segregation-of-duties (SoD) conflict check `[exception] [handoff → Finance/Software Delivery]` — *"Does anyone hold toxic privilege combinations—like approving POs and releasing AP payments, or self-approving and deploying prod code?"*
    - `SEC-ACC-06` — Out-of-band / unapproved privilege drift `[exception] [overlooked]` — *"Which live entitlements in target systems have no matching approved request (direct manual grant)?"*
  - **C3. Revocation, Lifecycle Hygiene & Non-Human Access**
    - `SEC-ACC-07` — Terminated-worker revocation verification `[exception] [handoff → HR]` — *"Do any separated employees or expired contractors still hold active accounts, SSO sessions, API tokens, or SSH keys past SLA?"*
    - `SEC-ACC-08` — Role-transfer privilege creep check `[overlooked] [handoff → HR]` — *"Which employees moved teams in the last 90 days yet still retain entitlements from their prior role?"*
    - `SEC-ACC-09` — Orphaned, dormant & service-account hygiene `[exception] [overlooked]` — *"Which service accounts, API keys, or shared logins lack an active human owner or haven't been used/rotated within policy?"*
    - `SEC-ACC-10` — Leave-of-absence privilege suspension `[overlooked] [handoff → HR]` — *"Were privileged entitlements suspended for workers on extended leave, and are they tracked for clean restoration?"*
  - **C4. Recertification & Historical Audit**
    - `SEC-ACC-11` — Access recertification campaign & remediation — *"Which quarterly access reviews are overdue, and were every reviewer's 'revoke' decisions actually executed?"*
    - `SEC-ACC-12` — Point-in-time access reconstruction `[historical]` — *"Who had access to customer production store X during window T1–T2, and who authorized it?"*
    - `SEC-ACC-13` — Revocation SLA compliance history `[historical]` — *"Across the audit period, what share of terminations and denied recertifications met our revocation SLA?"*
- **Ambiguities**
  - Boundary between IT Helpdesk (standard SaaS/birthright access) and Security IAM (production, privileged, and customer-data access).
  - Granularity of tracked entitlements: IdP group membership vs fine-grained in-app roles inside third-party SaaS tools.
  - Scope of non-human identities (CI/CD tokens, vendor support accounts, personal access tokens) inside the access-grant inventory.
- **Domain-Owner Questions**
  - What is the revocation SLA for voluntary vs involuntary exits, and when does the SLA clock start (HR termination timestamp vs ticket creation)?
  - Are birthright role-based grants exempt from individual approval artifacts during SOC 2 sampling?
  - Who inherits ownership of service/shared accounts when the original creator leaves?
  - Does break-glass elevation require post-hoc manager approval, or is linkage to a SEV-1/2 incident sufficient?

---

## 5. Customer Support (Tickets & Escalations) — `SUP-TKT`

- **Status:** Draft / Unvalidated (no owner sign-off)
- **Role:** Support Engineer (Tier 1/2/3), Support Lead / Escalation Manager, TAM (consulted)
- **Bounded Remit:** Customer-reported issue intake, triage, prioritization, SLA tracking, troubleshooting, escalations to Engineering/Incident Ops/Account teams, customer updates, and closure/reopen handling.
- **Exclusions:** Production outage command & infrastructure mitigation (`Incident Operations`), code fixes & releases (`Software Delivery`), contract renewals/commercial negotiation (`Sales`), billing adjustments/collections (`Finance AR`).
- **Lifecycle:** `Submitted → Triaged & Prioritized → In Progress (T1/T2) ↔ Pending Customer / Escalated → Resolved / Workaround → Closed` *(branches: `Reopened`, `Merged/Duplicate`, `Deflected`, `Auto-Closed`)*
- **Capabilities & Jobs**
  - **C1. Queue Triage, Routing & SLA Control**
    - `SUP-TKT-01` — Account & ticket operational lookup `[alt-start: ticket ID, customer account, user email, product area, support tier]` — *"What open tickets does customer X have right now, what is their SLA tier, and who owns each?"*
    - `SUP-TKT-02` — SLA breach & at-risk triage `[exception]` — *"Which open tickets are nearing or past first-response or resolution SLA, and what is blocking movement?"*
    - `SUP-TKT-03` — Unassigned, bouncing, or stalled-ticket check `[exception]` — *"Which tickets sit unassigned, bounced across queues, or stalled in 'waiting on engineering' with no update?"*
  - **C2. Cross-Domain Escalation & Handoff**
    - `SUP-TKT-04` — Defect escalation tracking `[handoff → Software Delivery]` — *"Which customer tickets wait on a linked engineering bug, what release targets the fix, and was any silently deprioritized?"*
    - `SUP-TKT-05` — Multi-account symptom clustering & incident trigger `[handoff → Incident Operations] [alt-start: spike in similar tickets]` — *"Are these incoming tickets across multiple customers actually an undeclared production incident requiring Incident Ops?"*
    - `SUP-TKT-06` — Active-incident ticket linkage & comms `[handoff → Incident Operations]` — *"Which open tickets map to active incident INC-X, and have all impacted customers received the latest update?"*
    - `SUP-TKT-07` — VIP & renewal-risk escalation alert `[handoff → Sales]` — *"Which strategic or up-for-renewal accounts carry unresolved high-severity escalations Sales/CSM must know about?"*
  - **C3. Resolution Quality & Overlooked Channels**
    - `SUP-TKT-08` — Reopened & premature-closure review `[exception] [overlooked]` — *"Which tickets reopened or auto-closed on timeout while the underlying issue remained unresolved?"*
    - `SUP-TKT-09` — Back-channel / untracked escalation capture `[exception] [overlooked] [alt-start: Slack Connect or Sales DM]` — *"Are enterprise customers routing urgent issues through shared Slack or AEs without a tracked ticket or SLA clock?"*
    - `SUP-TKT-10` — Promised workaround & follow-up closure `[overlooked]` — *"Did support promise a customer a temporary limit override, check-in, or fix notification that hasn't been closed out?"*
  - **C4. Account History & Defect Feedback**
    - `SUP-TKT-11` — Historical account support & SLA attainment `[historical] [handoff → Sales]` — *"Over the past 12 months, how many high-severity tickets did customer X file, what was actual SLA attainment, and what hurt most?"*
    - `SUP-TKT-12` — Repeat-defect & escalation-driver trend `[historical] [handoff → Software Delivery]` — *"Which product modules or lingering bugs drove the most escalations and engineering interrupts last quarter?"*
- **Ambiguities**
  - Whether SLA clocks pause during `Pending Customer` or `Waiting on Engineering`, and how custom contractual SLAs override standard tiers.
  - Boundary between Tier-3 support debugging, an Engineering bug, and a production incident.
  - Whether merged duplicates and Slack threads count toward ticket volume and SLA metrics.
- **Domain-Owner Questions**
  - Where are bespoke contractual SLAs stored, and how does Support know when an account has non-standard terms?
  - Who notifies customers when a fix ships for a ticket previously closed with a workaround—Support, CSM, or Product?
  - What ticket volume or severity threshold mandates paging Incident Operations?
  - How should feature requests disguised as support tickets hand off to Product/Software Delivery?

---

## 6. Incident Operations (Production Incidents) — `INC-OPS`

- **Status:** Draft / Unvalidated (no owner sign-off)
- **Role:** On-Call Engineer, Incident Commander (IC), Comms Lead, SRE / Operations Manager
- **Bounded Remit:** Production disruption detection/declaration, severity classification, incident command, mitigation/restoration coordination, status-page/internal comms, post-incident reviews (postmortems), and corrective action-item tracking.
- **Exclusions:** Individual customer ticket handling (`Customer Support`), standard product development/releases (`Software Delivery`), corporate IT/office outages (IT), security breach forensics & legal disclosure (`Security`/Legal, though co-commanded on security incidents).
- **Lifecycle:** `Alert / Symptom → Declared & Classified → Investigating / Mitigating → Service Restored → Postmortem Reviewed → Actions Tracked → Closed` *(branches: `Severity Changed`, `False Alarm/Cancelled`, `Mitigated via Rollback/Hotfix`, `Recurred`)*
- **Capabilities & Jobs**
  - **C1. Detection, Declaration & Active Command**
    - `INC-OPS-01` — Active incident state & blast-radius view `[alt-start: incident ID, service/region, customer impact, alert]` — *"What production incidents are active, who is IC, what customer capabilities are degraded, and what is the mitigation plan?"*
    - `INC-OPS-02` — Recent-change correlation `[handoff → Software Delivery] [alt-start: degraded service/metric]` — *"What deploys, feature-flag flips, or config/infra changes hit service X in the 24 hours before symptoms began?"*
    - `INC-OPS-03` — Cross-team paging & comms alignment `[handoff → Customer Support/Security]` — *"Are the right service owners engaged, is Support synced on external messaging, and does Security need to join?"*
  - **C2. Mitigation, Exposure & Silent-Failure Checks**
    - `INC-OPS-04` — Mitigation path & emergency change coordination `[handoff → Software Delivery/Security]` — *"Should we roll back release R, toggle a flag, or ship a hotfix—and who authorized any break-glass prod access?"*
    - `INC-OPS-05` — Unacknowledged alert & undeclared outage check `[exception] [overlooked]` — *"Did critical alerts go unacknowledged or did customer-visible error rates spike without an incident ever being declared?"*
    - `INC-OPS-06` — Uptime SLA exposure & comms cadence check `[handoff → Customer Support/Sales]` — *"Has outage duration breached enterprise uptime SLAs, and are status updates going out on schedule?"*
  - **C3. Postmortems & Action-Item Accountability**
    - `INC-OPS-07` — Postmortem completion & timeliness check `[exception]` — *"Which SEV-1/SEV-2 incidents from the past 30 days still lack a completed, reviewed postmortem?"*
    - `INC-OPS-08` — Postmortem action-item rot check `[exception] [overlooked] [handoff → Software Delivery]` — *"Which high-priority corrective actions are overdue, unassigned, or silently dropped from engineering backlogs?"*
    - `INC-OPS-09` — Near-miss & partial-degradation capture `[overlooked]` — *"Which near-misses or self-healed degradations narrowly avoided major outage and still need follow-up fixes?"*
  - **C4. Reliability History & Recurrence**
    - `INC-OPS-10` — Exact incident timeline & impact audit `[historical]` — *"What happened minute-by-minute in INC-X—detection, declaration, mitigation, and exact customer-impact window?"*
    - `INC-OPS-11` — Repeat-incident & systemic-cause trend `[historical] [handoff → Software Delivery]` — *"Which services, failure modes, or unfinished action items caused repeat incidents over the last two quarters?"*
    - `INC-OPS-12` — Change-triggered vs external outage split `[historical] [handoff → Software Delivery]` — *"What share of recent incidents were caused by our own releases/config changes vs third-party dependencies?"*
- **Ambiguities**
  - Boundary between a single-tenant customer bug (`Support` + `Software Delivery`) and a declared production incident.
  - Whether third-party cloud/vendor outages count in internal reliability metrics and require full postmortems.
  - Ownership of postmortem action items once transferred into product team backlogs (SRE/Incident Ops vs Engineering Managers).
- **Domain-Owner Questions**
  - Which severities mandate a formal postmortem, and what is the completion SLA?
  - How are detection and restoration timestamps defined when degradation precedes alerting?
  - Who calculates and approves customer SLA credits—Incident Ops, Support, Finance, or Sales?
  - How does command transfer if a production outage becomes a security incident without fragmenting the timeline?

---

## 7. Sales (Deals & Delivery Commitments) — `SLS-DL`

- **Status:** Draft / Unvalidated (no owner sign-off)
- **Role:** Account Executive (AE), Solutions Engineer (SE), Sales Manager, Deal Desk / RevOps
- **Bounded Remit:** Qualified deal progression, commercial quoting/approvals, deal closing (new, expansion, renewal), and explicit customer delivery commitments (roadmap features, integrations, custom SLAs, go-live/onboarding dates) made to close or retain business.
- **Exclusions:** Pre-qualified marketing lead gen (Marketing), building/shipping features (`Software Delivery`), day-to-day customer support (`Customer Support`), legal contract drafting (Legal, approval state tracked), invoicing/RevRec/collections (`Finance AR`).
- **Lifecycle:** `Qualified Opportunity → Solutioning → Quote & Commitment Review → Deal Desk Approval → Closed-Won → Handed Off to Delivery/Support → Fulfilled / Renewed` *(branches: `Closed-Lost`, `Slipped`, `Amended`, `Commitment At Risk/Breached`, `Churned`)*
- **Capabilities & Jobs**
  - **C1. Deal Pipeline, Terms & Commercial Approvals**
    - `SLS-DL-01` — Active deal state & close-blocker lookup `[alt-start: account, opportunity ID, AE, close quarter, ARR tier]` — *"Where does deal X stand, what non-standard terms or approvals remain open, and can it close this quarter?"*
    - `SLS-DL-02` — Non-standard commercial & SLA term gate `[exception] [handoff → Legal/Finance/Support]` — *"Does this quote include custom discounts, payment terms, uptime SLAs, or opt-outs requiring Deal Desk, Finance, or Support sign-off?"*
    - `SLS-DL-03` — Slipped & stalled commit-deal review `[exception]` — *"Which commit-forecast deals pushed close dates repeatedly or lack technical/buyer sign-off late in the quarter?"*
  - **C2. Delivery Commitment Governance & Handoff**
    - `SLS-DL-04` — Customer delivery commitment register `[alt-start: customer, promised feature/date, deal ID] [handoff → Software Delivery]` — *"What features, integrations, certifications, or go-live dates did we promise customer X, and are they contractual or verbal?"*
    - `SLS-DL-05` — Unbacked / unapproved commitment check `[exception] [handoff → Software Delivery]` — *"Which late-stage or closed deals contain delivery promises with no approved Engineering/Product owner or linked delivery item?"*
    - `SLS-DL-06` — Post-close handoff completeness `[handoff → Customer Support/Software Delivery]` — *"After deal X closed-won, were custom SLAs, delivery dates, and scope cleanly transferred to Support and Delivery?"*
    - `SLS-DL-07` — Commitment-slip revenue/churn alert `[exception] [handoff → Software Delivery]` — *"Which engineering delays now jeopardize a contractual milestone, acceptance payment, or upcoming renewal?"*
  - **C3. Renewals & Overlooked Promises**
    - `SLS-DL-08` — Side-channel / RFP promise capture `[exception] [overlooked] [alt-start: email/call notes/RFP doc]` — *"Did an AE or SE make an RFP answer or email promise ('coming in Q3') that bypassed Deal Desk and contract capture?"*
    - `SLS-DL-09` — Renewal readiness & promise-fulfillment check `[overlooked] [handoff → Customer Support/Incident Operations]` — *"Before customer X's renewal, did we deliver everything promised at sale—and did outages or open escalations hurt trust?"*
    - `SLS-DL-10` — Contingent billing / acceptance-clause tracking `[overlooked] [handoff → Finance/Software Delivery]` — *"Which closed deals carry go-live or feature-acceptance conditions gating billing or allowing customer opt-out?"*
  - **C4. Deal History & Post-Mortem Learning**
    - `SLS-DL-11` — Historical contract & commitment lineage `[historical]` — *"What was promised at initial sale vs added in amendments/renewals for account X, and who approved each exception?"*
    - `SLS-DL-12` — Win/loss & missed-commitment pattern review `[historical] [handoff → Software Delivery]` — *"How many losses or churns over the past year cited missing roadmap items or missed delivery commitments?"*
- **Ambiguities**
  - Threshold for a tracked "delivery commitment" (binding contract clause/SOW vs RFP answer vs informal sales-call expectation).
  - Post-close ownership split across AE, CSM, and Professional Services for onboarding and renewals.
  - Authoritative source when CRM deal fields conflict with the countersigned PDF order form/MSA.
- **Domain-Owner Questions**
  - Who can approve a customer-facing delivery date before contract signature—VP Product, Engineering Lead, or Deal Desk?
  - Are RFP technical questionnaire commitments tracked as formal delivery obligations?
  - How do bespoke contractual SLAs flow to Support and Incident Ops post-signature?
  - How are post-close scope changes captured so Sales, Finance, and Software Delivery stay synchronized?

---

## 8. Software Delivery (Requirement to Production) — `SWD-REL`

- **Status:** Draft / Unvalidated (no owner sign-off)
- **Role:** Product Manager, Engineering Manager, Software Engineer, QA / Release Manager
- **Bounded Remit:** Turning validated requirements (roadmap, sales commitments, support defects, incident remediations) into scoped work, code changes, peer review, automated/manual verification, change approval, production deployment, feature-flag rollout, and post-deploy verification.
- **Exclusions:** Commercial deal negotiation (`Sales`), customer ticket intake/triage (`Customer Support`), live outage command (`Incident Operations`, though Engineering provides responders/hotfixes), workforce IAM administration (`Security`, though repo/deploy change-control and SoD apply).
- **Lifecycle:** `Requirement → Scoped & Prioritized → In Dev → Reviewed & Tested → Release-Ready → Deployed to Prod → Rolled Out & Validated` *(branches: `Blocked/Deferred`, `Cancelled`, `Emergency Hotfix`, `Rolled Back/Reverted`)*
- **Capabilities & Jobs**
  - **C1. Requirement Intake & End-to-End Traceability**
    - `SWD-REL-01` — Requirement-to-production status lookup `[alt-start: requirement/epic, ticket, PR/commit, release tag, customer commitment]` — *"Where is requirement X—what code implements it, is it deployed to production, and is it enabled for customers?"*
    - `SWD-REL-02` — External demand & commitment alignment `[handoff → Sales/Customer Support/Incident Operations]` — *"Which active engineering items back Sales commitments, escalated Support bugs, or SEV-1 postmortem actions—and are any slipping?"*
    - `SWD-REL-03` — Orphaned code / unlinked change check `[exception]` — *"Which merged PRs or deployed changes lack a linked requirement, bug, or incident justifying why they exist?"*
  - **C2. Delivery Execution & Release Readiness**
    - `SWD-REL-04` — Blocked work & cross-team dependency triage `[exception]` — *"Which in-flight deliverables are stalled on upstream services, migrations, security reviews, or unreviewed PRs?"*
    - `SWD-REL-05` — Release candidate scope & readiness check — *"What exact changes sit in release R, have all tests/approvals passed, and do Support/Sales need release briefings?"*
  - **C3. Change Control, Deployment & Runtime Rollout**
    - `SWD-REL-06` — Change-control & SoD compliance check `[exception] [handoff → Security]` — *"Did any production deploy bypass peer review, CI checks, or separation of duties (e.g., author self-approved or pushed directly)?"*
    - `SWD-REL-07` — Emergency hotfix & post-hoc review tracking `[exception] [handoff → Incident Operations]` — *"Which hotfixes bypassed normal release gates during an incident, and were retrospective reviews and tests completed?"*
    - `SWD-REL-08` — Feature-flag, config & infra change visibility `[overlooked] [handoff → Incident Operations]` — *"What production behavior changed via feature-flag flips, env config, or DB migrations outside a standard app release?"*
    - `SWD-REL-09` — Rollback & partial-rollout drift check `[exception] [overlooked]` — *"Was release R cleanly rolled back across all regions/tenants, or are some customers stuck on a half-migrated or broken state?"*
  - **C4. Historical Provenance & Delivery Flow**
    - `SWD-REL-10` — Point-in-time production state & change audit `[historical] [handoff → Security/Incident Operations]` — *"What exact build, config, and feature-flag state ran for service X on date D, and who authored, reviewed, and deployed each change?"*
    - `SWD-REL-11` — Silent deferral & scope-drop check `[historical] [overlooked] [handoff → Sales/Customer Support]` — *"Which committed items were silently de-scoped or pushed across releases without notifying Sales or Support?"*
    - `SWD-REL-12` — Release rework & rollback trend `[historical] [handoff → Incident Operations]` — *"Which releases needed hotfixes or rollbacks last quarter, and what delivery bottlenecks inflated lead time?"*
- **Ambiguities**
  - Definition of "shipped to production": merged to `main`, deployed dark behind a flag, enabled for canary tenants, or GA for all customers.
  - Whether IaC, DB migrations, third-party SaaS config, and ML/prompt/config changes share the same change-control gate as app code.
  - Boundary between Product Management (acceptance/rollout) and Engineering (deployment completion).
- **Domain-Owner Questions**
  - For SOC 2 change management, is approval required per PR, per release, or both—and what qualifies as an emergency bypass?
  - Are customer-visible feature-flag flips governed as production changes or routine product/support operations?
  - When work backing a Sales commitment or escalated Support bug slips, what is the required escalation path?
  - Does "done" include post-deploy monitoring validation, or stop at deployment success?

---

### Next Step (Pending Review)
This first-pass inventory proposes **99 provisional job IDs** across 8 bounded domains. Before mapping each job to existing pack support or visible gaps, domain-owner review is needed to resolve the listed ambiguities, prune out-of-scope overlaps, and add domain-specific missing jobs.
