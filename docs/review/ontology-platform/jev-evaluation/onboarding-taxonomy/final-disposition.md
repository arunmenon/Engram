# What changed after Fable’s final audit

The independent [audit](reviews/fable-final.md) reviewed the earlier 128-job snapshot. The [input fingerprints](reviews/fable-final-inputs.json) identify that snapshot. Codex made the following changes after the verdict. They have not received a second Fable verdict.

| Finding | Disposition and remaining limit |
|---|---|
| Stale references after splitting jobs | Original discovery IDs are preserved separately. The published reverse list for each route must exactly match the final task records in both directions. |
| Routes attached to the wrong job | Removed unsupported associations including ticket-to-engineering-bug, production state from a design version, historical approval authority from current employment, and causation from a deployment link. Narrow route entries now include each receipt's observed result. Incident history distinguishes the incident and service entry points. |
| Coverage labels and handoffs | Every job has a whole-job disposition, original discovery assessment and separate evidence requirements. A suggested handoff without a verified destination remains unsupported. Employment status has its own direct-lookup leaf. |
| Missing jobs | Four new task cards cover historical approval authority, recorded incident cause, contractual service deadlines, and recorded employment status. Contract ownership requires tenant confirmation. |
| Cross-domain disclosure | Added [per-field requirements and the missing hosted permission case](permissions.md). Authorization-boundary failure remains a release gate. |
| Wording and fallback | Preserved both failing paraphrases, linked their results to the affected tasks, and flagged them on the landing page. No fallback has been certified. |
| Incident mitigation | Replaced the old release seed and rollback proof with a scoped incident and explicit evidence for each action. Missing structured mitigation history remains visible. |
| Ownership and privacy | Cross-domain consumers and proposed business owners are named separately. Support owns the unresolved-escalation question consumed by Sales. Procurement owns the delegation question raised from HR. HR offboarding excludes cause of termination. |
| Source interpretation | The full pinned Software Delivery pack has conditional SUPERSEDES writers for specs, design elements and decisions, corroborated by the hosted design-version case. The reviewer’s contrary claim about SUPERSEDES does not hold for this pack. A missing REVIEWS edge establishes only the absence of that projected relationship. It cannot establish that nobody reviewed the change. |
| Time, identity and extraction | A recorded employee ID does not supply a name. A string date or overwritten status does not prove an interval. The deployment record lacks an actor. A proposed extraction, nearby event or unverified key is insufficient evidence. |

Unverified behavior includes field-level denial, general paraphrase tolerance, dangling targets, partial composite keys, and generic facet selection. Each whole-job verification gate remains open. The purpose of these records is to make the business and evidence gaps actionable during onboarding.
