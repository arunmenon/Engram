# Wave 1 end-of-wave review: block, narrowly

**Verdict: block.** No domain is missing and the business coverage is broadly sound, but four contract exit conditions fail on the evidence supplied. All four are mechanical fixes that need no new discovery, so round two only has to verify B1–B4.

**Disclosure and limits.** Fable wrote one of the two source inventories, and the reconciled tree adopts that inventory's structure almost wholesale: all 33 sub-domain names and 110 of 122 capabilities. I cannot neutrally clear that choice; it needs a recorded rationale or an owner decision.

I worked without tools, from the supplied summaries and `build_views.py`. I did not see:
- the rendered domain views;
- `brief.txt`, so hashes and withholding are unverified;
- the two domain-intro sections;
- the `source_system` values;
- the legacy `required_evidence`.

Counts are hand-derived: 194 items (110 F, 84 N), 132 legacy IDs, 122 capabilities, 33 sub-domains and 304 candidate jobs.

## Blocking findings

| # | Finding | Evidence | Correction and proof |
|---|---|---|---|
| B1 | The L2 mapping is missing, and L1 is two unreconciled author intros pasted verbatim. | The script emits only the sub-domain heading; sources appear only at L3. | Add reconciled L1 and L2 records (owner, sources, in/out boundary, adjacent domains) and render them. Proof: eight regenerated views. |
| B2 | The reconciliation ledger is one-sided and partly lives in code. | <ul><li>Only N items have rows (the assert enforces it); the 110 F items have none.</li><li>Neon's 28 sub-domains have no disposition.</li><li>The 16 merges and 6 legacy aliases are literals in the script.</li><li>The ledger says "compare separately" for the same 16 rows the script merges.</li><li>72 rows carry identical boilerplate with no reason.</li></ul> | Build one ledger with a row per item and per source sub-domain, a disposition and a reason, and have the script read it. Proof: an assert that every ID appears exactly once, plus a new hash. |
| B3 | No task carries a business owner, which the contract requires. | The item schema has no owner field; "(shared with …)" names participants, not the accountable owner. | Add a candidate owner per capability, inherited by tasks, and state it explicitly for the 8 legacy tasks placed outside their home domain. |
| B4 | Parts of compound Neon capabilities vanish without a decision. | <ul><li>Statutory tax filing (N1.3.3).</li><li>Workforce capacity and agent QA (N5.3.2).</li><li>Disaster-recovery drills, folded into live failover (N6.3.3).</li><li>Security-side vendor review (N4.4.3).</li><li>Legal hold (N3.4.2).</li><li>Endpoint and device management (N4.1.3).</li><li>Equity administration (N3.1.2, N3.3.2, N1.4.2).</li></ul> | Give each an add, defer or exclude decision with a reason. |

## Scorecard by domain

| Domain | L1/L2 coverage | L3 capability | Ontology and L4 | Reconciliation | Owner question |
|---|---|---|---|---|---|
| Finance | Needs correction: tax filing has no branch. | Needs correction: F1.3.1 "Invoice matching" holds 9 jobs including payables aging, and cash application is buried in dunning (F1.2.3). | Needs correction: the F1.2.3 records lack remittance, bank transaction and unapplied amount. | Needs correction: FIN-AP-02 (bill coding) sits under journal posting; move it to F1.3.1. | Open: also ask who owns refund liability and stock-compensation expense. |
| Procurement | Pass. | Needs correction: F2.1.1 "intake" holds 9 jobs, including authority audits and split-requisition detection. | Needs correction: there is no delegation record (delegator, limit, scope, dates). | Needs correction: PRC-PO-12 fits sourcing better than licence tracking. | Open: who owns contract-signing authority, as distinct from purchase-order approval. |
| Human Resources | Needs correction: equity and accommodations are unplaced. | Needs correction: F3.2.2 holds 10 jobs, and nothing covers worker identity and service continuity. | Needs correction: F3.2.4 cannot express one person across several employment intervals. | Needs correction: HR-EMP-01 is misplaced under contractors, and the N3.4.2 merge fails the script's own same-evidence rule. | Open: add which prior service counts toward eligibility. |
| Security | Needs correction: endpoint is missing, and all 18 legacy IDs fall in one sub-domain, so the others are thin. | Needs correction: F4.1.2 holds 9 jobs, and service-account and credential lifecycle (SEC-ACC-09a–c) needs its own capability. | Pass, with the gap that evidence visibility is not modelled. | Needs correction: SEC-ACC-12 belongs under F4.1.1, and N4.1.1's provisioning half is lost under emergency access. | Open. |
| Customer Support | Needs correction: workforce and QA are missing, and customer success has no home. | Needs correction: SUP-TKT-12 sits under F5.1.3 while the identical trend job N5.2.3 became a new capability. | Pass for service terms (F5.2.1 plus F5.2.2). | Needs correction: move SUP-TKT-12 to N5.2.3. | Open: add who owns redaction (N5.3.3) with Security. |
| Incident Operations | Pass. | Needs correction: N6.1.1's live error-budget job sits under a capability labelled "historical", and drills are not the same outcome as failover. | Needs correction: F6.3.1 has no recipient, delivery receipt or supersedes link. | Needs correction: INC-OPS-01 (who is commander) sits under impact assessment, and INC-OPS-10 (timeline) belongs under F6.4.1. | Open. |
| Sales | Needs correction: no onboarding or customer-success branch, recorded only as "shared with". | Pass. | Needs correction: F7.4.1 has no commitment record, which is split across F7.3.4, F8.1.1 and N7.2.2. | Needs correction: SLS-DL-07 fits renewal risk (F7.4.1), not churn. | Open. |
| Software Delivery | Pass. | Pass; note that N8.2.1 spans F8.2.1 and F8.2.2. | Needs correction: there is no approval-to-artefact link and no release record, though SWD-REL-13 asks "in which release". | Pass. | Open. |

