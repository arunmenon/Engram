# Wave 1 — business trees and proposed ontology

Start with the [L1–L3 overview](top-down.md) to inspect proposed sources, records and relationships without reading the individual tasks. For the complete L1–L4 hierarchy, open a domain below. The domain owner and adjacent families appear first. Each business area then shows capabilities, source systems and lifecycle, proposed records and relationships, and task examples. F and N identify frozen discovery items. Legacy IDs remain stable even when a different department supplies evidence.

[Finance](domains/finance.md) · [Procurement](domains/procurement.md) · [Human Resources](domains/human-resources.md) · [Security](domains/security.md) · [Customer Support](domains/customer-support.md) · [Incident Operations](domains/incident-operations.md) · [Sales](domains/sales.md) · [Software Delivery](domains/software-delivery.md)

The [originals and shared brief](discovery/) preserve the independent starting point. The [capability decisions](discovery-capability-decisions.json) group overlapping outcomes; different proofs remain visible as different jobs. [The legacy crosswalk](legacy-capability-decisions.json) places all 132 previous IDs. The [coverage challenges](challenge-questions.md) and [owner questions](owner-decisions.md) capture boundaries for review. Financial thresholds, retention windows and example timelines in source proposals are illustrative; business owners must establish actual policy.

Run `python3 -B build_views.py` here to regenerate the trees. These are synthetic candidate business needs. Wave 2 separately checks actual pack, field, access, writer and path support.

[Verification counts and limits](verification.md) · [Canonical catalogue](catalogue.json) · [Unified source and legacy ledger](reconciliation.json) · [First review and corrections](reviews/dispositions.md)

**Wave-close decision:** [Fable accepted the revised candidate scope](reviews/fable-round-2.md). See the [owner worksheet](owner-decisions.md) before treating a synthetic inventory as tenant-approved.

## Tenant → ontology → taxonomy

The [two-tenant assignment list](tenant-ontology-taxonomies.json) makes the full experiment profile explicit. Each tenant has eight business ontologies and eight tenant-specific taxonomy assignments. An assignment pins the ontology version and the corresponding taxonomy document. Both tenants start from the same eight taxonomy documents. The core definitions are shared infrastructure. The separate reduced-bundle control used HR and Procurement only. These assignments describe the experiment design; the earlier Spanner runs are historical evidence and current deployment requires a fresh check.
