# Human Resources

**Accountable domain:** Human Resources

**Proposed ontology families:** Talent, workforce records, rewards and employee relations

Owns employment and eligibility facts. Finance owns disbursement; identity administrators own technical access changes.

### Talent Acquisition

**Included work:** Requisition management, Candidate pipeline, Offer management

**Accountable roles and proposed sources:**
- Role/system: recruiter and hiring manager; applicant tracking system. Lifecycle: requisition → sourcing → interview → offer → accept → hire or close.

**Adjacent ownership boundary:** Owns employment and eligibility facts. Finance owns disbursement; identity administrators own technical access changes.

#### Requisition management

**Requisition management** — requisition ↔ position, budget line, hiring manager, level, location. 

Candidate accountable role: recruiter and hiring manager

- **TASK-F3.1.1** · open a backfill
  - open a backfill [departing employee, position, budget confirmation]. Now: open requisitions. As-of: approved headcount at plan date. Proposed records: requisition ↔ position, budget line, hiring manager, level, location.
- **TASK-N3.1.1** · Open approved requisition and move candidates through structured interview stages
  - Open approved requisition and move candidates through structured interview stages (*Facts:* budget req ID, level/band, target start date, interview rubric scores, diversity funnel metrics; *Current vs PIT:* Current=live open req count and candidate pipeline stage; PIT=historical time-to-fill and approved headcount plan snapshot as of quarter start). Proposed records: `HeadcountPlan -> JobRequisition -> Candidate -> InterviewScorecard -> HiringManager`.

#### Candidate pipeline

**Candidate pipeline** — candidate ↔ application, stage, interviewer feedback, requisition. 

Candidate accountable role: recruiter and hiring manager

Single-task capability; further task discrimination is untested.

- **TASK-F3.1.2** · summarise feedback for a hiring decision
  - summarise feedback for a hiring decision [scorecards, role criteria, interviewers]. Now: the current stage. As-of: the stage history, used for time-to-hire and fairness review. Proposed records: candidate ↔ application, stage, interviewer feedback, requisition.

#### Offer management

**Offer management** — offer ↔ candidate, level, band, approver, start date. 

Candidate accountable role: recruiter and hiring manager

- **TASK-F3.1.3** · approve an above-band offer
  - approve an above-band offer [band, proposed pay, justification, approver]. Now: the current band. As-of: the band in effect when the offer was made. Proposed records: offer ↔ candidate, level, band, approver, start date.
- **TASK-N3.1.2** · Assemble offer package, secure comp/board equity approval, and clear background check
  - Assemble offer package, secure comp/board equity approval, and clear background check (*Facts:* geo-adjusted salary band, target equity units, start date, screening adjudication status; *Current vs PIT:* Current=signed offer status and pending board consent; PIT=comp band version and 409A strike price applicable on offer/grant approval date). Proposed records: `Candidate -> OfferLetter -> CompBand -> EquityGrantRequest -> BackgroundCheck`.
- **HR-EMP-07** · No-show, rescinded offer, or start-date slip
  - A pre-hire's start date moved or offer was rescinded after provisioning kicked off—has HR updated the record to halt/reverse downstream actions? Earlier evidence requirement: Absent in hr and security: hr.employment.recorded overwrites hr:Employee(employment_status,effective_on) in place with no pre-hire/rescinded/no-show lifecycle, start-date revision history, or downstream halt/reversal event.

### Employee Records and Lifecycle

**Included work:** Onboarding (shared with Security and IT), Job and organisation change, Offboarding (shared with Security, Finance, IT), Contractor and contingent workers (shared with Procurement), Worker identity and service continuity

**Accountable roles and proposed sources:**
- Role/system: HR operations; HR information system (authoritative for worker identity). Lifecycle: pre-hire → onboard → active → change → leave → terminate → rehire.
- HR operations lead; HR identity and assignment history; link person → open interval → transition → validate prior service

**Adjacent ownership boundary:** Owns employment and eligibility facts. Finance owns disbursement; identity administrators own technical access changes.

#### Onboarding (shared with Security and IT)

**Onboarding (shared with Security and IT)** — worker ↔ position, manager, start date, equipment, access bundle. 

Candidate accountable role: HR operations

