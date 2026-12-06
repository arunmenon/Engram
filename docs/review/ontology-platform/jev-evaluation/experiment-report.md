# Engram decision-model experiment report

## Eight-domain experiment at a glance

The 80-family provider comparison is complete. On 40 unseen original questions, Jev identified the complete pack-task set on 28 and the exact ontology set on 19. OpenAI Decisions scored 4 and 22 respectively. Engram's native keyword matcher participates in the task comparison. Generic intent categories have no separately reviewed answer key in this experiment. A constant empty task set beats every model on everyday held-out views (95% exact); the challenging comparison is more informative for useful task detection. All four hosted Spanner replays are complete and cleanup is verified. Keep the existing retrieval default while testing proposed routing decisions in shadow mode.

| Product question | Evidence |
|---|---|
| Can Procurement and HR share a graph with tenant and user permissions? | [Restricted reader checks](feasibility/hosted-reader-check.json), [same IDs across tenants](eight-domain/hosted-equal-bundle-isolation.json), [reduced pack bundle](eight-domain/hosted-reduced-bundle.json) |
| Which domain and task did each candidate select? | [Held-out routing comparison](#held-out-routing-results), [per-question misses](eight-domain/holdout-original-question-diagnostics.json) |
| Can Engram execute the decision and find the evidence? | [Hosted replay and endpoint limits](#model-directed-retrieval-on-hosted-spanner) |
| How would this fit the product? | [Retrieval slices](#how-the-hosted-replay-maps-to-implementation), [proposed integration](#proposed-integration-of-three-retrieval-signals) |
| How much did the providers cost? | [Measured usage and cost reconciliation](eight-domain/final-provider-cost.json) |

## Original pilot and study plan

When a user phrases a request in their own words, can a decision API identify the relevant domains and tasks, and does that lead Engram to better supporting records? The completed pilot measures understanding of wording. The proposed eight-domain experiment adds tenant controls, conversation context and citation checks on hosted Spanner.

| Evidence | Completed | What it establishes |
|---|---|---|
| Historical R01 hosted retrieval | 500 accepted synthetic events across 60 sessions; 40 artifact turns and 28 session-backed generic turns | A starting dataset and observed retrieval behavior. Some pack evaluations remained pending. The sandbox was released. |
| Local matcher and live Jev | 44 synthetic questions with frozen judgments | Classification behavior before any graph read |
| OpenAI Decisions | One separate synthetic request, three predicates | Endpoint access and multi-domain output shape |
| Eight-pack comparison | Plan reviewed; two-pack feasibility check pending | Provider selection, tenant isolation and citation improvements await execution |

[Historical R01 setup and retrieval limitations](historical-r01.md) · [Full eight-pack design](../decision-question-design.md)

## How the pilot was assembled

Forty R01 turns span software delivery, incident operations, procurement and sales. Four controls add ambiguous, unsupported and cross-domain requests. Conversations stayed intact when splitting 30 development and 14 held-out questions. Authors had seen the questions; holdout means thresholds stayed frozen. The provider received only the current wording, including for follow-ups. Reviewers distinguished domains knowable from the wording from domains revealed only by stored evidence. One holdout question lacked a wording-level domain label.

[Question-by-question text, split, expected domains and labels](reviewed-routing-key.jsonl) · [Label review](label-review.md) · [Pack intent catalogue](eligible-intents.json) · [Pre-run input hashes](reviewed-inputs.sha256)

## Where each implementation was connected

- **Engram baseline.** At revision 856b0a1c the experiment invoked RegistryIntents.for_artifacts on the frozen registry plus the three R01 fixture packs, then classify(question) with those packs eligible. Pack keywords produce relative weights; a nonzero intent counts as selected. The baseline returns no independent domain set. [Classifier](https://github.com/arunmenon/Engram/blob/856b0a1c/src/context_graph/domain/pack_intents.py) · [Recorded baseline](engram-baseline.jsonl)
- **TypeSafe Jev.** A standalone Python runner made one authenticated POST to api.typesafe.ai/v1/systemone per question with model jev-1.14.0, the question as state, and 14 fixed judgments (four domains, nine intents, one clarification). It checked the model and answer keys, parsed each noul score, and recorded usage and elapsed time. Credentials came from TYPESAFE_API_KEY. Graph records, answer keys and prior turns stayed out of the payload. [Exact request instructions](decision-contract.json) · [Runner](run_evaluation.py) · [Per-call observations](jev-observations.jsonl)
- **OpenAI Decisions.** A standalone POST to api.openai.com/v1/decisions used gpt-6-luna. Input was “Which purchase orders were approved by employees who have since left the company?” Three predicate questions asked whether answering required procurement records, HR employment records, and incident response records. Returned probabilities were 1.00, 1.00 and 0.09 respectively. This example used HR outside the pilot catalogue. Latency, cost and an independent raw receipt were not retained for this call. [Official endpoint](https://developers.openai.com/api/docs/guides/decisions)

Neither live provider was installed in the production retrieval path. The proposed runtime integration gives a configured adapter the permitted question context and eligible pack choices. Engram validates the returned choices and owns authorization, traversal and evidence selection. A provider error, refusal or timeout needs its own outcome. Detection of multiple domains does not establish that cross-domain traversal succeeds.

## How answers were graded and what happened

The pilot chose domain and intent judgments at 0.70. Several domains flagged cross-domain; one selected search. With none selected, clarification could be triggered by a clarification judgment or domain uncertainty, otherwise the result was unsupported. A named-intent match accepted a nonempty subset of allowed alternatives with no extra selection, or an empty prediction for an empty label. That rule cannot establish that every distinct task was recognized. Two weakly described catalogue entries were excluded from the primary intent score; the full nine-intent result is retained.

| Measure | Development | Held out |
|---|---:|---:|
| Jev exact wording-level domain set | 27/30 | 13/13 scorable |
| Jev exact set on cross-domain wording | 1/1 | 3/3 |
| Seven-intent score, Jev / Engram | 18/30 / 23/30 | 9/13 / 9/13 |
| Full nine-intent score, Jev / Engram | 14/30 / 23/30 | 10/14 / 9/14 |

Of 43 primary intent cases, 34 expected no named intent. Both systems got 5/9 positive cases correct. Engram got 27/34 empty-label cases correct and Jev 22/34. Always selecting nothing would score 34/43. Four cross-domain cases and this imbalanced intent mix are inadequate for choosing a provider. Jev completed all calls, median 289 ms, with 33,427 input tokens and calculated input cost USD 0.001404. The pilot plan review cost USD 2.10 separately.

[Scoring rules](scoring-contract.md) · [Scorer](score_evaluation.py) · [Per-question dispositions](scored-cases.json) · [Machine-readable totals](score-summary.json)

## Next experiment and publication gates

First prove a Procurement approval linked to an HR employee on hosted Spanner, including dated status, restricted access and a same-ID record in another tenant. Then expand the primary tenant to eight domains, adding Customer Support, Finance, HR and Security to the original four. Compare an equal-bundle isolation tenant and a reduced-bundle availability tenant. Freeze pack hashes before independent authors write questions. Prepare synthetic records and expected citations, then freeze the reviewed labels. Run 40 everyday and 40 hard scenario families, 40 development and 40 held out. Keep variants together, use the same permitted inputs for each system and report question-only versus history-aware results. At least half of each group requires hosted evidence. The full plan specifies exact grading, repetitions, uncertainty, expansion gates and decision criteria.

For each completed stage append the exact SHA, manifest and pack versions, tenant profiles and permissions, accepted seed counts and readiness, provider request contracts and versions, timeouts, costs, errors, per-family predictions, source/citation IDs, Spanner query receipts, negative controls and cleanup receipt. Publish sanitized synthetic evidence. Preserve earlier runs for comparison. Leave missing measurements explicit. The full provider comparison, runtime adapter implementation, and eight-pack Spanner outcomes remain pending.

[General design review by Fable](../decision-question-reviews/fable.md) · [Neon review](../decision-question-reviews/neon.md) · [Eight-pack critique](../decision-question-reviews/fable-eight-pack.md) · [Fable feasibility sign-off](../decision-question-reviews/fable-eight-pack-round2.md)

## Reproduce the completed scores

From this directory run `shasum -a 256 -c reviewed-inputs.sha256` then `python3 score_evaluation.py`. Scoring uses the committed observations and requires no provider account. The live runner intentionally creates a new observations file exclusively; use a separate run directory for a new experiment and retain the original. Replaying historical hosted R01 also requires the retained fixture archive and a fresh sandbox.

## Hosted Procurement–HR projection check

On integration revision 48a35307, the first attempt rejected four events because both fixture packs omitted required payload contracts. After declaring those contracts, the batch ingestion API accepted all four synthetic events. The projection worker produced one APPROVED_BY edge in hosted Spanner. The runner used a synthetic authenticated principal injected in the test application. This check covers ingestion and stored projection; named-pack eligibility, dated retrieval with citations, restricted-reader policy and cross-tenant same-ID verification remain open. See the [runner](feasibility/run_hosted.py), [corrected pack manifest](feasibility/composition.json) and [hosted read and cleanup receipt](feasibility/hosted-projection.json).

## Hosted search after eligibility evaluation

To isolate the two business packs we used core, Procurement and HR; the earlier projection-only run also loaded the default frozen PDLC dependency bundle. On the same engine revision a fresh leased sandbox accepted the four events, passed the Procurement evaluation (F1 1.0), and reported no pending packs. HR declares no retrieval intent and was outside the automatic pack evaluation set. With a synthetic API principal the ordinary artifact query “Who approved APR-42 and when did the employee leave?” returned exactly the approval dated November 2 and employee EMP-21 with departed status effective November 3. Both source event IDs matched the input; unrelated EMP-22 was absent. Cleanup was verified. This exercises an identified approval; enumeration across all purchases, restricted access and cross-tenant same-ID controls remain unverified. [Hosted search response and evaluations](feasibility/hosted-search.json)

## Frozen 44-question OpenAI replication

All 44 synthetic questions and the 14 original judgment instructions were sent unchanged through OpenAI Decisions as predicates. The model was gpt-6-luna. This run used the original wording-only labels and thresholds. OpenAI identified the complete domain set on 28/30 development and 12/13 scorable held-out questions. Jev scored 27/30 and 13/13. On cross-domain wording, OpenAI recognized 3/4 and Jev 4/4. OpenAI's primary seven-intent scores were 23/30 and 9/13, matching Engram’s aggregate results. No provider selection follows from the small, negative-heavy sample. OpenAI reported 106,406 uncached input tokens; calculated cost USD 0.01064 and median request latency 342 ms. The model made no graph reads.

[Request runner](run_openai_baseline.py) · [Per-call observations](openai-baseline-observations.jsonl) · [Individual grades](openai-scored-cases.json) · [Score summary](openai-score-summary.json). Reproduce grades offline with `python3 score_evaluation.py --provider openai`.

### Remaining tenant prerequisites

The configured hosted sandbox pool has one registered database. The allocator derives its tenant ID from the pool ID, so two successive leases from this pool cannot prove isolation between simultaneously populated tenants. The artifact search route filters evaluation-pending packs; the principal type exposes API/admin roles and no per-principal HR grant. Identify an authorized second tenant binding and the deployed principal-level grant mechanism before treating the two controls as passed. Related ownership: issues #43 and #49. Eight-pack expansion remains gated.

### Slice acceptance ledger after the frozen comparison

| Slice | Evidence obtained | Still required for this experiment |
|---|---|---|
| R01 | Historical 40-turn Spanner baseline and 44 frozen routing controls | Preserve alongside new receipts |
| R02 | Labelled 44-question comparison and a reviewed sampling plan | Independent authors, reviewed labels, frozen 80 families and adoption thresholds |
| R03–R06 | Hosted dated approval query and positive procurement evaluation | Individual eligibility, scoped identity, truncation and invalid-evaluation controls on the final candidate |
| R07–R08 | Bounded synthetic standalone provider requests | Policy enforcement, typed errors and partial/empty diagnostics through the candidate runtime |
| R09 | Jev and OpenAI per-question observations on the same input contract | Configurable runtime adapter, permission-aware catalogue and fresh-set evaluation |
| R10 | Positive cross-pack approval link with two source citations | Single-domain containment and forbidden traversal checks |
| R11–R15 | Outside this routing experiment | Track reranking separately |
| R16 | Pilot timings, cost and classifications | Paired comparison with history, evidence quality, failures, cleanup, and recommendation |

[Issue 43](https://github.com/arunmenon/Engram/issues/43) documents an earlier authenticated two-database test with *different bundles*. Its retained records do not establish the equal-bundle HR control. [Issue 49](https://github.com/arunmenon/Engram/issues/49) explicitly lists within-tenant HR visibility as a design follow-up. The tested principal supports tenant-level API/admin roles. A second credential with the same API role would therefore provide no independent restricted-HR oracle. A pending-pack filter is tenant-wide and cannot stand in for a user-specific denial. An actual restricted-grant deployment or a separately scoped authorization implementation is a prerequisite for this acceptance claim.

### Collection question without an approval ID

A fresh hosted fixture included five accepted events, two approvals and two employees. PO-42 qualified (its approver later departed); PO-43 did not (its approver remained active). Both approval links existed and Procurement evaluation passed. The ordinary artifact API recognized the approval intent on “Which purchases were approved by employees who later left the company?” but discovered zero starting records and returned zero nodes with HTTP 200. The exact-APR-42 positive control in the same run returned both required source events. This localizes the first observed gap to finding starting records for this fixture; it does not establish whether date filtering would work if all candidates were supplied. This run used the installed keyword matcher. Preserve this as a downstream product limitation independent of the Jev/OpenAI classification scores. [Requests, source IDs, responses and cleanup](feasibility/hosted-enumeration.json)

### Did the tied intent scores hide complementary strengths?

Using the original seven-intent scorer, Jev and OpenAI passed exactly the same nine held-out cases. Engram shared eight of those successes, passed one case the APIs missed, and missed one they passed. Both disagreements expected an empty named-intent set. The three systems agreed on all three held-out cases requiring a named intent, including the one all missed. In development, both APIs recognized the named task in “what triggered the 502 error burst and how was it fixed?” when the matcher missed it. Only the matcher passed “Which pull request ... implements PAY-610?” These cases support testing complementary behavior on fresh families. They cannot select a fallback policy on their own. [Paired outcomes for all 43 scorable cases](paired-intent-outcomes.json)

### Two-database isolation verified

On integration 48a35307, two databases on the same hosted Spanner instance served the same core, Procurement and HR bundle simultaneously. Both contained APR-42 linked to EMP-21 with distinct synthetic source events. The authenticated dispatcher returned departed for tenant A and active for tenant B. Both results cited exactly their own two source events. Each tenant passed its Procurement evaluation before query. Both cleanup checks passed. For B, the previous bundle digest was restored with its ownership epoch advanced from 2 to 4; existing clients pinned to epoch 2 require a refreshed binding. This supersedes the earlier second-database prerequisite. Within-tenant HR permissions remain open. [Run evidence](feasibility/two-database-receipt.json)

### Within-tenant reader check on draft PR 173

Two authenticated credentials queried the same hosted tenant through the dispatcher. The HR + Procurement grant saw both records and citations. The Procurement grant saw APR-42 and its approval citation; the serialized response excluded EMP-21, the departure status and the HR citation. A direct employee seed received 403. Repeating the query with the first credential returned both records again. Sandbox cleanup passed. This proves the synthetic artifact-route case on the draft candidate. Other tenant data endpoints deny restricted credentials. Production rollout and independent review are pending. [Responses and candidate SHA](feasibility/hosted-reader-check.json) · [Draft implementation](https://github.com/arunmenon/Engram/pull/173)

### Initial eight-pack definition freeze

The [manifest](eight-domain/manifest.json) pins all nine source hashes (eight business packs plus core), the resolved bundle and reader implementation revision. The composed registry accepts all six intended relationship endpoint pairs, and each has a projection rule. The interface permits open tickets, unpaid invoices and grants that have not been revoked. This is schema-level verification; seeded records, eligible evaluations and hosted traversal receipts for the full bundle are pending. If a fixture definition must change, preserve this first freeze and document any authoring or scoring consequences. Independent hard-case authoring uses separate development/holdout briefs containing business scenarios and no catalogue keywords. The everyday group requires documented provenance.

### Independent review of the reader grant

Fable requested changes on PR 173. The previously published hosted acceptance proves the specific Procurement–HR case on its recorded SHA. The reviewer identified broader questions about principal presence, read filtering before limits and hydration, mixed-owner data, grant semantics and regression tests. Re-review and exact-revision verification are outstanding. [First-round review](feasibility/fable-reader-review.md)

### Challenging question authoring

Two separate AGY Neon author sessions produced 20 proposed synthetic scenarios each. Each split contains eight single-domain, eight two-domain, two three-domain and two control scenarios. Every scenario includes a question, a paraphrase and a variant that changes the task. A structural check found 40 distinct primary question texts. Independent grading, semantic checks for overlap across splits, and verification against the hosted records remain pending. Author category tags are provisional and must stay out of model inputs. The [authoring receipt](eight-domain/challenge-authoring/receipt.json) identifies the original prompts and responses by content hash.

### Restricted reader with one result slot

On hosted Spanner at runtime revision `406ff8e7`, the same employee had two synthetic links. The unrestricted storage read selected an approval. With the read restricted to employee records, the single result slot returned the other employee. The fixture exercises the storage adapter directly with controlled links. In the same run, four authenticated HTTP checks verified the two principal scopes on normally ingested records. The lease was released and cleanup verified. See the [bounded-read receipt](feasibility/hosted-bounded-read.json).

### Can the tenant answer the independently authored questions?

A development-set check surfaced a distinction that matters for grading. In dev-12, the question asks whether a $74,000 invoice exceeds an authorized purchase order by $12,000. The frozen Finance and Procurement packs can represent the invoice amount, the order identity and their link. The Procurement purchase-order event has fields for order ID, supplier and issue date. It has no structured order ceiling or executed amendment. The two-domain routing decision can be graded. Finding both records alone cannot establish authorization for the extra $12,000.

Likewise, dev-13 asks who held delegated signing authority. A dated approval can link to an employee, but the frozen HR employment event represents status and effective date. It lacks a delegation grantee and delegation interval. An answer asserting the approval was invalid would need additional evidence. These are pre-scoring observations on the development set. Preserve the independently authored questions, label partial evidence explicitly, and count only verifiable claims in hosted citation tests. A scenario author's background paragraph is unavailable to the retriever unless independently represented in the input fixture.

### Independent reader review, round two

Fable conditionally accepted type-level isolation for the hosted feasibility experiment at `1506f17b`. The difference from the hosted runtime `406ff8e7` is solely `tests/unit/test_tenant_dispatch.py`. The second condition remains material: synthetic procurement approval events contain an employee ID by design, although the projected approval and recorded buyer response omit it. The experiment can claim the checked artifact response concealed the HR record and identifier. It cannot claim property-level protection of stored event payloads. Before expanding to the eight-domain profile, explicitly audit the permitted fields and citations at each exposed surface. The [original verdict](feasibility/fable-reader-round2.md) records the production limits and USD 0.6563058 review cost.

### Eight-domain hosted topology control

The eight business packs and their core dependency ran together in one leased Spanner database. Fifteen synthetic events went through the batch ingestion API. The projection worker produced all six declared cross-pack links, including an invoice linked to its purchase order and a support ticket linked to an incident that references a deployment. The [hosted receipt](eight-domain/hosted-topology-receipt.json) lists actual endpoints, the bundle and seed fingerprints, and verified cleanup. This control establishes graph construction. It does not establish that a user's question will return the links or cite the right events. The 18 retained R01 baseline files and four reviewed regression-input files also passed their checksum comparisons.

### Decision request parity preflight

The [experiment payload builder](eight-domain/decision_payloads.py) uses the same question, permitted prior turns and eligible predicate instructions for Jev and OpenAI Decisions. For Jev it emits the previously exercised `state` and named `noul` questions. For OpenAI Decisions it emits `input` and named predicate questions. A local check compared the resulting texts, predicate names and instructions for all 40 challenging questions in both history modes (80 matching request pairs). No provider calls or model scores were involved. The code receives the authorized catalogue from its caller; authorization of that catalogue remains a separate check.

### Cross-pack search through the artifact API

On the eight-domain hosted Spanner fixture, all six ordinary API queries found the expected linked record, returned the expected relationship and included both pinned endpoint source-event citations. Each query included a business ID. The requests supplied no intent or seed override. These are lookup controls, separate from the blind natural-question comparison. Seven pack evaluation reports passed and the runtime reported zero pending packs. HR records were retrieved by two of the controls, but no separate HR evaluation report was emitted. Cleanup was verified. The [search receipt](eight-domain/hosted-search-receipt.json) includes per-question citations and returned edges.

The reason HR has no separate report is visible in `packs_needing_eval` in `src/context_graph/ontology/evaluation.py`. The runtime selects business packs that declare retrieval intents. This HR pack supplies employee records and a business-ID pattern but declares no intent of its own. Seven business packs have intent evaluations. HR remains an eligible domain and supplies evidence across domains. The seven reports therefore represent the runtime gate as designed. Direct HR-only question quality is a separate benchmark obligation.

### Reduced-bundle availability control

With Procurement and HR enabled on hosted Spanner, the authenticated approval question found APR-42 and its employee. Asking about invoice INV-42 in the same profile returned zero records and did not select the Finance invoice intent. This checks Engram retrieval when the Finance pack is absent. Provider-side selection against this profile still requires the blind comparison. [Hosted reduced-profile reads](eight-domain/hosted-reduced-bundle.json).

### Family-level scoring preflight

The [paired scoring function](eight-domain/family_scoring.py) compares complete allowed intent sets, counts a failed call as incorrect even on an abstention question, and rejects unpaired observations. Each scenario family receives equal weight after averaging its variants and repeats. A controlled test gave one family three identical observations and another one observation. Winning the first and losing the second produced a zero paired difference. The paired percentile interval resamples families 10,000 times with seed 20261205. This is a scoring-method check with invented observations and contains no candidate performance result.

### Choice lists by reader and evaluation state

Using the eight-pack registry and Engram's installed artifact intent selector, the experiment generated 23 available predicates for the unrestricted fixture principal (8 domains, 14 intents, and clarification). The Procurement-only principal received three choices: Procurement, the approval intent and clarification. With Finance pending, the full profile had 21 choices and omitted both Finance and its invoice intent. An empty grant yielded only clarification. This local [profile preflight](eight-domain/profile-options-check.json) tests construction of outbound choices given an already authenticated principal, its bound registry and a known evaluation state. It made no remote decision calls.

### Equal-bundle isolation, first eight-domain attempt

Two concurrently bound databases ingested the same business IDs with different source events and employee status. Both completed their configured pack evaluations. The first tenant's authenticated artifact search for APR-42 returned HTTP 504 before any result comparison. This attempt supplies a timeout observation and no positive isolation verdict. Tenant B fixture cleanup and restoration of its prior bundle were verified. The follow-up preserves the discovery status and, only on timeout, separately records a request with an explicit approval ID and intent. A successful explicit lookup cannot erase a discovery timeout.

### Blind split audit before scoring

AGY Neon independently compared the 20 proposed development families with the full held-out proposal set. It flagged 17 overlapping development families, one borderline family and two distinct families. For example, different freight customer names masked the same first-response SLA dispute. The [audit](eight-domain/challenge-authoring/semantic-overlap-review.json) records each disposition. The original split is excluded from comparative scoring. Keep the held-out questions fixed and replace the 18 affected development proposals. The fresh author gets abstract exclusions without held-out question text or model results. Require another family-overlap and domain-balance check before accepting replacements.

The [comparison schedule](eight-domain/comparison_schedule.py) gives each accepted family a primary question, a paraphrase and a changed-task variant. Across two history modes and three repetitions, 80 accepted families would yield 1,440 observations per candidate for the main profile. Practice and held-out phases are separate, and candidate order is reproducibly shuffled within each comparison. This is a schedule size calculation, not evidence of provider calls or an approved cost ceiling.

### Equal-bundle isolation, repeat result

The repeat passed on two hosted databases. Both tenants used all eight business packs and the same approval and employee IDs. With normal discovery, the authenticated question “Who approved APR-42?” returned HTTP 200 for both. Tenant A saw its employee as departed and Tenant B saw its employee as active. Each response contained its own two expected event citations. Neither included any event from the other tenant. Both databases completed verified cleanup. This establishes isolation for the observed case. The earlier timeout remains a separate availability observation. [Both reads and cleanup](eight-domain/hosted-equal-bundle-isolation.json).

### Repeated ingestion and direct record reads

The same 15 events were submitted twice through the hosted ingestion API. Two strong Spanner snapshots showed 15 ledger entries, 27 graph nodes and 32 edges before and after the second submission. Node and edge property hashes also matched. One record per business domain then returned its expected source event through an explicit-ID artifact API lookup, including the HR employee. This proves each domain has a queryable seeded record in this fixture. It measures direct lookup, independently of discovery from question wording. [Snapshot timestamps, hashes and eight citations](eight-domain/hosted-repeat-ingestion.json).

### Replacement development proposals

A separate author returned all 18 requested replacements without receiving the held-out question texts. Combined with the two retained development cases, the proposed split contains eight single-domain, eight two-domain, two three-domain and two control cases by author designation. All 40 primary texts are unique across splits. The [revised proposals](eight-domain/challenge-authoring/proposed-dev-v2.json) remain provisional pending semantic re-audit, schema-backed citation checks and independent labeling.

### Candidate request and receipt rehearsal

The experiment [question-view selector](eight-domain/question_views.py) produced three variants in two history modes for each proposed challenging family. With the revised development set, 120 scheduled inputs reduced to 84 distinct texts; the held-out set produced 96 distinct texts across its 120 inputs. Questions without supplied history have identical text in both modes. Report history gains on cases with actual prior turns as well as the full paired set.

The [research transport](eight-domain/provider_observation.py) uses fixed provider endpoints and model IDs. Each serialized request must match a frozen request hash before the transport opens a connection. In controlled tests for each provider, a successful response returned the expected probability, a simulated 429 produced an explicit failure without logging the response body, and a modified question opened zero connections. These tests measured no live provider latency or cost.

### Combined-candidate retrieval regression check

The [reader PR](https://github.com/arunmenon/Engram/pull/173) and the [provider-policy](https://github.com/arunmenon/Engram/pull/171) and [channel-outcomes](https://github.com/arunmenon/Engram/pull/172) PRs were still open. To verify their changes together, an isolated checkout of `1506f17b` received the diff from their common base `48a35307` to the stacked R08 tip `856b0a1c`. The resulting Git tree was `342c2c8caf873747f040731d5fe9e3a024dbebaa`. No branch was merged.

On that tree, 116 tests passed across the tenant dispatcher and catalogue, artifact route, exact seeds, PDLC retrieval, timeouts, provider policy and channel outcomes. A further 22 artifact seed-mode and evaluation tests passed, including invalid selection, failed evaluation despite a passing average, and legitimate empty answers. Total 138 local tests. This demonstrates compatibility on these paths. Hosted results elsewhere in this report identify their own runtime revisions. The model experiment remains a separate caller; running it does not authorize a hosted model inside Engram search.

The second independent [split audit](eight-domain/challenge-authoring/semantic-overlap-v2.json) classified 15 development families as distinct, four as borderline, and one as overlapping. Five further replacements are being authored. The held-out scenarios remain fixed throughout.

For those 20 held-out scenarios, an independent fixture author supplied [103 proposed source events](eight-domain/family-seeds/holdout-proposals.json). All passed the frozen event types' payload contracts and resolved their local citation references. Nineteen families have both required and forbidden evidence IDs. The author's suggested evidence scopes were three fully covered, sixteen partially covered and one routing-only. Semantic review and actual hosted ingestion of these 103 events are pending. Two reviewers are independently preparing routing labels against the fixed proposals before any model scoring.

### Independent labels for the challenging holdout

Two independent Codex reviewers graded 20 families, each with three question variants and two history modes. Both had the frozen catalogue and synthetic fixture proposals, with no provider predictions or other reviewer's labels. They agreed on all four graded fields for 104 of 120 observations. Exact agreement by field was 112/120 for the required domains, 112/120 for the action, 108/120 for complete acceptable intent sets, and 120/120 for domains represented in the family's required fixture evidence. These 120 rows belong to 20 families. The 16 differences were forwarded for adjudication. For example, one reviewer considered Sales necessary to check a ticket SLA while the other assigned only Support. [First labels](eight-domain/labels/holdout-a.json) · [Second labels](eight-domain/labels/holdout-b.json) · [Disagreements](eight-domain/labels/holdout-agreement.json)

### Multi-intent coverage check before scoring

In the provisional adjudicated holdout, 10 of 20 primary questions require at least one named intent; none requires two separate named intents. One paraphrase requires both causal reasoning and linkage. A question may span domains while still requesting just one task. This split can test cross-domain recognition, but currently provides weak evidence for a detector's ability to identify two independently requested tasks. Retain the fixed holdout, report this limitation separately, and check the planned 24-family positive-intent floor across the whole challenging stratum once development adjudication finishes.

The [adjudicated holdout key](eight-domain/labels/holdout-adjudicated.json) resolves all 16 original differences. The adjudicator explicitly examined the 12 families with supplied synthetic prior turns, across three variants each. None of the 36 wording-versus-history pairs required changing the expected domain, action or intent set. A model can still make more or fewer mistakes with this history, but this holdout cannot establish that it recognizes a *necessary* routing change caused by context. [Adjudication and history-specific reasons](eight-domain/labels/holdout-dispositions.json).

### Challenging questions across development and holdout

AGY Neon reviewed the five rewritten development scenarios against the fixed holdout and the other fifteen development scenarios. All five passed the task-overlap check. The reviewer observed a repeated distractor pattern in development: two questions use similar-looking IDs in different business tasks. This limits the variety of distractors. The earlier audit cleared the other fifteen development scenarios. These judgments cover separation of the questions across splits. Each question still needs an agreed answer key and retrieval evidence before it contributes to a model comparison. [Five final judgments](eight-domain/challenge-authoring/semantic-overlap-v3-response.txt) · [Earlier judgments](eight-domain/challenge-authoring/semantic-overlap-v2.json)

### Hosted retrieval on the twenty original challenging holdout questions

Engram processed 118 events including the topology controls. Seventeen questions returned HTTP 200 and three timed out with HTTP 504. Sixteen successful questions had required citations. Each returned some expected evidence and missed at least one required citation. The remaining successful question had no positive citation requirement. No successful response included a fixture-designated forbidden citation. Overall, **0 of 19 questions with positive citation requirements returned all required citations** under these settings. The hosted test resource reported verified cleanup. This measures Engram’s artifact retrieval directly, before any decision provider participates. The results establish a retrieval limitation that must be accounted for when interpreting the later routing comparison. [Per-question observations and storage receipt](eight-domain/hosted-holdout-discovery.json)

The sixteen successful positive questions returned 26 of 69 required question–event pairs. Thirteen of those incomplete responses reported `truncated=false`. Thus the traversal-limit flag alone cannot establish that an answer contains all the evidence the question needs. Re-ingesting the fixture preserved all measured hashes and counts across two read timestamps: 118 events, 236 nodes and 245 edges. Those checks verify that repeating ingestion on this fixture left the stored graph stable. The exact stage responsible for each missing citation still needs tracing.

For example, the Halcyon Freight question asks about a possible late response to a support ticket. Engram returned the ticket. The fixture also required the queue note documenting the nine-minute automated acknowledgement and the handoff describing an unconfirmed manual reply. Both were ingested, and neither appeared among the returned node citations. Even all three citations would leave the contractual deadline and proof of sending unknown. This example distinguishes missing retrieval evidence from missing source data. The receipt records the API response, so determining whether the notes lacked a graph link, escaped seed selection, or dropped out later requires a separate stage trace. [Required citations by event type](eight-domain/holdout-citation-types.json)

Inspection of the actual experiment packs identifies a modelling limitation in the Halcyon example. Both generic events are projected by the Sales pack. The note rule writes an R01Note with no business relationship. The handoff rule writes an R01Handoff and can conditionally link a deal to a software change; this fixture supplies no deal scope. Neither rule creates a relationship to the support ticket, and neither record type is listed among the Sales retrieval seeds. The support pack declares a ticket-to-incident relationship. A ticket ID mentioned in a note's text does not create a declared business edge. Therefore this fixture supplies no direct business-edge path from the retrieved ticket to its two supporting documents. Other retrieval channels and direct lookups would need their own checks. The hosted result supports diagnosing this pack/fixture limitation before attributing the missing citations to a decision model. [Projection and seed rules](eight-domain/sales.pack.yaml#L297) · [Support relationships](eight-domain/support.pack.yaml#L70)

### Challenging sample readiness after revision

The revised independent development key requires a named intent in 15/20 primary questions in each history mode. Together with 10/20 in the unchanged holdout, this gives 25/40, above the planned minimum of 24. Three development primary questions require multiple named intents. No holdout primary question requires multiple named intents, so results for that capability are exploratory. Independent labelers agreed on 35/36 revised development views before adjudication. [Adjudicated development key](eight-domain/labels/dev-v5-adjudicated.json) · [Dispositions](eight-domain/labels/dev-v5-dispositions.json).

A later reviewer, blinded to the hosted results, independently identified citations for all 60 holdout variants. Their required source set differs from the pre-run original-question key on HO-02, HO-03, HO-04, HO-13, HO-16 and HO-17. All original forbidden sets agree. The previously published Spanner counts retain the original pre-run key. The six differences require independent adjudication before interpreting variant-level citation results. [Variant evidence](eight-domain/family-seeds/holdout-variant-evidence.json).

### Shared history format selected on development data

Before held-out model scoring, the experiment selected one representation for all three candidates. A question-only input is the authored question verbatim. A history input joins prior-turn contents in order, followed by the current question, separated by newlines. Speaker roles are omitted, so this format cannot test reasoning that depends on explicit speaker attribution. The earlier role-labeled representation introduced the literal word “User”, which is also an Engram keyword for person lookup. The installed matcher scored 23/60 on question-only development variants, 10/60 with the original history wrapper and 19/60 with plain conversation text. The shared input builder reproduced all 120 corresponding raw score dictionaries. These are development diagnostics used to choose the input format. All three candidates will receive that same text in the paired comparison. [Input builder](eight-domain/question_views.py) · [History diagnostic](eight-domain/dev-matcher-history-ablation.json).

The first hosted development attempt accepted the fixture but stopped before search. A worker lag check raised TenantFenceError around the ten-minute test lease boundary. Cleanup was verified. The retry requests a twenty-minute lease through the same owned sandbox pool, within its supported limit, and preserves the worker’s tenant checks and retrieval settings.

### Hosted development retrieval

The longer lease completed. All 150 events were accepted. Re-ingestion preserved the measured hashes and counts of 291 nodes, 308 edges and 150 events; the two snapshot timestamps differed as expected. All twenty original development questions received HTTP 200. Of the nineteen with required source evidence, nine returned none of the required citations and ten returned at least one. None returned all required citations while avoiding every forbidden citation. Six successful responses contained a fixture-designated forbidden citation. The remaining question had no required positive citation. These are unassisted question-only artifact-route diagnostics; four revised variants deliberately require conversation history to resolve their references. Cleanup was verified. [Per-question development receipt](eight-domain/hosted-dev-v5-discovery.json)

Three development questions explicitly named a record or identifier to exclude, and the returned citations included the excluded side. The Security question requested grants beginning GRT-KMS-409 and explicitly excluded GRT-KMS-490. Its response cited GRT-KMS-490-DEV-SIGN, the sandbox signing key. The Support question requested customers linked to INC-8824 and excluded INC-8842; both the excluded incident and a ticket from that incident appeared among the citations. The environment question requested ENV-USW2 and excluded ENV-USE2; the latter environment’s deployment was cited. These checks measure which sources appear in an artifact response. They do not establish that an end-user answer asserted any particular false fact. A follow-up trace should distinguish how the route treats IDs in exclusion phrases during seed selection and final evidence filtering. [Original questions](eight-domain/challenge-authoring/proposed-dev-v5.json) · [Returned event IDs and fixture records](eight-domain/hosted-dev-v5-discovery.json)

### Everyday sample and spending authorization

The experiment owner authorized 40 synthetic everyday scenarios and a combined USD 5 maximum for Jev and OpenAI Decisions on resumption. Everyday results will describe simulated workplace questions. They cannot estimate real traffic frequencies. Development and holdout each receive 20 separately authored families. Provider executions share one spending ledger across splits and both providers. Cost and latency will be reported; a spend cap for research does not establish a production latency target.

The pinned artifact endpoint accepts one named intent as a query override. Authenticated pack grants and evaluation eligibility are enforced by the server. The research adapter can execute that single-intent request and records its scope as an intent override; it cannot claim strict domain containment from that parameter. A domain-only decision, several required intents or a cross-domain decision receives a routing-only outcome. Clarification, unsupported requests and failed decisions have separate outcomes. [Research mapping](eight-domain/routed_artifact_request.py) · [Artifact API](https://github.com/arunmenon/Engram/blob/1506f17b/src/context_graph/api/routes/artifacts.py#L34).

### Everyday questions on hosted Spanner

Engram's native retrieval returned HTTP 200 for all 20 everyday development questions. Every question had at least one required source event. Six responses cited all their required events, five cited some, and nine cited none. One of the six otherwise complete responses also cited an explicitly forbidden event. This leaves **5 of 20** meeting both citation requirements. A successful HTTP response alone would have counted all twenty. These observations cover the original question wording on the native discovery path. The separate comparison uses saved model decisions to measure what happens when a provider selects an intent. The sandbox receipt confirms release and cleanup. [Per-question results and read receipts](eight-domain/hosted-everyday-dev.json)

### Decision thresholds for the held-out comparison

Before the first held-out provider request, we retained the original development settings for both candidates. A domain or intent is selected at a score of 0.70 or higher. When no domain reaches that threshold, a domain score of at least 0.30 or a clarification score of at least 0.70 triggers a clarification. With no such signal the result is unsupported. Selecting multiple domains yields a cross-domain decision. The native matcher keeps its existing keyword rules. The primary intent measure compares the full selected set with the accepted sets for the question with history. We also report the question alone, domain selection, clarification and repeat consistency. No setting will be selected from held-out scores. [Decision code](eight-domain/route_decision.py)

The everyday holdout yielded 20 successful native Spanner responses. Of the 19 questions requiring positive evidence, three returned all required citations, seven returned part of the required evidence and nine returned none. One additional question had no positive citation requirement. Across all 20, zero responses contained a forbidden citation. Both everyday database leases were released with cleanup verified. [Everyday held-out evidence](eight-domain/hosted-everyday-holdout.json)

### Restricted choices

In eight supplemental live calls, both providers chose Procurement for the authorized buyer's purchase-order question, while neither selected the specific approval intent. For an invoice question both asked for clarification when Finance was unavailable to the buyer, and again when Finance was pending evaluation. With zero eligible domains Jev returned unsupported and OpenAI requested clarification. Neither selected a hidden domain. These controls exercise the research adapters with restricted catalogues. Server-side tenant and record isolation have separate hosted evidence. [Frozen controls](eight-domain/profile-control-manifest.json) · [Live decisions](eight-domain/profile-control-results.json)

### Development routing results

All 1,440 scheduled provider calls returned HTTP 200. With the supplied conversation history, the percentage selecting an entire acceptable intent set was:

| Development questions | Engram | Jev | OpenAI Decisions |
|---|---:|---:|---:|
| Everyday | 58.3% | 69.4% | 30.0% |
| Challenging | 31.7% | 61.1% | 31.7% |

Each row covers 20 families with three wordings and three runs per provider. The paired Jev advantage on challenging questions was 29.4 percentage points (95% family-bootstrap interval +17.8 to +41.7). The everyday difference was +11.1 points with an interval spanning zero (−3.3 to +26.1). These are development results. Held-out intent accuracy and the resulting source citations are separate decision criteria. [Paired results](eight-domain/dev-paired-intent.json) · [Permission, domain and keyword breakdown](eight-domain/dev-routing-outcomes.json) · [Measured latency and usage](eight-domain/dev-provider-metrics.json)

Choosing the right domain set and producing a fully correct routing decision gave different results. With history on everyday development questions, OpenAI chose the exact domain set in 132/180 observations and Jev in 119/180. Requiring the domain set, every intent and the next action together yielded 36/180 for OpenAI and 82/180 for Jev. For challenging development questions the domain counts were 96/180 and 93/180, respectively, while the combined counts were 21/180 and 58/180. Each denominator represents 20 independent families with three wordings and three repeats. Engram's current matcher exposes intent scores only, so a domain or action percentage for it would require an additional mapping.

Across the development calls the estimated standard token charges were USD 0.0283 for Jev and USD 0.2764 for OpenAI. With conversation history, measured median/p95 end-to-end call times were 298/346 ms for Jev and 383/770 ms for OpenAI. These are client observations from this run and standard-rate estimates from reported tokens. The primary comparison excludes the separate restricted-profile controls. [Usage and latency](eight-domain/dev-provider-metrics.json)

### What the held-out questions can establish

On the original wording with history, 9/20 everyday and 12/20 challenging held-out families require multiple domains. A cross-domain question can still ask for just one task, such as tracking an invoice back to its purchase order. In this primary view, zero held-out families require two named intents simultaneously. Only 1/20 everyday and 10/20 challenging held-out families require at least one named intent across every accepted answer. High exact-intent scores on the everyday set can therefore reflect correct empty predictions. Read the separate positive-label precision, recall and abstention counts alongside exact accuracy. Multi-intent reliability on new families needs separate evidence before adoption. These counts describe the original wording; changed-task variants are scored independently in the full tables. [Coverage counts from adjudicated labels](eight-domain/primary-question-coverage.json)

### One question from the comparison

In the first challenging development family, the prior conversation identifies two support tickets. The user then asks which incident ID each support escalation record shows and whether the IDs are the same. A support record already contains that reference, so the adjudicated route is Support with the escalation intent. On the original wording with history, repeat zero, Engram’s matcher selected escalation. Jev selected Support and escalation and requested search. OpenAI selected escalation too, but requested a cross-domain route through both Support and Incident Operations. All three therefore earn the same intent credit here. Only Jev also matched both the expected domain set and action among the two providers. This illustrates how mentioning a second domain can prompt an unnecessary route even when the question can be answered from one pack. [Synthetic scenario](eight-domain/challenge-authoring/proposed-dev-v5.json) · [Decisions and gold labels](eight-domain/dev-observations.jsonl)

On the 40 original development questions with history, using the first call per provider, Jev selected an exact accepted intent set on 26. Of the 14 misses, eight added an unnecessary intent, five selected no intent and one selected a different combination. For example, the HR question about a specific employee's active status triggered the named status intent at 0.74, while the reviewers expected a direct lookup. The Sales commitment question scored the required commitment-delivery intent at 0.57, below the 0.70 selection threshold. These observations explain the immediate scoring decisions. They do not isolate the causal contribution of label definitions, phrasing, calibration or model choice. [All original-question misses, both providers](eight-domain/dev-original-question-diagnostics.json)

### How the intent definitions explain specific misses

For the employee-status question, the actual status instruction says “Current, non-superseded state of a decision, spec or design.” The employee record is outside those examples. For the purchase-order question, approval explicitly covers “Identify who approved a purchase and when.” Adding the separate identity intent can count the same work twice. These are examples of selecting a label more broadly than the supplied description warrants.

In the other direction, commitment delivery asks for the release that *delivered* a commitment. The Harbor Glass question asks which release Sales *lists against* a commitment. A listed release could be scheduled for the future. The frozen key accepts commitment delivery, but the two wordings leave room for a distinction between planned and completed delivery. Likewise, escalation is described as finding the incident for a customer report, while the notification question starts with the incident and asks for customers through their reports. That reverses the stated direction. These are specific hypotheses for a future catalogue revision. The frozen experiment cannot isolate their causal effect. [Instructions actually sent](eight-domain/full-profile-catalogue.json) · [Scored cases](eight-domain/dev-original-question-diagnostics.json)

### Model-directed retrieval on hosted Spanner

On ten preselected challenging development questions with prior conversation, Engram's native search ran ten times. All ten responded, six reported truncation, and three included an explicitly forbidden citation. None returned all required evidence while avoiding forbidden evidence. Jev produced one single-intent search the API could execute. That search was truncated and missed required evidence. Seven Jev decisions spanned domains and two named only a domain. OpenAI produced nine cross-domain decisions and one multi-intent decision, so none could be expressed as a single-intent search on this endpoint. The unexecuted decisions carry no retrieval-quality score. They show a gap between what the detector can describe and what the current retrieval API can run. All sampled decisions were reconciled to their saved provider receipts, the same business graph and the original citation key. Database cleanup was verified. [Sample results](eight-domain/hosted-routed-dev-summary.json) · [Individual requests and citations](eight-domain/hosted-routed-dev-receipt.json)

Of the nine Jev decisions the research adapter could not execute in this sample, four nevertheless matched both the expected domain set and action. Three correctly required a cross-domain route (Finance–Procurement, HR–Security and Sales–Support). The fourth correctly identified Sales and requested search but supplied no executable intent. Five of OpenAI's ten unexecuted decisions matched the expected domains and action. These counts compare domains and action only. Exact named intents and downstream citations remain separate measures.

### How the hosted replay maps to implementation

- **R02** owns the question set, task descriptions and answer key. A reverse-link question graded against a one-direction description is a catalogue question for this slice.
- **R09** owns optional domain and intent detection. A correct cross-domain flag is a valid detector outcome. Its receipt can be evaluated even when the application cannot execute the plan. The research harness uses separate provider adapters, and these calls do not constitute a shipped Engram runtime integration. [Detector issue](https://github.com/arunmenon/Engram/issues/130)
- **R10** owns server-enforced traversal within one validated domain. The single-intent override exercised here carries no domain restriction. Multi-domain execution would require a separately scoped decision about permitted paths and how results combine. [Scoped traversal issue](https://github.com/arunmenon/Engram/issues/134)
- **R11–R15** reorder eligible candidates after retrieval. The present results measure which task to run and which source events retrieval found. They supply no reranker performance evidence. **R16** can reuse these paired observations and limits for later end-to-end acceptance. [Reranking issue](https://github.com/arunmenon/Engram/issues/132)

### Which intent catalogue was graded?

The domain score compares eight eligible ontology domains. The intent score compares fourteen tasks available to the artifact retriever, including purchase approval, escalation and commitment delivery. The generic event retriever has its own eight categories: why, when, what, related, general, who_is, how_does and personalize. Some label names overlap. This experiment has no separate reviewed key for those eight generic categories. In particular, a correct approval lookup says nothing by itself about correctly detecting the temporal aspect of “Who approved it and when?” A generic-intent benchmark would require its own eligible choices, reviewed labels and scores. [Experiment choices](eight-domain/full-profile-catalogue.json) · [Generic intent definitions](https://github.com/arunmenon/Engram/blob/1506f17b/src/context_graph/domain/models.py)

On the ten everyday development questions sampled for the history-aware replay, native retrieval executed all ten and met both citation requirements twice. Jev yielded one executable search, which missed required evidence. OpenAI yielded four executable searches; one met both citation requirements, and the other three returned at least one forbidden citation. Of the remaining Jev decisions, one asked for clarification, four were cross-domain, three named only a domain and one named multiple intents. The unequal execution counts matter when interpreting the citation results. [Everyday replay counts](eight-domain/hosted-routed-everyday_dev-summary.json) · [Per-question citations](eight-domain/hosted-routed-everyday_dev-receipt.json)

### Held-out routing results

Both providers completed all 720 scheduled held-out calls apiece. The score below requires the complete acceptable pack-task set with conversation history, weighted equally across 20 families per row.

| Unseen questions | Engram | Jev | OpenAI Decisions |
|---|---:|---:|---:|
| Everyday | 56.7% | 73.3% | 11.7% |
| Challenging | 33.3% | 70.0% | 13.3% |

Jev's paired improvement over Engram was 36.7 percentage points on challenging questions (95% family-bootstrap interval +25.0 to +48.3) and 16.7 points on everyday questions (+2.2 to +32.2). On the original wording and first repeat, Jev got 28 of 40 exact: ten misses added a task and two selected a different combination. OpenAI got four of 40 exact, adding a task in 35 cases. The small number of original everyday questions requiring a named intent makes correct abstention especially influential. The full results include precision, recall, history effects, keyword counts, repeat consistency and ambiguity. These pack-task results do not establish generic-intent accuracy or citation improvements. [Paired scores](eight-domain/holdout-paired-intent.json) · [Domain and action results](eight-domain/holdout-routing-outcomes.json) · [Original-question misses](eight-domain/holdout-original-question-diagnostics.json)

Across development, holdout and restricted controls, 2,888 calls were recorded. Standard rates applied to reported usage gave USD 0.6088. Including the full reserved amount for calls without usage raises that estimate to USD 0.6163. All reservations together totalled USD 4.7652 against the shared USD 5 cap. These are estimates independent of provider billing. [Cost reconciliation](eight-domain/final-provider-cost.json) · [Holdout latency and errors](eight-domain/holdout-provider-metrics.json)

On challenging held-out observations with history and one unambiguous gold label set, Jev found 42 of 54 required task-label occurrences and added 48 extra labels. Engram found 33 of 54 and added 180, while OpenAI found 39 of 54 and added 258. These counts include three wordings and three repeats per family. On everyday observations there were just three required label occurrences in this unambiguous subset, and all three systems found them. The bigger difference was correctly leaving the selected set empty: Jev did this on 117/165 eligible everyday observations, Engram on 87/165 and OpenAI on 18/165. Cases with interchangeable acceptable sets remain in the primary exact score and are excluded only from these positive-label counts.

### Proposed integration of three retrieval signals

For a single-domain request, Engram first resolves the authenticated tenant's readable, evaluation-eligible packs. The detector proposes relevant domains from that catalogue. The server validates the selected scope, including seed lookup, graph traversal and final citations. Within the validated domain the pack task selects candidate record types and permitted relationship paths. Generic question intent indicates the evidence the answer needs, such as a dated event for a time question or a documented cause for a why question. The planner resolves these signals against declared pack capabilities and the user's explicit record IDs and constraints. It can retain multiple evidence requirements for one question. A missing pack task can still support a direct lookup. Ambiguous scopes can trigger clarification; a cross-domain flag requires a supported, authorized plan before execution. A request for location needs a declared location field or relationship, and the current generic enum has no standalone where category.

Start with an observable plan in shadow mode, then enable a bounded single-domain path under a server flag. For the same synthetic questions, compare native retrieval, domain scope alone, scope plus pack task, scope plus generic intent, and all three on identical hosted Spanner data and limits. Independently label generic intent before scoring. Grade scope, task, generic intent, required and forbidden citations, unauthorized reads, abstention, latency and database work. Include direct lookups, ambiguous questions, and paired questions that change only the requested task or evidence. R02 owns labelled evaluation, R09 detector outputs, R10 enforced single-domain execution. Cross-domain execution and reranking retain separate scope. This section describes proposed work beyond the frozen primary experiment.

### Ontology selection on unseen original questions

Using the first response to each original question with prior conversation, Jev selected the exact authorized domain set on 19 of 40 families; OpenAI did so on 22 of 40. Among the 17 single-domain questions the scores were 9/17 and 11/17. Among the 21 questions requiring several domains they were 9/21 and 10/21. Both correctly selected an empty domain set on one of the two remaining questions. For multi-domain questions, every required domain must be present and no extra domain may be selected. This small comparison supplies evidence for keeping ontology choice and pack-task choice separately measurable. [Underlying observations and reviewed domain sets](eight-domain/holdout-observations.jsonl)

### Sensitivity to the citation answer key

For six challenging holdout families, a blinded content review identified which source sets would support a narrower answer to the original question. We applied those alternatives to the same native Spanner responses. One family changed assessment: HO-16 returned sufficient evidence for a qualified answer about an unproven causal link between a credential rotation and authentication errors. The historical key required more sources for a detailed timeline. Four responses remained insufficient under either criterion and one request timed out. We retain the preregistered key for primary comparisons and report adequate evidence for the narrower claim separately. [Six paired outcomes](eight-domain/holdout-native-citation-sensitivity.json) · [Independent reasoning and permitted claims](eight-domain/labels/holdout-citation-dispositions.json)

### Constant-choice controls

Always selecting no named task scores 57/60 (95%) on everyday held-out wordings with history, ahead of Jev at 73.3%. On challenging held-out wordings it scores 39/60 (65%), compared with Jev at 70%. Each family contributes three wordings, and repeating a constant cannot change its score. Always choosing escalation, the most frequent universally required named task on development views, scores 0/60 and 2/60 respectively. The strong empty control exposes how often the answer key permits a direct lookup. The larger gain over the keyword matcher alone is insufficient grounds to adopt a provider. [Constant-choice scoring and counts](eight-domain/constant-baselines.json)

### Challenging held-out Spanner replay

On ten preselected unseen challenging families, native retrieval ran ten searches; seven were truncated, one contained forbidden evidence, and none contained all required evidence without a forbidden citation. Jev produced eight cross-domain decisions, one domain-only choice and one clarification. None translated to a single-intent search under the tested contract. OpenAI produced seven cross-domain decisions, two multi-intent decisions, and one executable search; that search missed required evidence. All decisions reconcile to the saved calls, the same hosted graph and original citation key, and the database lease was released with cleanup verified. [Counts](eight-domain/hosted-routed-holdout-summary.json) · [Per-question receipt](eight-domain/hosted-routed-holdout-receipt.json)

### Where the everyday examples came from

The 40 everyday families are synthetic workplace questions. Separate authors prepared development and holdout. Their provenance records disclose earlier participation in other Engram work; the held-out author had previously labelled separate cases. Each family has an original question, a paraphrase and a changed task. The [final split audit](eight-domain/everyday-authoring/final-audit.json) records the overlap checks, corrections and limitations. The [development provenance](eight-domain/everyday-authoring/dev-provenance.txt), [holdout provenance](eight-domain/everyday-authoring/holdout-provenance.txt) and [adjudicated labels](eight-domain/labels/everyday-adjudicated.json) let reviewers inspect authorship and grading separately. The sample measures these scenarios, and cannot estimate how often customers ask each type of question.

### Final Spanner result and recommendation

On the ten everyday held-out questions, native retrieval ran ten times and fully satisfied the citation key twice. Jev yielded two executable searches, one of which satisfied the key. OpenAI yielded two executable searches, neither of which satisfied the key. Across both held-out strata (20 families), the corresponding counts were two complete native results from 20 searches, one from two Jev-directed searches, and zero from three OpenAI-directed searches. Unexecuted decisions retain their routing dispositions. These small, differently selected executable subsets cannot establish superiority in evidence retrieval. [Everyday receipt](eight-domain/hosted-routed-everyday_holdout-receipt.json) · [Everyday counts](eight-domain/hosted-routed-everyday_holdout-summary.json)

Keep native retrieval as the default. Retain Jev for a shadow comparison of pack-task selection and OpenAI as a domain-selection comparator. Prioritize a validated single-domain plan that can execute a direct lookup when the detector supplies only a domain, then measure the change in required citations on identical records. The generic-intent benchmark, multi-domain execution, reranking and production sign-off are separate work. All four replay samples reconciled their model decisions, source records, links and original evidence keys. The published audit checked 2,880 primary request fingerprints, the pack hashes, the 80 families and cleanup. Run `python3 -B eight-domain/verify_published_study.py` from this report's directory to reproduce the checks.

### Pack-specific task taxonomy proposals

Fable and Neon were each assigned four pack schemas under the same curation brief. The [eight-pack catalogue](taxonomy-review/README.md) identifies declared paths, proposed tasks, and missing evidence. These post-study proposals require a fresh retrieval comparison. The separate Fable authoring call reported $1.9455.
