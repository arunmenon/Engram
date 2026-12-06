# Synthetic expert review: eight-domain discovery inventory

**Basis:** inventory and rules as pasted; no files or tools used. This is synthetic review, not owner sign-off, so every domain stays `Draft / Unvalidated`.

**Denominators:** 8/8 domains and 99/99 jobs reviewed (the 99 count is correct: 13+12+13+13+12+12+12+12). Bindings validated: 0. Retrieval tested: 0.

## Cross-cutting findings

1. **Level boundary:** every domain uses "History/Audit" as capability C4. Under rule 2, "when" is a facet, and a practitioner reviews point-in-time aging with aging, not with other audits. Keep the historical jobs as separate tasks where they need different evidence, but regroup them under the capability they belong to.
2. **Hidden ordinary work:** each domain has a specialist exception or historical job where the plain current-state version is missing. The eight proposed additions below fill those.
3. **Unrecorded-evidence jobs:** `SUP-TKT-09`, `SLS-DL-08`, `INC-OPS-09` and half of `INC-OPS-05` ask about things that by definition are not in the system of record. Keep them visible, but expect `unsupported` or `clarification` at binding.
4. **Double ownership:** five seams have no single owning domain; my recommended owners are in the table below.
5. **Provenance:** no job records who supplied the claim (rule 1). Mark all 99 as "synthetic scenario" explicitly.

| Seam | Jobs | Recommended owner |
|---|---|---|
| Non-PO spend | `FIN-AP-05` / `PRC-PO-08` | AP owns detection; Procurement owns disposition |
| Split-to-evade | `FIN-AP-13` / `PRC-PO-06` | Keep both (different objects); cross-reference |
| Separation of duties | `SEC-ACC-05` / `SWD-REL-06` | Security owns entitlement combinations; Software Delivery owns per-change evidence |
| Change correlation | `INC-OPS-02` / `SWD-REL-08`, `-10` | Software Delivery owns change evidence; Incident Ops consumes |
| Commitment slip | `SLS-DL-07` / `SWD-REL-02`, `-11` | Sales owns the commitment; Software Delivery owns delivery status |

## Per-domain decisions

### 1. `FIN-AP` — accept with corrections
- **Split `FIN-AP-12`:** it combines point-in-time aging, disbursement approver audit and post-close changes, which are three evidence sets.
- **Split `FIN-AP-13`:** missing authority is a policy check per payment; split-payment is pattern detection across payments.
- **Handoffs:** the `FIN-AP-02` tag "→ HR/Finance" is vague; it should name cost-center validity (`HR-EMP-02`). `FIN-AP-10` has no confirmed owner (vendor master), so hold it as a handoff candidate until the owner question is answered.
- **Coverage:** the remit says "AP aging" and "approval verification", but only historical aging exists and there is no pending-approval view.
- **Missing: `FIN-AP-14` — Current open payables & aging view** `[alt-start: vendor, due-date bucket, cost center]`
  - Example: *"What do we owe vendor X today, which invoices are open, and which are past due?"*
  - Excludes: as-of-date reconstruction (`FIN-AP-12`), payment-batch selection (`FIN-AP-07`), cash forecasting (Treasury), card and T&E charges pending the ambiguity ruling.

### 2. `PRC-PO` — revise before binding
- **Split `PRC-PO-02`:** the required-approver matrix is policy; "is each approver still active" is HR state. Per the rules' own example, current status does not prove historical eligibility.
- **Split `PRC-PO-11`:** approvers, contract versions and unit rates are three evidence sets, and contract versions are probably Legal-owned.
- **Scope:** `PRC-PO-12` (duplicate tool) needs a vendor/capability catalogue that the remit does not include, so mark it unjustified pending the owner. `PRC-PO-09` operates on contracts, not POs; keep it, but its owner is unresolved.
- **Coverage:** `PRC-PO-01` covers requisitions only. Extend it to issued-PO state as a route variant, not a new job.
- **Missing: `PRC-PO-13` — Single PO approval provenance** `[alt-start: PO ID, approval ID]`
  - Example: *"Who approved PO-42, when, and at what approved amount?"*
  - Excludes: who should approve (`PRC-PO-02`), amendment re-approval (`PRC-PO-05`), vendor-wide multi-period audit (`PRC-PO-11`), any claim about the approver's eligibility at the time.

### 3. `HR-EMP` — accept with corrections
- **Split `HR-EMP-02`:** the reporting tree is HR evidence; budget authority for a cost center is probably Finance-owned.
- **Split `HR-EMP-09`:** leave state is HR; the approval delegate lives in approval systems. Medical leave reason is forbidden evidence.
- **Trim `HR-EMP-12`:** "what downstream systems lagged" is not HR evidence. Keep the late-entry audit and hand the rest off.
- **Restricted fields:** `HR-EMP-06` (involuntary urgency) and `HR-EMP-10` (work authorization) need explicit forbidden-evidence notes before binding.
- **Missing: `HR-EMP-14` — Current headcount & roster by org dimension** `[alt-start: department, legal entity, location, worker type]`
  - Example: *"How many active workers are in Engineering today, by legal entity and worker type, and who are they?"*
  - Excludes: compensation, open requisitions and hiring plan (Talent Acquisition, FP&A), as-of-date rosters (`HR-EMP-11`), a single manager's reporting tree (`HR-EMP-02`).