- **TASK-F3.2.1** · trigger day-one provisioning
  - trigger day-one provisioning [start date, role, location, manager]. Now: pending onboarding tasks. As-of: what access was requested at hire. Proposed records: worker ↔ position, manager, start date, equipment, access bundle.
  - Trigger HRIS-to-IT/Security provisioning workflow and verify work authorization (*Facts:* legal name, work location, department/role template, manager, verified I-9 date; *Current vs PIT:* Current=active onboarding completion state; PIT=effective hire date and initial role/location assignment for tenure and compliance audits). Proposed records: `Employee -> StartDate -> I9/TaxForms -> EquipmentOrder -> IdPAccount`.
- **HR-EMP-04** · Upcoming start-date & onboarding readiness
  - Which pre-hires start in the next 14 days, and are role, manager, entity, and start date finalized for provisioning? Earlier evidence requirement: Absent in hr and security: hr.employment.recorded only projects hr:Employee(employee_id,employment_status,effective_on) with no pre-hire state, role, manager, legal entity, readiness flags, or date-window query; security only projects AccessGrant->GRANTED_TO->hr:Employee.
- **HR-EMP-10** · Mandatory employment record completeness
  - Which active workers are missing work authorization, signed IP/confidentiality agreements, or mandatory onboarding records? Earlier evidence requirement: Absent in hr and all packs: hr.employment.recorded only projects hr:Employee(employee_id,employment_status,effective_on) with no work authorization, IP/confidentiality agreement, onboarding document types/events, or completeness query plugin.

#### Job and organisation change

**Job and organisation change** — worker ↔ position, manager, department, effective-dated job record. 

Candidate accountable role: HR operations

- **TASK-F3.2.2** · process a transfer
  - process a transfer [new position, effective date, approvals, access implications]. Now: the current manager and department. As-of: the manager on a past date, needed for approval audits and review history. Proposed records: worker ↔ position, manager, department, effective-dated job record.
- **TASK-N3.2.2** · Process promotion/transfer or reconstruct reporting tree for a past audit/commission dispute
  - Process promotion/transfer or reconstruct reporting tree for a past audit/commission dispute (*Facts:* effective date, old/new title, grade, manager ID, cost center; *Current vs PIT:* Current=live org chart and active manager; PIT=exact manager, title, and cost center effective on any past date `T`). Proposed records: `Employee -> JobHistory -> ManagerRelationship -> Department -> CostCenter`.
- **HR-EMP-02a** · Manager reporting-tree lookup
  - Who does this employee currently report to? Earlier evidence requirement: Current HR manager-to-direct/indirect report hierarchy
- **HR-EMP-03** · Managerless or unallocated worker check
  - Which active workers have a departed, on-leave, or missing manager or invalid cost center? Earlier evidence requirement: Absent in hr: hr.employment.recorded only upserts hr:Employee(employee_id,employment_status,effective_on); no manager relationship, cost-center field/catalog, status enum, or exception/completeness query plugin exists.
- **HR-EMP-05** · Role, team, or classification transfer tracking
  - Who changed department, role, or worker type recently so access and cost allocations can be updated? Earlier evidence requirement: Absent across hr, security, finance: hr.employment.recorded only upserts hr:Employee(employee_id,employment_status,effective_on) with no department, role, worker type, or transfer event; finance has no employee cost-allocation schema.
- **HR-EMP-12** · Audit late entries against HR effective dates
  - Which HR changes were entered after their effective dates? Earlier evidence requirement: Absent across hr and downstream packs: hr.employment.recorded only projects hr:Employee(employee_id,employment_status,effective_on) via overwriting upsert without projecting entry/recorded timestamp, without transfer events, and without a drift or downstream-lag audit query.
- **HR-EMP-14** · Current headcount & roster by org dimension
  - How many active workers are in Engineering today, by legal entity and worker type, and who are they? Earlier evidence requirement: active worker records department, legal entity, and location attributes worker type classification (contractor system of record unresolved)
- **PRC-PO-02b** · Approver current active-role verification
  - Is the named approver still employed, and do they currently hold the required role? Earlier evidence requirement: Current HR employment and role status for listed approvers

#### Offboarding (shared with Security, Finance, IT)

**Offboarding (shared with Security, Finance, IT)** — worker ↔ termination date, reason, assets, access, final pay items. 

Candidate accountable role: HR operations

