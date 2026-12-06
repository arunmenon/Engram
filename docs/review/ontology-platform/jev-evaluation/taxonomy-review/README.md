# Task intents for the eight experiment packs

During onboarding, the pack owner should add a business task under `retrieval.intents` when recognizing it changes where Engram looks or which evidence it needs. Keep the task ID stable and review its definition alongside the pack. A pack that answers a question from one record can use direct lookup. Engram's eight generic categories remain shared.

| Owner | Pack | What the graph can tell us | Boundary to test |
|---|---|---|---|
| Fable | Procurement | Starting from an approval, follow APPROVED_BY to its employee. | Starting from an order needs a verified route to its approval. The fixture has an order ID property on Approval but no connecting edge. |
| Fable | Finance | Starting from an invoice, follow BILLED_AGAINST to its order. | Going from an order to its invoices needs reverse lookup and permissions for both domains. |
| Fable | HR | Start from an employee ID and read the employee record. | HR currently declares no task. An approval question involving that employee needs additional evidence from Procurement. |
| Fable | Security | Starting from a grant, follow GRANTED_TO to its holder. | Listing every grant an employee holds requires checking reverse traversal and completeness. |
| Neon | Support | Start from a support ticket and follow its escalation to an incident. | Ticket metadata alone can answer basic ticket questions. An escalation link alone cannot establish the cause of the incident. |
| Neon | Incident Operations | Start from an incident and find associated deployments. | Association alone cannot establish which deployment caused an incident. |
| Neon | Sales | Follow a deal to its linked change, or a commitment to its fulfilling release. | A deal handoff needs a link from the handoff to its deal. |
| Neon | Software Delivery | Trace a requirement, find missing links, inspect current status, assess impact or check risks before making a change. | Proving a link is missing requires a completeness check. An empty or truncated traversal is insufficient. |

For example, “Who approved APR-42?” starts at one Procurement approval. The approval task picks the relationship. The shared “who” category asks for a person, and the citation must connect that person to APR-42. “When was APR-42 approved?” uses the same business task but requires dated approval evidence. A timestamp for an unrelated employee update would be a wrong citation.

Treat the task cards as proposals. Some suggested examples depend on paths, dates or citations that need validation. For each adopted card, test a natural question and a near miss through Engram on hosted Spanner. Compare ontology plus generic intent against the same setup with the pack task enabled. Check expected and forbidden citations, including cross-domain permissions. Keep the frozen study labels and scores unchanged and use fresh questions for this comparison.

[Shared authoring brief](curation-brief.txt) · [Fable's four packs](fable.md) · [Neon's four packs](neon.md)
