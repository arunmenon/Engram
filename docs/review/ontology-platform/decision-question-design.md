# Designing the next retrieval decision evaluation

Keep the frozen 44-question pilot for regression. Use a fresh, independently authored set to compare Engram’s keyword matcher, TypeSafe Jev and OpenAI Decisions. This is the implementation plan for the pilot. Start with the two-pack feasibility check. The examples below are development illustrations.

## Tenant and pack setup before grading

Use the R01 fixture as the starting bundle. Its runner loads the frozen registry (including PDLC for Software Delivery) plus the incops, procure and sales fixture packs into one sandbox tenant. The historical hosted sandbox was released. Provision fresh isolated test bindings for this evaluation.

1. Freeze a setup manifest before locking expected answers. Record tenant aliases, bundle and dependency versions and file hashes, declared intents, record types, explicit cross-pack links, runtime revision, and which packs each test principal can search. Bind each scenario to a manifest profile.
2. Primary profile: one tenant with all eight business domains below eligible for the main comparison. Validate eligibility through normal evaluation and record the result. The historical R01 run had pending evaluation; preserve that baseline and grade pending or denied cases separately.
3. Isolation control: Tenant B has the same bundle as Tenant A, overlapping IDs and different records. Availability control: Tenant C has a reduced bundle. Verify that unavailable domains are excluded from the decision choices and that retrieval returns zero evidence belonging to the other tenant. Run the same tenant profiles for every candidate.
4. Before hosted scoring, ingest the pinned events through Engram, check accepted counts and confirm the expected records and links in Spanner. Include an explicitly linked cross-pack example and an unlinked control. Record required and forbidden evidence IDs for each seeded scenario. Release the sandboxes after collecting evidence.

## Eight-domain tenant fixture

Model a synthetic B2B software company that sells subscriptions, supports customers, ships changes and pays suppliers. Each row is a separately versioned business pack in the same tenant bundle and shared graph. Core, memory and user are dependencies outside the eight-domain count.

| Domain | Example records and evidence | Fixture starting point |
|---|---|---|
| Software Delivery | Change, test run, release and deployment time | Adapt PDLC |
| Incident Operations | Incident, affected service, mitigation and recovery time | Adapt R01 incops |
| Procurement | Purchase order, supplier and approval | Adapt R01 procure |
| Sales | Account, deal, commitment and signed date | Adapt R01 sales |
| Customer Support | Ticket, customer report, escalation and closure | New evaluation fixture |
| Finance / Accounts Payable | Vendor invoice, payment and settlement date | New evaluation fixture |
| People / HR | Employee, department and dated employment status | New evaluation fixture |
| Security / Access | Access grant, principal, resource and revocation time | New evaluation fixture |

Declare and materialize these typed links with stable endpoint identities: support ticket to incident, incident to deployment, sales commitment to release, invoice to purchase order, purchase approval to employee, and access grant to employee. Include several tenants' same-looking IDs in isolated namespaces, distractors inside the primary tenant, repeated approvals and dated status changes. Give each linked positive a plausible unlinked counterpart. Keep HR fields synthetic and use separate permitted and restricted principals.

Use the 40 hard-case families as follows: 16 single-domain (two per domain), 16 two-domain (cover all six declared links), four three-domain (e.g. Support → Incident → Delivery), and four clarify/unsupported controls. Overlay the existing intent-bearing floor and distribute each category across development and holdout. Keep the 40 everyday cases naturally sampled. Capture gold domains twice: those inferable from the question and those required by the fixture evidence. Grade routing, authorized traversal and final citations separately. A cross-domain flag is a successful detection even if end-to-end traversal remains unsupported; record the latter as an execution gap.

Setup passes when all eight packs compose and pass eligibility checks, each has an independently queryable seeded record, every declared link has verified endpoints and source evidence in hosted Spanner, and tenant/permission negative controls pass. Record actual pack files, hashes, event counts and query receipts before claiming readiness. Keep historical R01 measurements separate from this expanded bundle.

## Execution order after Fable review

1. Prove Procurement and HR first. Procurement owns the approval and its employee-reference link; HR owns the employee and dated status. Declare the dependency and pin both versions. Use tenant-scoped, source-issued employee keys. Load an approval, employment change, unrelated employee and a same-ID employee in another tenant. Verify normal composition, eligibility, ingestion, link materialization, authorized traversal and source citations on hosted Spanner. For the HR-restricted caller require zero protected employee identifiers, status values or citations in the response, including link endpoints. Record the authorization mechanism actually tested.
2. Extend to eight only after the feasibility check. For each of the six links record its owning pack, stable key at each endpoint, direction and dependency version; check the dependency graph for cycles. Assign one canonical owner to each shared identity, distinguish security subjects from authenticated callers and document any alias resolution. Pin PDLC and record any fixture changes separately. For dated facts specify the event time and as-of time. Multi-hop queries need their own execution evidence; until verified, label them routing-only. If composition, eligibility or access control fails, record the blocker and withhold full-profile acceptance.
3. Freeze pack hashes first, then collect independent questions, then freeze synthetic seeds, then adjudicate labels. Timestamp each freeze. Keep the answer key out of provider inputs. Report everyday coverage from existing versus new packs and actual versus reconstructed requests.
4. For each repetition restore equivalent isolated tenant state and fresh conversation state. Verify idempotent ingestion and reconcile accepted event, projected record and edge counts. Wait for projection to reach the pinned input checkpoint with a bounded timeout. Save the Spanner verification queries, tenant binding, consistent read timestamp and a hash of sorted fixture rows. Require matching starting-state hashes across repeats, positive source evidence and zero forbidden rows or citations. A vocabulary or permission mismatch between providers is a reported limitation. Keep pending-pack tests in a separately labelled profile.