- **TASK-F3.2.3** · run an involuntary termination
  - run an involuntary termination [effective time, access cut-off timing, asset list, final pay rules]. Now: open offboarding tasks. As-of: employment status at the exact time of an event under investigation. Proposed records: worker ↔ termination date, reason, assets, access, final pay items.
  - Coordinate involuntary termination, statutory final paycheck, and immediate session kill (*Facts:* jurisdiction final-pay deadline, accrued PTO, severance release window, exact termination timestamp; *Current vs PIT:* Current=terminated/alumni status with zero active sessions; PIT=employment active window and exact minute access was revoked vs termination notice). Proposed records: `Employee -> SeparationCase -> FinalPayCalc -> SeveranceAgreement -> SecurityRevocationTicket`.
- **HR-EMP-06** · Separation effective-time & urgency handoff
  - When should access end for this worker, and which authorized source confirms the cutoff? Earlier evidence requirement: Partial only: hr.employment.recorded projects hr:Employee(employee_id,employment_status,effective_on), and security projects AccessGrant(grant_id,resource,granted_on,revoked_on)->GRANTED_TO->hr:Employee via security.accessgrant.recorded and security.granted_to.recorded; exact timestamp/timezone and involuntary urgency are absent.

#### Contractor and contingent workers (shared with Procurement)

**Contractor and contingent workers (shared with Procurement)** — contractor ↔ vendor, sponsor, statement of work, end date, access. 

Candidate accountable role: HR operations

- **TASK-F3.2.4** · extend a contractor
  - extend a contractor [sponsor approval, contract amendment, new end date]. Now: active contractors. As-of: who sponsored the contractor at a given time. Proposed records: contractor ↔ vendor, sponsor, statement of work, end date, access.
- **TASK-N3.1.3** · Classify and extend or convert long-tenured contractor
  - Classify and extend or convert long-tenured contractor (*Facts:* jurisdiction classification test, tenure length, SOW end date, scope of direction; *Current vs PIT:* Current=active contractor tenure and PO end date; PIT=worker classification status during prior engagement periods for tax/audit defense). Proposed records: `Contractor -> StaffingAgency/EOR -> SOW/PO -> WorkerClassificationAssessment -> Manager`.
- **HR-EMP-08** · Contingent/contractor engagement-end tracking
  - Which contractors or agency workers hit their contract end date this month without a recorded extension? Earlier evidence requirement: Absent across hr, procure, security: hr only projects hr:Employee(employee_id,employment_status,effective_on); procure only projects PurchaseOrder(po_id,supplier,issued_on) and Approval->APPROVED_BY->hr:Employee; no contractor type, contract end date, or extension exists.

#### Worker identity and service continuity

**Worker identity and service continuity** — Person → employment or contract intervals → identity transition → effective eligibility policy 

Candidate accountable role: HR operations lead

- **HR-EMP-01** · Worker classification lookup
  - What worker classification is recorded for this employee? Earlier evidence requirement: An authoritative classification for the exact employee and effective date.
- **HR-EMP-11** · Point-in-time employment & org reconstruction
  - Who was employed in team X and reporting to manager Y on date D (e.g., during an audit or incident window)? Earlier evidence requirement: Absent in hr: hr.employment.recorded upserts hr:Employee(employee_id,employment_status,effective_on) in place with no team membership, no manager reporting edge, no valid_from/valid_to history, and no point-in-time query.
- **HR-EMP-13** · Rehire & contractor-to-FTE identity linkage
  - Is this incoming FTE a former employee or converted contractor, and are prior and current records cleanly linked? Earlier evidence requirement: Absent in hr: hr:Employee only has key employee_id and properties employment_status and effective_on; hr does not declare worker type, rehire/conversion events, person-identity matching fields, or extends_core_edges SAME_AS for Employee.
- **HR-EMP-15** · Recorded employment status
  - What employment status is recorded for this employee and what effective date accompanies it? Earlier evidence requirement: The scoped employee record, employment_status and effective_on with the source event.
- **TASK-C05** · Which earlier service intervals count for this returning worker?
  - Which earlier service intervals count for this returning worker? Proposed records: Person → employment or contract intervals → identity transition → effective eligibility policy

### Compensation, Payroll and Benefits

**Included work:** Payroll processing (shared with Finance), Compensation review cycle, Retroactive pay correction (exceptional), Benefits and leave, Equity award administration, Workplace accommodations