## Verdict per check

| Check | Verdict |
|---|---|
| Independent discovery | Pass on the stated procedure, unverified by me. The challenge prompts echo legacy items, so they are not independent owner examples. |
| L1 and L2 coverage | Needs correction (B1, B4). |
| L3 capability coverage | Needs correction: four overloaded capabilities and five missing ones. |
| Proposed ontology at every level | Needs correction (B1 and the traces below). Nothing is labelled verified, which passes. |
| Reconciliation | Needs correction (B2). All 132 legacy IDs are placed, but their fit to the host capability's records was not checked. |
| Handoff | Needs correction (B3). The owner sheet is properly marked pending. |

## Representative traces

| Domain | Question | Path | Result |
|---|---|---|---|
| Finance | Which customer receipts remain unapplied? | Order-to-Cash › F1.2.3 › N1.1.2 | Expressible only through Neon's "additional evidence" line; split out cash application before the Wave 2 walkthrough. |
| Procurement | Who held delegated signing authority on the amendment date? | Intake › F2.1.1 › PRC-PO-14 | Not expressible: no delegation record and no link to the amendments in F2.3.1. |
| Human Resources | Contractor returns as employee: which intervals and eligibility survive? | F3.2.4 › HR-EMP-13 | The cited HR-EMP-09a is a leave lookup; eligibility belongs to F3.3.4 and identity continuity is unmodelled. |
| Security (cross-domain) | Which privileged access outlived a leaver? | HR F3.2.3 termination time → Security F4.1.3 › SEC-ACC-07/13, grants from F4.1.1 | Expressible; who may see the evidence is a Wave 2 policy check. |
| Customer Support | Which contract version and hours applied? | F5.2.1 › SUP-TKT-14, hours from F5.2.2 | Expressible; open owner question on amendments. |
| Incident Operations | Who received the correction notice? | F6.3.1 › SUP-TKT-06b | Publication is expressible; receipt and correction lineage are not. |
| Sales | Which renewal commitment depended on a slipped release? | F7.4.1 › SLS-DL-09a → F8.1.1 › SWD-REL-02 | Needs a commitment ↔ contract ↔ work item ↔ release link. |
| Software Delivery | After a rollback, what did each test and approval cover? | F8.3.3, F8.3.1, F8.3.2 › SWD-REL-05b/09/10 | Tests bind to artefacts in F8.2.2; approvals bind to nothing. |

## Non-blocking corrections

1. **New capabilities.** Add approval authority and delegation, cash application, payables ledger and aging, service-account and credential lifecycle, and worker identity and service continuity. Split F2.1.1, F4.1.2, F1.3.1 and F3.2.2 accordingly.
2. **Concept glossary.** Qualify the homonyms across both notations before binding: contract (vendor or customer), account (ledger, customer or user), case (support, security or employee relations), incident and alert (operations or security). Also strip tool names such as Jira and GitHub from Neon's chains.
3. **Duplicate-job rule.** Six F tasks were aliased to legacy IDs with no stated rule, while equally close pairs stay separate (F6.1.2 and INC-OPS-13, F2.4.2 and PRC-PO-07, F5.2.1 and SUP-TKT-14, N3.2.2 and HR-EMP-11). Duplicate tasks will blur L4 labels and bias the L3-versus-L4 comparison.
4. **Permanent IDs.** Source IDs currently double as capability and task IDs; mint separate permanent ones and keep the source IDs as provenance.
5. **L4 thinness.** Each author gave exactly one task per capability, so depth comes from the legacy set, which is concentrated in a few areas. Flag single-task capabilities so Wave 5 does not count them as L4 evidence.
6. **Challenge dispositions.** Re-cite the Incident Operations ordinary challenge to INC-OPS-01 after moving it to F6.2.2, and the HR exception to F3.3.4.

## Handoff

**For business owners:** the eight pending boundary questions, plus the added ones on signing authority, prior-service eligibility, refund liability, redaction, the customer-success home and equity.

**For Wave 2:** every proposed record and link above, visibility of leaver evidence, and delivery receipts. No proposed link earns pack or runtime credit from this review.

Wave 2 preparation that does not depend on B1–B4 can proceed.
