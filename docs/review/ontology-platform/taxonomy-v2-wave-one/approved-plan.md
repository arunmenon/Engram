# Engram retrieval experiment V2 — goal proposal for approval

**Decision requested:** approve the sequence, experiment scope and spending limits before creating the execution goal. This document is the plan. The [design handoff](taxonomy-v2-codex-handoff.md) and [Fable’s review of the earlier plan](taxonomy-v2-fable-plan-review.md) supply the background. Each wave below requires its own Fable review of the work actually delivered.

## Goal objective

Find out whether Engram gives users better, correctly cited answers when a decision model identifies the relevant ontology and business intent. Build a reusable, business-led taxonomy and ontology design across Finance, Procurement, HR, Security, Support, Incident Operations, Sales and Software Delivery. Run realistic conversations through two isolated tenants on hosted Spanner. Compare the existing Engram matcher, TypeSafe Jev and OpenAI Decisions using the same held-out questions and data. Determine whether selecting a specific task (L4) improves the evidence returned over stopping at the capability (L3), which cases benefit and which gaps belong to the ontology or retrieval engine.

The 132 previous tasks and eight pinned packs are historical evidence. Both designs may expand. A business owner can identify another responsibility or a missing source, relationship, historical record or cross-domain dependency at any point. Record it even when the experiment cannot execute it. Preserve stable identifiers and both the original and revised scope.

## Sequence and responsibilities

| Milestone | Wave | Decision at the end |
|---|---|---|
| Ontology packs and taxonomy | 1. Discover the business work | Does the candidate tree describe the work independently of the current packs? |
| Ontology packs and taxonomy | 2. Bind the tree and freeze the experiment bundles | Which questions can the selected packs support, partly support, or decline? |
| Synthetic evidence and tenants | 3. Audit and author realistic traces | Is the corpus independent of the routing labels and suitable for both tenants? |
| Synthetic evidence and tenants | 4. Ingest and read back on Spanner | Do the intended records, events and links exist under the correct tenant? |
| Evaluation | 5. Freeze questions and grading | Can an independent grader recognize the right evidence before seeing outputs? |
| Evaluation | 6. Run comparisons and publish | Does any routing choice improve end-to-end answers enough to recommend it? |

Codex owns execution, verification and the evidence ledger. Neon and Fable each draft a blind business inventory in a separate clean context. Trace and question authors work in separate clean contexts. At each wave close, Fable reviews the delivered artifacts in a fresh context. In Wave 1 it reviews Codex’s reconciliation; disclose that Fable also contributed one of the two source inventories. Domain owners validate business completeness. The synthetic company can establish candidate coverage while actual owner approval remains pending. At most one principal wave is accepted at a time. Independent preparation can proceed where it cannot leak labels or invalidate a freeze.

## Wave 1 — Discover the full business work

1. Inventory existing work at revision `71878798`. For every intended check, record the old artifact and its revision, reuse/rerun/new decision and reason. Reuse the catalogue verifier, 12 route checks, fixtures and harnesses wherever conditions match. Run in an isolated worktree; fingerprint and preserve existing local edits.
2. Give Neon and Fable the identical clean brief: company context, eight domain names and the requested output format. Run independently. Neither sees the other draft, the existing 132 tasks, example sub-domain lists, pack schemas or routing labels. Save both original inventories, their hashes and the common brief before comparing them.
3. Build Domain → Sub-domain → Capability → Task trees across all eight domains. At each task capture its permanent ID, one business owner, question, facts needed and time requirement. Include everyday work, exceptions, historical questions, shared responsibilities and handoffs. Split tasks when proof or policy differs. Use multiple phrasings to illustrate one job.
4. Codex first reconciles the two frozen inventories. Merge true overlaps, keep distinct jobs proposed by either author, and flag disagreements for adjudication. Record both source IDs and a disposition for every item, including any exclusion. Then reconcile prior IDs, record aliases or changed boundaries and explain exclusions. Compare against independent domain-owner examples where available. Keep missing business areas visible. Deliver readable trees, a machine catalogue, ownership decisions and an owner worksheet.
   
5. Deliver a paired view for each domain after both blind inventories are frozen. On the left, show the complete L1–L4 business hierarchy. On the right, show the proposed ontology alongside each level: L1 domain and contributing pack families; L2 business area, sources and boundaries; L3 capability, record types and relationships needed to perform it; L4 example task and the facts it requires. Distinguish proposed concepts from verified pack elements. Make L1–L3 readable on their own, with tasks available underneath. Fable must challenge missing areas, capability boundaries and whether the proposed concepts and relationships can express the business work.

**Fable checks:** Review the combined Wave 1 deliverable in a fresh context. Disclose Fable’s contribution to one source inventory. Return one row per domain and one verdict per check (pass, needs correction, or open owner question), with references to the exact branches and evidence.