**Accountable roles and proposed sources:**
- Role/system: compensation and payroll specialists; payroll system and benefits provider. Lifecycle: plan → change → calculate → approve → pay → correct.
- Compensation lead; Equity administration system; authorize award → grant → vest → exercise or cancel
- HR benefits lead; Restricted accommodations register; request → approve → implement → review

**Adjacent ownership boundary:** Owns employment and eligibility facts. Finance owns disbursement; identity administrators own technical access changes.

#### Payroll processing (shared with Finance)

**Payroll processing (shared with Finance)** — pay run ↔ worker, salary, deductions, time off, tax jurisdiction. 

Candidate accountable role: compensation and payroll specialists

- **TASK-F3.3.1** · validate a pay run
  - validate a pay run [changes since last run, new hires, leavers, variances]. Now: the current salary. As-of: the salary effective during the pay period. Proposed records: pay run ↔ worker, salary, deductions, time off, tax jurisdiction.
- **TASK-N3.3.1** · Audit payroll variance report and release biweekly/monthly payroll funding
  - Audit payroll variance report and release biweekly/monthly payroll funding (*Facts:* base rate, variable pay inputs, tax withholdings, benefit deductions, funding total; *Current vs PIT:* Current=current salary and withholding elections; PIT=exact gross-to-net register and tax jurisdiction rules in effect for a specific historical pay period). Proposed records: `Employee -> PayGroup -> TimeOff/CommissionInput -> PayrollRun -> TaxFiling`.

#### Compensation review cycle

**Compensation review cycle** — proposal ↔ worker, band, rating, budget pool, approver. 

Candidate accountable role: compensation and payroll specialists

- **TASK-F3.3.2** · check a manager's proposals against the pool
  - check a manager's proposals against the pool [pool, proposals, eligibility]. Now: draft proposals. As-of: compensation before and after the cycle's effective date. Proposed records: proposal ↔ worker, band, rating, budget pool, approver.
- **TASK-N3.3.2** · Execute annual merit/promo cycle and run gender/level pay-equity regression
  - Execute annual merit/promo cycle and run gender/level pay-equity regression (*Facts:* compa-ratio, performance rating, budget pool, equity vest cliff/schedule; *Current vs PIT:* Current=active total target comp and vested share count; PIT=historical comp snapshot prior to cycle adjustment and vesting status as of termination or liquidity date). Proposed records: `Employee -> CompReview -> SalaryHistory -> EquityGrant -> VestingEvent`.

#### Retroactive pay correction (exceptional)

**Retroactive pay correction (exceptional)** — correction ↔ original pay run, effective date, reason. 

Candidate accountable role: compensation and payroll specialists

Single-task capability; further task discrimination is untested.

- **TASK-F3.3.3** · compute back pay for a late-entered raise
  - compute back pay for a late-entered raise [effective date, old and new rate, affected periods]. Now: the corrected record. As-of: what was actually paid in each past period. Proposed records: correction ↔ original pay run, effective date, reason.

#### Benefits and leave

**Benefits and leave** — worker ↔ plan, dependants, leave request, balance, policy. Person → employment intervals → effective benefit policy → eligibility decision.

Candidate accountable role: compensation and payroll specialists

- **TASK-F3.3.4** · approve extended leave
  - approve extended leave [policy, eligibility, balance, jurisdiction]. Now: current balance. As-of: balance and eligibility on the leave start date. Proposed records: worker ↔ plan, dependants, leave request, balance, policy.
- **TASK-N3.3.3** · Administer intermittent medical leave with state disability coordination and retro-pay true-up
  - Administer intermittent medical leave with state disability coordination and retro-pay true-up (*Facts:* leave eligibility dates, wage-replacement rules, vesting pause policy, retro hours/rates; *Current vs PIT:* Current=active leave/return status; PIT=effective leave intervals impacting prior payroll periods, PTO accrual, and equity vesting). Proposed records: `Employee -> LeaveCase -> BenefitContinuation -> RetroAdjustment -> PayrollCorrection`.
- **HR-EMP-09a** · Leave of absence (LOA) state & return date
  - Is this worker recorded as on leave, and what return date is recorded? Earlier evidence requirement: HR LOA status flag and expected return date (excluding medical reason)

#### Equity award administration

**Equity award administration** — Person → award approval → vesting schedule → cancellation/exercise; finance books expense 

Candidate accountable role: Compensation lead

Single-task capability; further task discrimination is untested.

