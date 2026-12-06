# Eight-domain onboarding taxonomy

Start with the [domain trees](trees.md). Each leaf is a business job. Some leaves describe work the business needs even though the experiment pack cannot answer it. The current draft has 132 leaves: 99 original jobs plus eight review additions, with 16 compound jobs replaced by 37 more specific tasks, followed by four tasks from the final audit. The eight experiment packs declare 12 retrieval intent IDs. Many different jobs can use the same narrow graph lookup as one step.

## Walk through the eight domains

| Domain | Start with the person's question | How the onboarding agent should handle it |
|---|---|---|
| Finance | “Which order did we buy this invoice against?” Then, “Is the bill overdue?” | The first uses the invoice-to-order link. The second needs a due date and outstanding balance. A settlement date alone cannot answer it. |
| Procurement | “Who approved this purchase?” Then, “Were they allowed to?” | A known approval ID can lead to an employee. Starting with a PO needs its own lookup. Deciding authority needs the amount and policy effective that day. |
| HR | “Is this employee active?” Then, “Who managed them last March?” | Read the first from the current employee record. The experiment has no reporting hierarchy or historical assignment covering the second. |
| Security | “Who holds this grant?” Then, “What access does this former employee still have?” | The first starts with one grant. The second starts from the person and requires every relevant live entitlement, including revocation and inherited access when in scope. |
| Customer Support | “Which incident did this ticket escalate to?” Then, “Did we notify every affected customer?” | The ticket link helps with the first. The second requires affected accounts and delivery records; an internal update cannot prove receipt. |
| Incident Operations | “Which rollout was linked to the incident?” Then, “Did the rollout cause it?” | Verify the scoped incident and the actual deployment key. Association does not establish causation; use independently recorded causal evidence. |
| Sales | “Which release fulfilled our promise?” Then, “Did the customer accept it on time?” | Follow a known commitment to its release. The customer's acceptance and contractual deadline require their own sources. |
| Software Delivery | “Which change implemented this requirement?” Then, “Did the deployed commit pass every required check?” | Trace the exact requirement to a change using projected relationships. The second question needs the deployed commit, applicable gates, and checks tied to that commit. |

## What has been verified

- **Business discovery.** Neon produced [the initial inventory](reviews/neon-domain-inventory.md) without access to the schemas. Fable challenged all eight domains and identified missing routine work. The [independent review](reviews/fable-domain-review.md) and [reconciliation](reviews/neon-amendments.json) preserve disagreements, scope questions and ownership decisions.
- **Pack declarations.** The [versioned mappings](declared-routes.json) account for every declared experiment task. The verifier checks the file fingerprints, seven forward-edge definitions and their writers, and referenced seed and target keys. Direct lookup, a declared route and a complete business answer have different evidence requirements.
- **Runtime.** Four isolated Spanner runs tested six narrow routes. Four returned the expected evidence with both wordings; two depended on question wording. A fifth run checked three additional Sales and Software Delivery questions; all three returned the expected links and citations. A sixth run exercised impact, preflight and completeness with the intent and starting IDs supplied. Each passed its specific evidence check. All six leases report verified cleanup. See the [measured results](hosted-findings.md).
- **Business acceptance.** A named owner has yet to validate the tenant's actual work or exclusions. Use the [owner review](domain-owner-review.md) and record its dated scope decision. Technical tests cannot establish that the chosen questions cover someone's working day.

The [authoring contract](authoring-contract.md) specifies how an onboarding agent discovers jobs, creates levels, links facts to tasks and handles missing evidence. The [37 split-task evidence requirements](split-evidence.tsv) and [eight ordinary jobs added after review](owner-review-additions.md) illustrate how to apply it.

The [generic question facets](task-facets.json) explain how the same declared business task can require a different field, relationship or source when someone asks who, when or why. These are proposed mappings for the onboarding agent.

For an individual task, open the [question and evidence walkthrough](walkthrough.md) or the [machine-readable catalogue](catalogue.json). Run `python3 -B verify_delivery.py` from this directory to reproduce the 132 rows, pinned-pack checks and published route references. Each whole business job still requires its own end-to-end evidence before activation.

The [field visibility audit](permissions.md) describes the seven cross-pack authorization checks still needed. For Finance invoice-to-order and Procurement approval-to-employee lookups, each original wording passed and each tested paraphrase missed the linked record. Treat those paths as wording-sensitive.

[Fable’s final challenge and Codex’s dispositions](final-disposition.md) explain why four more business questions were added, which links were removed, and which reviewer claims were checked against the full pack.
