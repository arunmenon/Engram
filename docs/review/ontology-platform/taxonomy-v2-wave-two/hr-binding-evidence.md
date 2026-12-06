# Human Resources lookup evidence

The shared Human Resources definition for both tenants declares one local record type and one writer. [Employee fields](../jev-evaluation/eight-domain/hr.pack.yaml#L7-L15) and [writer](../jev-evaluation/eight-domain/hr.pack.yaml#L32-L40) establish the following limits. The tenant's authenticated scope and permission to read the record remain prerequisites.

| Task | Starting point and direction | Structural result and reason |
| --- | --- | --- |
| HR-EMP-15, recorded employment status | Employee ID → Employee | Supported for the recorded status and accompanying effective date only. Both are strings set by the employment event. The record provides no assurance it is up to date with the source system. |
| HR-EMP-01, worker classification | Employee ID → Employee | Unavailable. Employee lacks worker classification. An active employee could be permanent or contingent. |
| HR-EMP-02a, manager lookup | Employee ID → manager | Unavailable in this definition. No manager field or reporting relationship is declared. |
| HR-EMP-11, employment and reporting structure at a past date | Employee ID plus date | Unavailable as a complete historical lookup. The writer updates the same employee key and has no versioned reporting relationship. A retained source event would require a separately demonstrated historical read. |
| HR-EMP-06, access cutoff | Employee ID → Employee | Partial. The effective date is available but carries no access cutoff time, timezone, or authority to revoke. Security links from an access grant to an employee; starting with the employee requires a separately demonstrated reverse lookup. |
| PRC-PO-02b, approver employment and role | Approval ID → APPROVED_BY → Employee | Partial. This yields the employee and recorded employment status if both records are visible. The target record has no role or delegation field. |
| TASK-C05, prior service entitlement | Employee ID and rehire date | Unavailable. The current employee key cannot establish earlier service intervals or which rehire policy applies. |
| TASK-C06, vesting at transfer | Employee ID and transfer date | Unavailable. Requires grant revisions, their effective periods and linkage to the transfer. |
| TASK-C07, acknowledgment of a hold | Case ID → custodians | Unavailable. Human Resources declares neither a case-to-custodian relationship nor dated acknowledgments. |
| TASK-C15, confidential adjustment review | Adjustment ID → review | Unavailable. Requires a protected adjustment record, approval and review due date. |

The [Procurement declaration](../jev-evaluation/eight-domain/procure.pack.yaml#L64-L81) supplies the approver relationship. Future expansion should preserve the difference between the effective date of a business change and the timestamp at which its source was recorded.
