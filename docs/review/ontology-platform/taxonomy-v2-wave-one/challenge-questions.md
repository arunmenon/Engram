# Coverage challenges recorded before reading either inventory

These synthetic prompts challenge the scope of each tree. They are discovery checks, outside the retrieval holdout. An accepted outcome is a precise branch, an acknowledged cross-owner dependency, or an explicit gap with an owner.

| Domain | Ordinary question | Exception, historical question or handoff |
|---|---|---|
| Finance | Which customer receipts remain unapplied? | A refund crossed month-end. Which liabilities and accounting period were affected? |
| Procurement | Which offers meet the sourcing criteria? | Who held delegated signing authority on the amendment date? |
| Human Resources | Where is the candidate in the hiring process? | When a former contractor returns as an employee, which employment intervals and benefit eligibility survive? |
| Security | Which critical vulnerabilities remain open? | Which privileged access was still effective after a worker left, and who could see the evidence? |
| Customer Support | Which customers are waiting for a first response? | A missed response target is disputed. Which contract version and service hours applied on that date? |
| Incident Operations | Who is coordinating the active incident? | Which customers received a correction after the original outage notice? |
| Sales | Which opportunities are at risk this quarter? | Which specific renewal commitment depended on an engineering release that later slipped? |
| Software Delivery | Which change implements this requirement? | A deployment was rolled back. Which exact artifact and environment did each test and approval cover? |

## Codex dispositions for the predeclared challenges

| Domain | Ordinary coverage | Exception or handoff coverage |
|---|---|---|
| Finance | C01 and N1.1.2 cover reconciling receipts; explicitly identify unapplied amount and avoid vendor-invoice evidence. | F1.2.4 + F1.1.4 cover credit decisions and closed-period adjustments. Refund liability and accounting date require separate facts. |
| Procurement | F2.1.2 + N2.1.2 compare supplier bids and waivers. | PRC-PO-14 covers authority on a date. Contract amendment scope and validity of delegation require owner confirmation. |
| HR | F3.1.2 covers candidate pipeline. | C05, HR-EMP-13 and F3.3.4 cover identity continuity and effective-dated eligibility. Which prior service counts for eligibility is an open policy decision. |
| Security | F4.3.2 covers critical findings and service owner. | SEC-ACC-07/13 cover grant revocation relative to separation. Disclosure of person, grant and timing requires authorization. |
| Support | SUP-TKT-02 covers first-response targets. | SUP-TKT-14 establishes historical service terms. Calendar and amendment exceptions require the contract administrator. |
| Incident Operations | INC-OPS-01 under F6.2.2 covers current command; INC-OPS-03/13 cover responders and service ownership. Verify assigned commander for a specific incident. | SUP-TKT-06b and F6.3.1 cover customer communication. Dispatch and delivery of a correction need message version and recipient receipts. |
| Sales | F7.2.2 and SLS-DL-03 cover forecast and slipping commitments. | SLS-DL-09a + SWD-REL-02 need the exact commitment and linked release. Release timing alone cannot prove customer acceptance. |
| Software Delivery | SWD-REL-01 covers requirement-to-production trace. | SWD-REL-05b/09/10 require release, artifact hash, environment, rollback interval and checks against that artifact. |