The [eight-pack Fable review](decision-question-reviews/fable-eight-pack.md) is the source of these amendments. Its verdict applies to the earlier draft. In its [second review](decision-question-reviews/fable-eight-pack-round2.md), Fable accepted starting the two-pack feasibility check. Step 2 governs full-profile eligibility. The switch-purchase approval example is single-domain Procurement.

## Sampling

Start with 80 distinct workplace situations across the eight business domains listed above. Use two separately reported groups of 40. This is a starting budget, not a statistical guarantee.

- Everyday use: sample situations from permission-cleared, de-identified requests if available. Otherwise have domain practitioners describe recent tasks in their own words and mark these as reconstructed. Record provenance and the sampling window. Synthetic-only results cannot establish real traffic frequencies.
- Hard cases: deliberately include plausible near misses, ambiguity, two simultaneous requests, cross-pack evidence, context-dependent follow-ups, and out-of-catalogue questions. Include each pack as a primary contributor and exercise the explicit business links below and report the domain combinations actually covered. Keep patchy coverage visible.
- Across both groups, mix precise IDs with names and descriptions, short chat with fuller requests, business shorthand with explicit wording, and ordinary typos with clean text. Add language variants only where they reflect actual users. Record counts by pack, role, style, conversation length and task type. Avoid manufacturing every combination.
- Add paired variants to the 80 situations. Change wording while preserving the task, or keep the same nouns and change the task. Count variants as one scenario family for splitting and uncertainty. Keep whole conversations and variants together. Freeze an independently written holdout before tuning any provider.

## Example situations for authors

| Situation | Example request | What the case distinguishes |
|---|---|---|
| Procurement asks about a purchase | “Who gave the go-ahead for those replacement switches?” | Approval despite different vocabulary. With multiple matching purchases, ask which one. |
| Incident responder follows up after an outage | “Did service recover before support closed the customer ticket?” | Compare the linked Incident Operations recovery time and Support ticket closure time. |
| Sales manager asks about a commitment | “They said they’d sign once the export fix shipped. Did it?” | The previous turn must identify the customer or deal. Label which evidence ties the promise to the release. |
| Developer knows one fact and asks about another | “I know the review passed. Did the tests ever go green?” | Review is mentioned, but the requested evidence is the test outcome. |
| Operator has only a number | “Can you check 42?” | Ask for context if several eligible records could match. Pair with the same turn following an unambiguous reference. |
| A clear request has no evidence | “Was a waiver signed for this order?” | The question may be routable even if the fixture contains no signed waiver. |

## Label and verify

Authors see realistic work scenarios but do not see pack keywords, provider prompts, model outputs or held-out questions from other authors. Two reviewers independently mark the required tasks, any interchangeable intent IDs, domains inferable from wording, domains requiring supplied history, domains revealed only by stored evidence, and whether the right action is search, clarify, flag cross-domain or unsupported. Retain disagreements and adjudicate before running models. Specify when a real task has no named intent in the current packs.

Run every candidate with identical permitted inputs and choices. Score question-only and question-plus-history separately. Report missed required tasks, extra selections, all-required-intents accuracy, false cross-domain flags, correct clarification, and per-pack counts. Report everyday and hard-case results separately; show uncertainty at scenario-family level and flag small groups. Score domain detection only for systems that return a domain decision.

For downstream checks, pin the tenant, pack versions, fixture records, required and forbidden evidence IDs, and permissions before querying hosted Spanner. Include eligible, ineligible and missing evidence controls. Compare actual citations for the same questions with each routing option. Label unseeded scenarios routing-only. Treat small pack-level samples as descriptive. Apply the fixed stopping rule below.

## Independent review decisions

[Fable](decision-question-reviews/fable.md) and [AGY Neon High](decision-question-reviews/neon.md) reviewed the original design separately. Both requested changes before authoring. The following rules govern the first comparison.

- Preserve the observed mix in the everyday sample and report original versus reconstructed requests separately. In the 40 hard scenarios require at least 24 intent-bearing families across the eight packs. Include ordinary exact-keyword requests as well as paraphrases. Keep illustrators, examples and near-copies out of the holdout; blind variant writers too. After freezing, count distinct catalogue keyword matches and report results for zero, one and multiple matches.
- Split each group into 20 development and 20 holdout families before tuning. Publish the split manifest. Give each system the same permitted text and catalogue, one development tuning pass and frozen settings. Record what the installed keyword matcher actually accepts. Report unavailable outputs separately; evaluate any added mapping or history wrapper as a separate configuration. Pin versions and run three repetitions on identical inputs for variability.
- Grade routing only on observable wording and supplied history. If ambiguity depends on duplicate database records, grade its resolution in the hosted search test. Reviewers record independent agreement per field and allowed actions before adjudication; version any later label corrections. Partial intent matches count toward per-intent recall but fail exact-task grading. Include select-nothing and most-frequent-intent baselines.
- Primary measure is family-weighted exact intent set with permitted history, with all required tasks present, interchangeable IDs accepted and no extras. Report everyday and hard strata separately, paired family-level differences and 95% bootstrap intervals. Report positive-intent recall, precision and correct abstentions separately. Seed at least half of each group in Spanner; pin identical retrieval settings and compare required and forbidden citations.
- Stop after the frozen 80-family pilot. Report inconclusive comparisons; do not keep adding questions until a preferred model wins. For a recommendation to advance a candidate, propose a five-percentage-point gain in exact intent score on the hard group, a paired interval excluding zero there, and no observed loss on everyday exact intent or seeded citation quality. Treat these as proposed evaluation thresholds. Record agreed latency and cost ceilings before unblinding; without ceilings, report measurements and defer adoption. Any larger confirmatory study gets a new frozen sample and plan.
