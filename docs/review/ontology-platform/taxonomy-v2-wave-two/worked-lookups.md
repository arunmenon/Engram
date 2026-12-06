# Two worked lookups

These findings apply to the pinned local definitions identified in [the two-tenant inventory](starting-inventory.json). They describe the available evidence. Access to either endpoint and the existence of matching tenant data still require separate checks.

## Procurement — who signed, and were they authorized?

| Starting identifier | Business question | Result from the pinned definition |
| --- | --- | --- |
| Approval ID | Which employee signed, and on what date? | Supported structurally. The approval event supplies the approval ID, employee ID and approval date. Its writer sets the date on the approval and creates the outgoing link to the employee. This establishes an employee identifier. A display name would need a separate source. |
| Purchase order ID | Who signed this order? | Partial. The order is keyed by this ID. The approval stores the order ID as a field, but the pack declares no order-to-approval link or lookup rule that joins that field. The employee link starts at the approval. An implementation that searches the field would need a separate check, including multiple approvals for one order. |
| Approval ID or purchase order ID | Was the signer authorized for this amount on that date? | Partial evidence; authority itself is unavailable. Neither record has the approved order amount, and the pack does not supply a dated authority limit or delegation. An employee's current status and an invoice amount cannot prove authority. Keep this question open even when the signer is found. |

The authority task is PRC-PO-14. Its proposed expansion needs amount and currency tied to the approval, the applicable delegation or policy, its effective interval and a source for each. The original approval and Human Resources source events must remain attributable within the tenant. Inspect the [Procurement writer](../jev-evaluation/eight-domain/procure.pack.yaml#L64-L90) and [employee definition](../jev-evaluation/eight-domain/hr.pack.yaml).

## Finance — which incoming customer payments were unapplied at reconciliation?

| Starting identifier | What the definition can establish | Result for the question |
| --- | --- | --- |
| Customer payment ID | The Finance definition has no customer-payment type or key. | Unavailable. |
| Customer account plus reconciliation date | The definition has no customer receipt history, invoice allocations or dated reversals from which to calculate an unapplied balance. | Unavailable. |
| Vendor invoice ID (look-alike control) | The invoice writer stores supplier, amount, currency and settlement date. A separate event can link it to a purchase order. | A supported vendor invoice lookup supplies no evidence of an incoming customer payment. |

For TASK-C01, the expansion would need incoming receipts linked to customer accounts, allocation amounts, currencies and dates, and reversals effective by the reconciliation cutoff. FIN-AP-09 concerns a different business question about credit memos and overpayments. Keep both in the taxonomy. Inspect the [Finance declarations](../jev-evaluation/eight-domain/finance.pack.yaml#L60-L90).