| Check | What Fable must inspect |
|---|---|
| Independent discovery | Compare the two author briefs and frozen inventories. Verify that the legacy list, pack schemas and peer answers were withheld until both inventories were saved. |
| L1 and L2 coverage | Inspect all eight domains. Name the business areas, owners and cross-domain responsibilities. Challenge each domain with an ordinary workflow and an exception, historical question or handoff. Map each challenge to a branch or record the omission. |
| L3 capability coverage | For each sub-domain, verify that the capabilities describe distinct operational outcomes. Flag duplicate ownership, empty branches, and capabilities too broad to say which business records matter. A task count cannot satisfy this check. |
| Proposed ontology at every level | Inspect the side-by-side view for every branch: domain → contributing pack families; sub-domain → sources and boundaries; capability → required record types and relationships; task → facts and time needed. Where a relationship is unnecessary, a direct record lookup is valid. Record missing or unknown data explicitly. Trace one representative question per domain through the hierarchy and include a cross-domain handoff across the set. A proposed mapping earns no runtime or pack-verification credit in Wave 1. |
| Reconciliation | Trace every item in both frozen inventories and every legacy ID to a retained, merged, added, deferred or explicitly excluded item with a reason. Confirm distinct jobs raised by just one author received a decision. |
| Handoff | State the exact gaps, owner, recommended correction and evidence needed. Distinguish questions for business owners from technical checks that Wave 2 will run against pinned packs. |

**Exit evidence:** eight paired taxonomy/ontology views, both frozen inventories, the reconciliation ledger, challenge examples, Fable’s original scorecard and Codex’s dispositions. A missing domain, unexplained omission, missing L1–L3 mapping or proposed link labelled verified blocks acceptance until corrected. Named, documented business-owner questions may remain open with candidate status. The wave review and correction cap below applies.

## Wave 2 — Map the desired ontology and pin what will run

1. For each capability, describe the records, identities, fields, relationships, sources and history the business needs. Compare them with the pinned packs, including extensions outside the original areas. Separate missing schema, missing data, missing retrieval behavior and access restrictions.
2. Keep mappings separately versioned. Link domain to pack family, sub-domain to contributing packs and sources, capability to graph concepts, and task to a lookup for each available starting identifier. Identify the exact key, source writer and supported direction. Keep citations on the ledger, time capability on fields and permissions in tenant policy. Capture misleading near matches in evaluations.
3. Walk Procurement approval authority and Finance unapplied receipts through the same method as every other job. Test partial and missing mappings. Verify both directions — each business concept has a mapping or gap, and each pinned graph element has an owning use or an explicit unused disposition. Preserve the original 132-row verifier unchanged.
4. Pin the runnable bundle, taxonomy and settings for each tenant. Publish a separate proposed ontology expansion. If a question requires implementing a pack change, record that dependency and its impact on the study. Treat any approved expanded bundle as a separately versioned cohort; preserve comparable baseline data.

**Fable checks:** Could a data source actually establish each claimed answer? Challenge keys, timestamps, graph direction, writer, stale data and protected cross-pack targets. Check that proposed coverage never acquires a passing runtime receipt. **Exit evidence:** ontology map and expansion backlog, reproducible V1/V2 structural checks, two tenant manifests, task-to-route walkthrough and a table of supported, partial and unavailable cases.

## Wave 3 — Review and fill the synthetic traces

1. Inspect existing trace provenance, tenant, version, chronology and actual events. Classify individual datasets as usable for holdout, development only or requiring replacement. Quarantine uncertain provenance from the primary comparison.
2. Before generation, freeze a scenario sampling plan including tenant workloads, interactions over time, follow-ups, corrections, similar identifiers and cross-domain collaboration. Set the size and blind top-up rule against available budget. Use development data to estimate independent scenario families needed for the minimum useful effect; count paraphrases within their family.
3. Authors receive user roles, realistic situations and a neutral event envelope. Keep taxonomy, keywords, grader keys and model outputs hidden. Preserve raw traces. Subsequently translate them into Engram events and record unmapped or rejected items. Retain questions about genuinely unsupported business work in the study.
   
**Fable checks:** Can it detect label leakage, formulaic language or traces written around existing routes? Are the two tenants meaningfully different? Can raw events be traced to ingested events? **Exit evidence:** dated author briefs and provenance, frozen corpus hashes, scenario counts, rejection ledger and documented reuse decisions.

## Wave 4 — Prove ingestion and tenant isolation on hosted Spanner

1. Verify the actual availability and binding of both test databases. Two isolated databases may share an instance. Earlier cleanup receipts establish historical test conditions. Use synthetic data and Engram's normal ingestion APIs.
2. Record expected, submitted, accepted, rejected and projected event counts for each tenant. Wait for workers and pack readiness. Verify representative business IDs, old and new events, timestamps and cross-pack relationships against the original traces. Retry an identified batch to check duplicate handling.
3. Use overlapping IDs across tenants and check returned records and citations through the API. Capture fixture, bundle and code hashes. Keep verified datasets available for Wave 6 under the approved lease or preserve a reproducible restore recipe and verify the restored dataset before scoring.

