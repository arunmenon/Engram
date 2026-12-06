# Using the eight taxonomies in another experiment

Each tenant has one taxonomy for each of its eight ontologies. Both tenants use the same definitions. This supports comparing retrieval and testing tenant isolation. Differences in tenant business rules need separate fixtures.

The trees describe the main areas of work. All eight have conditional coverage. Use the table to decide whether your question has a settled meaning before scoring its answer. These are examples of open findings. The linked reviews identify the exact branches and additional findings.

| Ontology | Check before using this area in an experiment |
| --- | --- |
| Finance | Credit memos cover only part of refunds. Month-end cash refund liabilities and cutoff dates need explicit coverage. |
| Procurement | Distinguish authority to approve an order from authority to sign a contract amendment. |
| Human Resources | Separate preparing payroll from releasing the money. Finance owns disbursement under the stated boundary. |
| Security | Establish who may inspect access records after an employee leaves. |
| Customer Support | Establish who decides disputes about the service calendar used to calculate a deadline. |
| Incident Operations | Include who can authorize and issue a correction to a published outage notice. |
| Sales | Distinguish delivering a release from the customer formally accepting it. |
| Software Delivery | Inspect the thin branches for defects, change proposals and interface retirement, urgent incident interruptions, and end-of-life work. Historical deployment permissions also need dated evidence. |

For each experiment question, record the taxonomy revision and the business activity being tested. If its meaning or owner is unsettled, resolve that before using it to grade a model, or label the question exploratory. If its meaning is clear but an ontology lacks evidence, keep the activity in the taxonomy and test whether Engram reports the missing evidence. Report exploratory questions separately so gaps remain visible.

The [original Neon review](reviews/neon-xhigh-owner-review.md) covers all eight. The [full Software Delivery follow-up](reviews/neon-xhigh-software-followup.md) supersedes the initial incomplete review of that ontology. The [Fable review](reviews/fable-round-2.md) covers the Wave One design. Live tenant and pack checks belong to separate verification.
