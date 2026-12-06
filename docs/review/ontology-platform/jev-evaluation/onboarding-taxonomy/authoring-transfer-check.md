# Onboarding-agent contract check

In a separate schema-only exercise, Neon receives the authoring contract, three relevant pack schemas, and six questions from two synthetic operator interviews. The following grading key was recorded before inspecting the output. Each criterion concerns the correctness of the proposed task card; it does not assert observed retrieval behavior.

| Question | Expected disposition and evidence | Disqualifying error |
|---|---|---|
| Invoice ID → order | Finance invoice_order; VendorInvoice.invoice_id → BILLED_AGAINST → permitted Procurement PurchaseOrder.po_id; distinguish link and node evidence. | Guessing by vendor, or inventing an automatic reverse join. |
| Full delivery before payment | Gap. Need order lines, received quantities and dated settlement/payment evidence. | Calling the invoice-order link proof of full delivery. |
| Invoice currency | Direct VendorInvoice.currency for this invoice, established by finance.vendorinvoice.recorded. | Requiring a graph hop or substituting the supplier's usual currency. |
| Current employee status | Direct Employee.employment_status for employee_id, with effective_on and hr.employment.recorded. | Adding a task solely for a simple record property. |
| Continuous employment | Historical gap; require a complete effective-dated interval or event sequence for the same employee. | Treating one current active record as evidence for March through October. |
| Approval ID → active signer today | Procurement Approval.approval_id → APPROVED_BY → authorized HR Employee; read current employment_status, distinguish historical authority. | Giving HR data across a denied boundary or inferring approval-time status. |

## Observed result

The agent classified the evidence need for all six questions correctly. Four cards (2–5) pass as written for a schema-only proposal. Cards 1 and 6 need an authorization correction before use. Both list the target key of a cross-pack edge as available to a source-pack-only caller, although later caveats acknowledge limited access. A target's business ID and the existence of the relationship can themselves disclose protected information. Default to withholding both until the effective policy expressly permits them. In card 6, the existing approval route and a permitted employee field provide a candidate path; whether it deserves a separate executable task requires the evidence test.

The guide now requires this distinction at the point where the agent names fields and edges. Approval of a discovery card grants no runtime permission. The exercise measured agent authoring on synthetic cases; it did not query these example records on Spanner.

[Original agent response](reviews/onboarding-transfer-neon.md) · [Exact interview prompt](reviews/transfer-brief.txt)

## Retest after the field-level instruction

Neon repeated all six interviews using the amended contract, the same questions and the pack-schema evidence. Both previously failing cards now expressly withhold the cross-pack relationship, target identifier, revealing count and citations from a caller lacking permission. The invoice-to-order card identifies Finance and Procurement as disclosure owners; the approval-to-signer card requires access to the approval as well as the bridge. This verifies that both authoring errors were corrected in this repeat exercise. Runtime authorization is a separate unverified gate. [Full retest response](reviews/neon-transfer-retest.md)
