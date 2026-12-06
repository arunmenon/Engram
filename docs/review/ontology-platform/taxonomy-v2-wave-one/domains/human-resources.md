# Human Resources

**Candidate business owner:** Human Resources

**Proposed ontology families:** Talent, workforce records, rewards and employee relations

Owns employment and eligibility facts. Finance owns disbursement; identity administrators own technical access changes.

Proposed records and relationships. Tenant-pack verification belongs to Wave 2.

**Owner:** Chief People Officer. **Adjacent families:** Finance (payroll cost, headcount plan), Security (access lifecycle), Procurement (contractors, benefit vendors), Legal (employment law), all managers.
**Owner:** VP of People / Chief People Officer | **Adjacent Families:** Finance, Security, Procurement, All Functional Leaders

## Talent Acquisition

### Requisition management

*Role/system:* recruiter and hiring manager; applicant tracking system. *Lifecycle:* requisition → sourcing → interview → offer → accept → hire or close.

**Proposed records and links** — requisition ↔ position, budget line, hiring manager, level, location.

- **F3.1.1** · open a backfill. [F3.1.1](../discovery/fable.md#L96)
  - [departing employee, position, budget confirmation]. Now: open requisitions. As-of: approved headcount at plan date.
- **N3.1.1** · Open approved requisition and move candidates through structured interview stages. [N3.1.1](../discovery/neon.md#L72)
  - (*Facts:* budget req ID, level/band, target start date, interview rubric scores, diversity funnel metrics; *Current vs PIT:* Current=live open req count and candidate pipeline stage; PIT=historical time-to-fill and approved headcount plan snapshot as of quarter start).
  - Additional proposed evidence: `HeadcountPlan -> JobRequisition -> Candidate -> InterviewScorecard -> HiringManager`.

### Candidate pipeline

*Role/system:* recruiter and hiring manager; applicant tracking system. *Lifecycle:* requisition → sourcing → interview → offer → accept → hire or close.

**Proposed records and links** — candidate ↔ application, stage, interviewer feedback, requisition.

- **F3.1.2** · summarise feedback for a hiring decision. [F3.1.2](../discovery/fable.md#L97)
  - [scorecards, role criteria, interviewers]. Now: the current stage. As-of: the stage history, used for time-to-hire and fairness review.

### Offer management

*Role/system:* recruiter and hiring manager; applicant tracking system. *Lifecycle:* requisition → sourcing → interview → offer → accept → hire or close.

**Proposed records and links** — offer ↔ candidate, level, band, approver, start date.

- **F3.1.3** · approve an above-band offer. [F3.1.3](../discovery/fable.md#L98)
  - [band, proposed pay, justification, approver]. Now: the current band. As-of: the band in effect when the offer was made.
- **N3.1.2** · Assemble offer package, secure comp/board equity approval, and clear background check. [N3.1.2](../discovery/neon.md#L73)
  - (*Facts:* geo-adjusted salary band, target equity units, start date, screening adjudication status; *Current vs PIT:* Current=signed offer status and pending board consent; PIT=comp band version and 409A strike price applicable on offer/grant approval date).
  - Additional proposed evidence: `Candidate -> OfferLetter -> CompBand -> EquityGrantRequest -> BackgroundCheck`.
- **HR-EMP-07** · A pre-hire's start date moved or offer was rescinded after provisioning kicked off—has HR updated the record to halt/reverse downstream actions? (preserved legacy wording).
  - Required evidence: Absent in hr and security: hr.employment.recorded overwrites hr:Employee(employment_status,effective_on) in place with no pre-hire/rescinded/no-show lifecycle, start-date revision history, or downstream halt/reversal event.

## Employee Records and Lifecycle

### Onboarding (shared with Security and IT)

*Role/system:* HR operations; HR information system (authoritative for worker identity). *Lifecycle:* pre-hire → onboard → active → change → leave → terminate → rehire.

**Proposed records and links** — worker ↔ position, manager, start date, equipment, access bundle.

- **F3.2.1** · trigger day-one provisioning. [F3.2.1](../discovery/fable.md#L103)
  - [start date, role, location, manager]. Now: pending onboarding tasks. As-of: what access was requested at hire.
  - Same job, additional example: Trigger HRIS-to-IT/Security provisioning workflow and verify work authorization. [N3.2.1](../discovery/neon.md#L79)
  - (*Facts:* legal name, work location, department/role template, manager, verified I-9 date; *Current vs PIT:* Current=active onboarding completion state; PIT=effective hire date and initial role/location assignment for tenure and compliance audits).
  - Additional proposed evidence: `Employee -> StartDate -> I9/TaxForms -> EquipmentOrder -> IdPAccount`.
- **HR-EMP-04** · Which pre-hires start in the next 14 days, and are role, manager, entity, and start date finalized for provisioning? (preserved legacy wording).
  - Required evidence: Absent in hr and security: hr.employment.recorded only projects hr:Employee(employee_id,employment_status,effective_on) with no pre-hire state, role, manager, legal entity, readiness flags, or date-window query; security only projects AccessGrant->GRANTED_TO->hr:Employee.
- **HR-EMP-10** · Which active workers are missing work authorization, signed IP/confidentiality agreements, or mandatory onboarding records? (preserved legacy wording).
  - Required evidence: Absent in hr and all packs: hr.employment.recorded only projects hr:Employee(employee_id,employment_status,effective_on) with no work authorization, IP/confidentiality agreement, onboarding document types/events, or completeness query plugin.

### Job and organisation change

*Role/system:* HR operations; HR information system (authoritative for worker identity). *Lifecycle:* pre-hire → onboard → active → change → leave → terminate → rehire.

**Proposed records and links** — worker ↔ position, manager, department, effective-dated job record.

- **F3.2.2** · process a transfer. [F3.2.2](../discovery/fable.md#L104)
  - [new position, effective date, approvals, access implications]. Now: the current manager and department. As-of: the manager on a past date, needed for approval audits and review history.
- **N3.2.2** · Process promotion/transfer or reconstruct reporting tree for a past audit/commission dispute. [N3.2.2](../discovery/neon.md#L80)
  - (*Facts:* effective date, old/new title, grade, manager ID, cost center; *Current vs PIT:* Current=live org chart and active manager; PIT=exact manager, title, and cost center effective on any past date `T`).
  - Additional proposed evidence: `Employee -> JobHistory -> ManagerRelationship -> Department -> CostCenter`.
- **HR-EMP-02a** · Who does this employee currently report to? (preserved legacy wording).
  - Required evidence: Current HR manager-to-direct/indirect report hierarchy
- **HR-EMP-03** · Which active workers have a departed, on-leave, or missing manager or invalid cost center? (preserved legacy wording).
  - Required evidence: Absent in hr: hr.employment.recorded only upserts hr:Employee(employee_id,employment_status,effective_on); no manager relationship, cost-center field/catalog, status enum, or exception/completeness query plugin exists.
- **HR-EMP-05** · Who changed department, role, or worker type recently so access and cost allocations can be updated? (preserved legacy wording).
  - Required evidence: Absent across hr, security, finance: hr.employment.recorded only upserts hr:Employee(employee_id,employment_status,effective_on) with no department, role, worker type, or transfer event; finance has no employee cost-allocation schema.
- **HR-EMP-11** · Who was employed in team X and reporting to manager Y on date D (e.g., during an audit or incident window)? (preserved legacy wording).
  - Required evidence: Absent in hr: hr.employment.recorded upserts hr:Employee(employee_id,employment_status,effective_on) in place with no team membership, no manager reporting edge, no valid_from/valid_to history, and no point-in-time query.
- **HR-EMP-12** · Which HR changes were entered after their effective dates? (preserved legacy wording).
  - Required evidence: Absent across hr and downstream packs: hr.employment.recorded only projects hr:Employee(employee_id,employment_status,effective_on) via overwriting upsert without projecting entry/recorded timestamp, without transfer events, and without a drift or downstream-lag audit query.
- **HR-EMP-14** · How many active workers are in Engineering today, by legal entity and worker type, and who are they? (preserved legacy wording).
  - Required evidence: active worker records department, legal entity, and location attributes worker type classification (contractor system of record unresolved)
- **HR-EMP-15** · What employment status is recorded for this employee and what effective date accompanies it? (preserved legacy wording).
  - Required evidence: The scoped employee record, employment_status and effective_on with the source event.
- **PRC-PO-02b** · Is the named approver still employed, and do they currently hold the required role? (preserved legacy wording).
  - Required evidence: Current HR employment and role status for listed approvers

### Offboarding (shared with Security, Finance, IT)

*Role/system:* HR operations; HR information system (authoritative for worker identity). *Lifecycle:* pre-hire → onboard → active → change → leave → terminate → rehire.

**Proposed records and links** — worker ↔ termination date, reason, assets, access, final pay items.

- **F3.2.3** · run an involuntary termination. [F3.2.3](../discovery/fable.md#L105)
  - [effective time, access cut-off timing, asset list, final pay rules]. Now: open offboarding tasks. As-of: employment status at the exact time of an event under investigation.
  - Same job, additional example: Coordinate involuntary termination, statutory final paycheck, and immediate session kill. [N3.2.3](../discovery/neon.md#L81)
  - (*Facts:* jurisdiction final-pay deadline, accrued PTO, severance release window, exact termination timestamp; *Current vs PIT:* Current=terminated/alumni status with zero active sessions; PIT=employment active window and exact minute access was revoked vs termination notice).
  - Additional proposed evidence: `Employee -> SeparationCase -> FinalPayCalc -> SeveranceAgreement -> SecurityRevocationTicket`.
- **HR-EMP-06** · When should access end for this worker, and which authorized source confirms the cutoff? (preserved legacy wording).
  - Required evidence: Partial only: hr.employment.recorded projects hr:Employee(employee_id,employment_status,effective_on), and security projects AccessGrant(grant_id,resource,granted_on,revoked_on)->GRANTED_TO->hr:Employee via security.accessgrant.recorded and security.granted_to.recorded; exact timestamp/timezone and involuntary urgency are absent.

### Contractor and contingent workers (shared with Procurement)

*Role/system:* HR operations; HR information system (authoritative for worker identity). *Lifecycle:* pre-hire → onboard → active → change → leave → terminate → rehire.

**Proposed records and links** — contractor ↔ vendor, sponsor, statement of work, end date, access.

- **F3.2.4** · extend a contractor. [F3.2.4](../discovery/fable.md#L106)
  - [sponsor approval, contract amendment, new end date]. Now: active contractors. As-of: who sponsored the contractor at a given time.
- **N3.1.3** · Classify and extend or convert long-tenured contractor. [N3.1.3](../discovery/neon.md#L74)
  - (*Facts:* jurisdiction classification test, tenure length, SOW end date, scope of direction; *Current vs PIT:* Current=active contractor tenure and PO end date; PIT=worker classification status during prior engagement periods for tax/audit defense).
  - Additional proposed evidence: `Contractor -> StaffingAgency/EOR -> SOW/PO -> WorkerClassificationAssessment -> Manager`.
- **HR-EMP-01** · What worker classification is recorded for this employee? (preserved legacy wording).
  - Required evidence: An authoritative classification for the exact employee and effective date.
- **HR-EMP-08** · Which contractors or agency workers hit their contract end date this month without a recorded extension? (preserved legacy wording).
  - Required evidence: Absent across hr, procure, security: hr only projects hr:Employee(employee_id,employment_status,effective_on); procure only projects PurchaseOrder(po_id,supplier,issued_on) and Approval->APPROVED_BY->hr:Employee; no contractor type, contract end date, or extension exists.
- **HR-EMP-13** · Is this incoming FTE a former employee or converted contractor, and are prior and current records cleanly linked? (preserved legacy wording).
  - Required evidence: Absent in hr: hr:Employee only has key employee_id and properties employment_status and effective_on; hr does not declare worker type, rehire/conversion events, person-identity matching fields, or extends_core_edges SAME_AS for Employee.

## Compensation, Payroll and Benefits

### Payroll processing (shared with Finance)

*Role/system:* compensation and payroll specialists; payroll system and benefits provider. *Lifecycle:* plan → change → calculate → approve → pay → correct.

**Proposed records and links** — pay run ↔ worker, salary, deductions, time off, tax jurisdiction.

- **F3.3.1** · validate a pay run. [F3.3.1](../discovery/fable.md#L111)
  - [changes since last run, new hires, leavers, variances]. Now: the current salary. As-of: the salary effective during the pay period.
- **N3.3.1** · Audit payroll variance report and release biweekly/monthly payroll funding. [N3.3.1](../discovery/neon.md#L86)
  - (*Facts:* base rate, variable pay inputs, tax withholdings, benefit deductions, funding total; *Current vs PIT:* Current=current salary and withholding elections; PIT=exact gross-to-net register and tax jurisdiction rules in effect for a specific historical pay period).
  - Additional proposed evidence: `Employee -> PayGroup -> TimeOff/CommissionInput -> PayrollRun -> TaxFiling`.

### Compensation review cycle

*Role/system:* compensation and payroll specialists; payroll system and benefits provider. *Lifecycle:* plan → change → calculate → approve → pay → correct.

**Proposed records and links** — proposal ↔ worker, band, rating, budget pool, approver.

- **F3.3.2** · check a manager's proposals against the pool. [F3.3.2](../discovery/fable.md#L112)
  - [pool, proposals, eligibility]. Now: draft proposals. As-of: compensation before and after the cycle's effective date.
- **N3.3.2** · Execute annual merit/promo cycle and run gender/level pay-equity regression. [N3.3.2](../discovery/neon.md#L87)
  - (*Facts:* compa-ratio, performance rating, budget pool, equity vest cliff/schedule; *Current vs PIT:* Current=active total target comp and vested share count; PIT=historical comp snapshot prior to cycle adjustment and vesting status as of termination or liquidity date).
  - Additional proposed evidence: `Employee -> CompReview -> SalaryHistory -> EquityGrant -> VestingEvent`.

### Retroactive pay correction (exceptional)

*Role/system:* compensation and payroll specialists; payroll system and benefits provider. *Lifecycle:* plan → change → calculate → approve → pay → correct.

**Proposed records and links** — correction ↔ original pay run, effective date, reason.

- **F3.3.3** · compute back pay for a late-entered raise. [F3.3.3](../discovery/fable.md#L113)
  - [effective date, old and new rate, affected periods]. Now: the corrected record. As-of: what was actually paid in each past period.

### Benefits and leave

*Role/system:* compensation and payroll specialists; payroll system and benefits provider. *Lifecycle:* plan → change → calculate → approve → pay → correct.

**Proposed records and links** — worker ↔ plan, dependants, leave request, balance, policy.

- **F3.3.4** · approve extended leave. [F3.3.4](../discovery/fable.md#L114)
  - [policy, eligibility, balance, jurisdiction]. Now: current balance. As-of: balance and eligibility on the leave start date.
- **N3.3.3** · Administer intermittent medical leave with state disability coordination and retro-pay true-up. [N3.3.3](../discovery/neon.md#L88)
  - (*Facts:* leave eligibility dates, wage-replacement rules, vesting pause policy, retro hours/rates; *Current vs PIT:* Current=active leave/return status; PIT=effective leave intervals impacting prior payroll periods, PTO accrual, and equity vesting).
  - Additional proposed evidence: `Employee -> LeaveCase -> BenefitContinuation -> RetroAdjustment -> PayrollCorrection`.
- **HR-EMP-09a** · Is this worker recorded as on leave, and what return date is recorded? (preserved legacy wording).
  - Required evidence: HR LOA status flag and expected return date (excluding medical reason)

## Performance, Learning and Employee Relations

### Performance cycle

*Role/system:* HR business partner; performance tool, learning system, restricted case file. *Lifecycle:* goal → review → calibrate → outcome; case open → investigate → resolve.

**Proposed records and links** — review ↔ worker, reviewer, period, rating, goals.

- **F3.4.1** · identify overdue reviews. [F3.4.1](../discovery/fable.md#L119)
  - [cycle, assignments, completion status]. Now: the cycle in progress. As-of: the rating and reviewer for a past cycle, even after a manager change.
- **N3.4.1** · Run semi-annual calibration and track 60-day PIP milestones. [N3.4.1](../discovery/neon.md#L93)
  - (*Facts:* peer/manager feedback, rubric rating, calibration adjustments, documented PIP criteria; *Current vs PIT:* Current=active PIP status and latest rating; PIT=historical rating trajectory under each manager as of prior review cycles).
  - Additional proposed evidence: `Employee -> ReviewCycle -> ManagerAssessment -> CalibrationRating -> PIPPlan`.

### Mandatory training (shared with Security)

*Role/system:* HR business partner; performance tool, learning system, restricted case file. *Lifecycle:* goal → review → calibrate → outcome; case open → investigate → resolve.

**Proposed records and links** — assignment ↔ worker, course, due date, completion.

- **F3.4.2** · report non-completion of security training. [F3.4.2](../discovery/fable.md#L120)
  - [population, due dates, completions]. Now: currently overdue. As-of: completion status on the audit date.
- **N3.4.3** · Enforce annual policy re-attestation and escalate overdue completions to managers. [N3.4.3](../discovery/neon.md#L95)
  - (*Facts:* policy version ID, due date, completion timestamp, exemption rules; *Current vs PIT:* Current=live compliance percentage across active staff; PIT=attestation status of all employees active during a specific SOC 2/regulatory audit window).
  - Additional proposed evidence: `Employee -> PolicyVersion -> TrainingAssignment -> CompletionRecord`.

### Employee relations case (exceptional, restricted)

*Role/system:* HR business partner; performance tool, learning system, restricted case file. *Lifecycle:* goal → review → calibrate → outcome; case open → investigate → resolve.

**Proposed records and links** — case ↔ parties, allegations, evidence, outcome, access list.

- **F3.4.3** · open an investigation. [F3.4.3](../discovery/fable.md#L121)
  - [complaint, parties, policy, investigator without conflict]. Now: open cases. As-of: the policy and reporting lines at the time of the alleged conduct.
  - Same job, additional example: Open privileged misconduct investigation and trigger IT/Security mailbox preservation hold. [N3.4.2](../discovery/neon.md#L94)
  - (*Facts:* complaint date, witnesses, policy violated, legal hold scope, resolution outcome; *Current vs PIT:* Current=open investigation stage and active hold list; PIT=preserved communications and org reporting relationship at the time of the alleged incident).
  - Additional proposed evidence: `ERCase -> InvolvedParties -> InterviewNotes -> LegalHold -> DisciplinaryAction`.