- **TASK-C06** · Which grant version governed vesting on the transfer date?
  - Which grant version governed vesting on the transfer date? Proposed records: Person → award approval → vesting schedule → cancellation/exercise; finance books expense

#### Workplace accommodations

**Workplace accommodations** — Restricted request → approved adjustment → effective interval and reviewer 

Candidate accountable role: HR benefits lead

Single-task capability; further task discrimination is untested.

- **TASK-C15** · Which approved adjustment is due for confidential review?
  - Which approved adjustment is due for confidential review? Proposed records: Restricted request → approved adjustment → effective interval and reviewer

### Performance, Learning and Employee Relations

**Included work:** Performance cycle, Mandatory training (shared with Security), Employee relations case (exceptional, restricted), Investigation preservation and legal holds

**Accountable roles and proposed sources:**
- Role/system: HR business partner; performance tool, learning system, restricted case file. Lifecycle: goal → review → calibrate → outcome; case open → investigate → resolve.
- Employee relations lead; Restricted case and hold register; issue hold → notify → acknowledge → release

**Adjacent ownership boundary:** Owns employment and eligibility facts. Finance owns disbursement; identity administrators own technical access changes.

#### Performance cycle

**Performance cycle** — review ↔ worker, reviewer, period, rating, goals. 

Candidate accountable role: HR business partner

- **TASK-F3.4.1** · identify overdue reviews
  - identify overdue reviews [cycle, assignments, completion status]. Now: the cycle in progress. As-of: the rating and reviewer for a past cycle, even after a manager change. Proposed records: review ↔ worker, reviewer, period, rating, goals.
- **TASK-N3.4.1** · Run semi-annual calibration and track 60-day PIP milestones
  - Run semi-annual calibration and track 60-day PIP milestones (*Facts:* peer/manager feedback, rubric rating, calibration adjustments, documented PIP criteria; *Current vs PIT:* Current=active PIP status and latest rating; PIT=historical rating trajectory under each manager as of prior review cycles). Proposed records: `Employee -> ReviewCycle -> ManagerAssessment -> CalibrationRating -> PIPPlan`.

#### Mandatory training (shared with Security)

**Mandatory training (shared with Security)** — assignment ↔ worker, course, due date, completion. 

Candidate accountable role: HR business partner

- **TASK-F3.4.2** · report non-completion of security training
  - report non-completion of security training [population, due dates, completions]. Now: currently overdue. As-of: completion status on the audit date. Proposed records: assignment ↔ worker, course, due date, completion.
- **TASK-N3.4.3** · Enforce annual policy re-attestation and escalate overdue completions to managers
  - Enforce annual policy re-attestation and escalate overdue completions to managers (*Facts:* policy version ID, due date, completion timestamp, exemption rules; *Current vs PIT:* Current=live compliance percentage across active staff; PIT=attestation status of all employees active during a specific SOC 2/regulatory audit window). Proposed records: `Employee -> PolicyVersion -> TrainingAssignment -> CompletionRecord`.

#### Employee relations case (exceptional, restricted)

**Employee relations case (exceptional, restricted)** — case ↔ parties, allegations, evidence, outcome, access list. 

Candidate accountable role: HR business partner

- **TASK-F3.4.3** · open an investigation
  - open an investigation [complaint, parties, policy, investigator without conflict]. Now: open cases. As-of: the policy and reporting lines at the time of the alleged conduct. Proposed records: case ↔ parties, allegations, evidence, outcome, access list.
- **TASK-N3.4.2** · Open privileged misconduct investigation and trigger IT/Security mailbox preservation hold
  - Open privileged misconduct investigation and trigger IT/Security mailbox preservation hold (*Facts:* complaint date, witnesses, policy violated, legal hold scope, resolution outcome; *Current vs PIT:* Current=open investigation stage and active hold list; PIT=preserved communications and org reporting relationship at the time of the alleged incident). Proposed records: `ERCase -> InvolvedParties -> InterviewNotes -> LegalHold -> DisciplinaryAction`.

#### Investigation preservation and legal holds

**Investigation preservation and legal holds** — Restricted case → hold instruction → custodian → acknowledgement and release 

Candidate accountable role: Employee relations lead

Single-task capability; further task discrimination is untested.

- **TASK-C07** · Which custodians acknowledged the hold for the case?
  - Which custodians acknowledged the hold for the case? Proposed records: Restricted case → hold instruction → custodian → acknowledgement and release
