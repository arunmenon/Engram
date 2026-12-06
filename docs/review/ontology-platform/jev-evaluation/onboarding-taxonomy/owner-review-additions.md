# Eight ordinary jobs added after the independent domain review

These eight candidate jobs supplement the original 99. The review question is whether each belongs to this tenant's remit. Where useful, a pack owner can still publish a narrower task with a separate contract and test.

| Domain and job ID | Ordinary operator question | Available evidence | What is missing for the whole answer |
|---|---|---|---|
| Finance · FIN-AP-14 | What do we owe this vendor today, and what is overdue? | VendorInvoice has supplier, amount_decimal, currency and settled_on. | Due dates, reliably matched settlements, balances, currency handling and a complete vendor population. A missing settlement date alone is insufficient. |
| Procurement · PRC-PO-13 | Who approved this order, when, and for how much? | Approval has po_id and approved_on. APPROVED_BY targets HR Employee. The original approval-ID question succeeded on hosted Spanner. | An order-ID lookup needs verified identity and completeness. Approved amount is absent. A new wording missed the employee. Do not substitute the order's issue date or an unrelated invoice amount. |
| HR · HR-EMP-14 | How many active workers are in Engineering, by entity and worker type? | Employee stores employment_status and effective_on. | Department, legal entity, worker type, full population and permission to enumerate it. One employee lookup cannot establish a roster count. |
| Security · SEC-ACC-14 | Who still needs to approve my access request? | AccessGrant and GRANTED_TO describe an issued grant and holder. | No pending request, approver queue or request-to-grant link. An issued grant cannot establish that a different request is pending. |
| Support · SUP-TKT-13 | Has this login error happened before, and what fixed it? | SupportTicket has summary; ESCALATED_TO can reach a scoped incident with resolution_summary. | Establish a reliable symptom match and verified resolution for the prior case. An incident with a similar title cannot establish that the same fix applies. |
| Incident Operations · INC-OPS-13 | Who is on call for billing now? | R01Incident can identify the affected service. | No authoritative rota, coverage interval or escalation contact. A past incident participant does not establish the current on-call contact. |
| Sales · SLS-DL-13 | Which renewals fall due next quarter, at what annual value and with which owner? | R01Deal has scoped deal identity, account, stage and amounts. | Renewal dates, authoritative recurring value, owner assignments and a complete authorized opportunity set. Deal amount is not necessarily annual recurring revenue. |
| Software Delivery · SWD-REL-13 | What went live on checkout last week, and who deployed it? | Deployment keys include environment, artifact ID and start time. The fixture projects service deployments. | Verify service, environment, time window and coverage; identify a trustworthy deployer for each event. An associated change author does not establish the deployer. |

The Fable additions and their exclusions are preserved in the [review](reviews/fable-domain-review.md). None of these whole questions has a passing end-to-end test in this review.
