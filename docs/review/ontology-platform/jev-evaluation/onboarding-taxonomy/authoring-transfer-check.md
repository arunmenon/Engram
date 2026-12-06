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
