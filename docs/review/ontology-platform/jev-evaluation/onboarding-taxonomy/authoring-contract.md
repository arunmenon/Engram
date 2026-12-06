# Authoring a domain task catalogue

## 1. Discover the jobs before opening the schema

Record the role, business decision, starting information, and what the person does with an answer. Ask for normal work, exceptions, historical questions and work handed to another team. Ask what the domain excludes. Record who supplied each claim. Synthetic scenarios can establish candidate scope; sign-off needs a named domain owner and the version of the inventory they reviewed.

## 2. Decide the levels of the tree

A domain owns a business vocabulary. A capability groups outcomes that a practitioner would review together. A task is a stable job inside that capability. An example question illustrates a task. Split tasks if the goal, necessary evidence, or business policy differs. Merge paraphrases when the goal and proof are the same. Different starting identifiers can need different retrieval routes for the same task. Cross-reference shared responsibilities and designate one owning domain. Who, when, why and other shared facets describe what evidence to return; apply them as annotations.

## 3. Bind the job to a versioned pack

Keep every discovered job, including gaps. Give each a stable ID and an outcome: direct record lookup, declared task, proposed route, clarification, authorized handoff, or unsupported. Bind each usable variant to the exact pack fingerprint, caller scope, seed type and complete key, edge direction or field, writer and source citation. Check event time versus current state, missing/ambiguous data and forbidden evidence. For a plugin, verify its actual selection and limits. A dependency declaration alone does not supply a relationship, authorization or history.

## 4. Review the catalogue in both directions

For each agreed job, show its disposition. For each existing pack intent, show which job it supports or record why it is unused. Preserve the original independent inventories, review corrections and owner decisions. Count distinct jobs separately from phrasings and route variants. Report scope reviewed, bindings validated and retrieval tested as separate denominators. Before publishing a task as usable, test a positive question and a near miss with expected and forbidden evidence on hosted Spanner. Missing fixtures, denied access, no match and an operational failure have different meanings.

## Two contrasting examples

Procurement: “Who approved APR-42?” can start from Approval.approval_id and follow APPROVED_BY to a permitted HR Employee. “Who approved PO-42?” expresses the same job but needs a separate, verified way to locate the approval by po_id. Current employment status does not prove historical eligibility.

HR: “What is EMP-42's recorded status?” needs one Employee record. Keep this as a direct lookup. “Who managed them on a given date?” requires reporting lines and history. Keep it visible as a business job with missing evidence. Inventing a task ID cannot provide those facts.

## Field-level cross-domain check

For every candidate bridge, state who can see the seed, relationship existence, target ID, target attributes and citation. Treat the target ID and even the existence of the bridge as protected until the effective policy expressly permits disclosure. A source-pack grant or a dependency on another pack grants neither. Put the restriction beside the field in each task card. For a denied caller, the evidence must also exclude identifying counts, IDs, target names and citation metadata.

[Two-domain transfer exercise and grading](authoring-transfer-check.md)