### 4. `SEC-ACC` — accept with corrections
- **Coverage:** the lifecycle begins at `Requested` and the remit names intake, yet all 13 jobs are post-grant.
- **Split `SEC-ACC-11`:** overdue campaigns and "were revoke decisions executed" need different evidence.
- **Split `SEC-ACC-09`:** ownerless, dormant and unrotated accounts are three populations with different proofs.
- **Split `SEC-ACC-04`:** elevation use and expiry are Security evidence; "ties to a valid incident" needs Incident Ops records.
- **Dependency:** `SEC-ACC-13` cannot be computed without HR termination timestamps, so state that explicitly.
- **Missing: `SEC-ACC-14` — Pending access request status** `[alt-start: requester, request ID, target system]`
  - Example: *"Where is my request for read access to the prod analytics DB, and whose approval is it waiting on?"*
  - Excludes: provenance of already-granted access (`SEC-ACC-03`), standard helpdesk SaaS requests pending the IT/IAM boundary ruling, emergency elevation (`SEC-ACC-04`).

### 5. `SUP-TKT` — accept with corrections
- **Coverage:** the remit lists troubleshooting, but no job supports it.
- **Split `SUP-TKT-06`:** ticket-to-incident linkage and "has each customer received the update" are separate proofs.
- **Handoffs:** the release target in `SUP-TKT-04` is Software Delivery evidence. `SUP-TKT-02` depends on contractual SLA terms whose source is unowned (Sales/Legal).
- **Merge candidate:** `SUP-TKT-07` and `SLS-DL-09` overlap. Support should own the escalation list and Sales the renewal judgement.
- **Missing: `SUP-TKT-13` — Known-issue & prior-resolution match** `[alt-start: error text, product area, ticket ID]`
  - Example: *"Has this SSO login error been reported before, and what resolved it last time?"*
  - Excludes: live multi-customer incident detection (`SUP-TKT-05`), quarterly defect trends (`SUP-TKT-12`), knowledge-base authoring, engineering root cause.

### 6. `INC-OPS` — revise before binding
- **Rewrite `INC-OPS-04`:** "should we roll back" is a decision, not a retrievable job. Reframe it as "what mitigation options exist and what was done", and move break-glass authorization to `SEC-ACC-04`.
- **Split `INC-OPS-06`:** uptime SLA exposure (contract terms, owner unresolved) and status-update cadence are different jobs.
- **Split `INC-OPS-05`:** unacknowledged alerts are recorded; undeclared outages need telemetry outside incident records.
- **Dependency:** `INC-OPS-12` needs a recorded cause classification; without one it is unsupported.
- **Missing: `INC-OPS-13` — On-call & service-owner lookup** `[alt-start: service, team, alert]`
  - Example: *"Who is on call for the billing API right now, and who is the escalation contact?"*
  - Excludes: who was actually paged during an incident (`INC-OPS-03`, `-10`), corporate IT on-call, HR reporting lines, historical rota audits.

### 7. `SLS-DL` — accept with corrections
- **Split `SLS-DL-09`:** promise fulfilment is Sales/Software Delivery evidence; outages are Incident Ops; escalations are Support. It is three jobs joined by a renewal date.
- **Split `SLS-DL-12`:** win/loss reasons and missed-commitment churn are different datasets.
- **Scope:** the "contractual or verbal" facet in `SLS-DL-04` needs the commitment-threshold ruling before any binding.
- **Ownership gap:** the countersigned contract terms have no owning job. Support and Incident Ops both need them, and the owner should decide whether they sit here or in Legal/Finance AR.
- **Missing: `SLS-DL-13` — Upcoming renewal pipeline** `[alt-start: quarter, AE, account, ARR tier]`
  - Example: *"Which customer renewals are due in the next 90 days, at what ARR, and who owns each?"*
  - Excludes: per-account promise and trust check (`SLS-DL-09`), vendor-side renewals (`PRC-PO-09`), invoicing and collections (Finance AR), churn prediction.

### 8. `SWD-REL` — accept with corrections
- **Coverage:** C2 has only two jobs. Routine deployment history exists only via exceptions: `SWD-REL-08` covers changes outside a release and `SWD-REL-10` covers point-in-time state.
- **Split `SWD-REL-05`:** release contents, gate status and "who needs briefing" are three things; the briefing part is a handoff.
- **Split `SWD-REL-12`:** rework/rollback trend and lead-time bottlenecks need different evidence.
- **Keep `SWD-REL-01` as one job:** but return implemented, deployed and enabled as separate facts, since the "shipped" definition is unresolved.
- **Missing: `SWD-REL-13` — Standard deployment history by service** `[alt-start: service, release tag, date range]`
  - Example: *"What was deployed to the checkout service in the last 7 days, in which release, and who deployed it?"*
  - Excludes: flag, config and migration changes outside a release (`SWD-REL-08`), full state reconstruction on a date (`SWD-REL-10`), incident causation judgement (`INC-OPS-02`), pre-release candidate contents (`SWD-REL-05`).

## Net effect

- **Additions:** 8 proposed jobs (`-13`/`-14` IDs above), giving 107 candidates.
- **Splits:** 19 recommended. They will raise the distinct-job count; use suffixed IDs (e.g. `FIN-AP-12a/b/c`) so the original 99 stay traceable.
- **Unjustified scope:** 1 (`PRC-PO-12`).
- **Rewrite:** 1 (`INC-OPS-04`).
- **Not counted as jobs:** alt-start variants, which stay as route variants.