**Fable checks:** Does an accepted write lead to the expected graph evidence? Are ambiguous identifiers, rejected events, missing links and wrong-tenant reads visible? **Exit evidence:** two hosted ingestion/readback receipts, named exceptions and zero observed wrong-tenant disclosures in the controls. Stop scoring if a tested isolation boundary fails.

## Wave 5 — Freeze realistic questions, answer keys and comparison rules

1. Independently author questions from roles and scenarios: natural wording, ambiguous references, follow-ups, single-domain, cross-domain, historical, absent information and unauthorized data. Authors cannot see the taxonomy, routing keywords or model answers. Audit coverage only after the initial set is frozen.
2. Separate graders working from raw traces and access rights label each question with acceptable evidence sets, forbidden evidence, expected answer/partial answer/clarification/decline and the reason. Resolve disagreements before opening holdout. Derive routing labels separately. Keep related question families together when splitting development and holdout.
3. Freeze the same question text, context, allowable taxonomy choices, retrieval budgets and access for every comparable arm. Record provider and author/grader model families. Report family overlap separately. Fix top-k, minimum useful improvement, acceptable regressions and minimum reporting cell sizes before scoring. Distinguish supported tasks from missing evidence and false declines.

**Fable checks:** Could a legitimate alternative citation be marked wrong? Is “no answer” justified by the corpus or access policy? Are questions keyword-friendly or exposed to training/tuning? Are thresholds, sample sizes and paired comparisons specified? **Exit evidence:** immutable questions, adjudicated key, checksums, scoring script, run matrix, signed-off budget and access log. Keep held-out labels away from the provider run.

## Wave 6 — Run the comparison and deliver a decision

1. Run today's Engram retrieval as the reference. Run Jev and OpenAI Decisions with the same expanded taxonomy. For each provider compare routing to L3 versus enabling L4. Hold the generic what/when/why signal, caller context and downstream retrieval settings constant in each paired test. Document how the current matcher receives its supported inputs, including any inherent differences. A model suggests routing; Engram fetches evidence.
2. Use the normal retrieval API on the verified hosted datasets. Record decisions, fallback, timeouts, returned records, ranked citations, latency, cost and exact revisions. Reuse an observation only on an exact configuration/input match. Cache repeat trials only where this preserves the measurement design. Log failures and incomplete cells.
3. Report precision@k and recall@k for answerable questions, citation correctness, and appropriate partial answers, clarification and declines separately. Check tenant leakage. Report counts and paired differences with uncertainty intervals clustered by scenario family. Avoid rankings based on tiny cells. Show examples where the domain was right but the evidence was wrong, and where L4 changed the search without improving it.
4. Publish the full experiment setup, taxonomy and bindings, representative trace-to-answer walkthroughs, provider integration and configuration, raw synthetic receipts, grading code, reuse ledger, costs, limitations and decision. Link existing experiment/onboarding trackers. Verify database cleanup and preserve fingerprints and replay instructions.

**Fable checks:** Can a reviewer reproduce a sample from raw trace to cited answer? Are all arms comparable, failures included, and conclusions supported by held-out evidence? Which errors come from routing, graph data, ranking, or grading? **Exit evidence:** reproducible report with a recommendation to use L4 selectively, keep L3, or obtain more evidence; unresolved findings with owners; hosted cleanup receipts.

## Review, cost and stopping rules

At each wave close send Fable the wave contract, exact SHA or artifact hashes, original assumptions, smallest reproducible evidence bundle, failures and open questions. Ask for accept, accept with corrections, or block, with finding severity, affected artifact and required proof. Preserve Fable's original report, Codex's disposition, revised hashes and rerun results. Stop after one accepted round. Use a second round only to verify substantive corrections. Unresolved material findings after round two block dependent work. A reviewer's agreement cannot establish business-owner sign-off or replace retrieval tests.

**Proposed review budget for approval:** up to two Fable calls per wave at $5 each, hence six required first-pass reviews and a twelve-call/$60 maximum. The Wave 1 blind Fable authoring call is separate from its end-of-wave review. Proposed additional cap: $5 for one discovery call, for a combined maximum of $65 across 13 Fable calls. This is a ceiling, not a spending target. It supersedes the earlier two-call scope only if approved. Neon, hosted Spanner and paid Jev/OpenAI experiment traffic are separate cost categories. Inventory existing access and estimate costs from cohort sizes and provider calls before incurring new charges. Treat the historical $5 model experiment budget as historical until the new run allowance is confirmed. Work that is authorized and independent of a spending or data-access blocker can continue.

Keep all published changes reviewable, preserve the pinned baseline and local Workbench files, and use existing tracker issues where possible. Runtime feature development, production deployment and merges require separate scope. If L3/L4 cannot be exercised through a supported retrieval interface, record the missing integration and proposed change; do not publish simulated output as end-to-end performance.

**Approval boundary:** Approving this document authorizes creation of the goal with the agreed limits. Wave 1 starts after that approval. This draft itself starts no experiment, database, reviewer round or provider run.
