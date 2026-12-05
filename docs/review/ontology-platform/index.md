# Engram ontology platform architecture review

## Active goal: five workbench reliability slices

The [workbench goal](../../workbench-reliability-goal.md) covers download continuity101, truthful acceptance102, restore conflicts111, failed pack repair103, and failed story replacement114/ARCH-5A-008 only. Separate batch rows and review budgets are in implementation-progress.json; the completed ontology batch remains preserved. Existing dirty scope-citation/author-diagnostic work is excluded and hash-preserved. Starting integration9013a83, no prior draft PRs silently merged. W1 is accepted in draft150 (one Fable call). W2 acceptance-rule alignment is implemented and under its first independent review; W3 restore-conflict work has started. No merges/deployments.

## Completed implementation goal: five ontology safeguards

All five bounded implementation slices are accepted and ready for merge. Their draft PRs remain unmerged.

| Product flow | Draft PR | State |
|---|---|---|
| Pack update: require a fresh graph when removed fields could remain | [143](https://github.com/arunmenon/Engram/pull/143) | PASS, ready |
| Ingestion: recover links after their endpoints arrive | [146](https://github.com/arunmenon/Engram/pull/146) | Final Fable PASS at6a081be6; later publication is docs only |
| Ingestion: preserve newer values against older/retried events | [149](https://github.com/arunmenon/Engram/pull/149) | Final Fable PASS at21f4f731; later publication is docs only |
| Ingestion: refuse incomplete identities before invalid writes | [144](https://github.com/arunmenon/Engram/pull/144) | PASS, with disclosed locally verified low compatibility corrections |
| Pack update: attribute version impact to the actual contributor | [145](https://github.com/arunmenon/Engram/pull/145) | PASS, ready |

The all-five candidate9a2e3afd passes1,382 selected tests (2 external cases deselected),111 memory conformance checks (222 external cases deselected),24-module mypy, Ruff and formatting. Source hashes and commands are recorded in `output/implementation/ontology-v2/next-five-final-cumulative/r3-correction/`. These local Python3.14 memory/fake-adapter checks are separate from real-backend, CI3.12, human and live reasoning gates.

[Final Fable acceptance](https://github.com/arunmenon/Engram/blob/fix/36-missing-relationship-recovery/docs/review/ontology-v2/next-five-joint-fable-recheck-r3.md) closes R3, confirms R1/R2 remain fixed and accepts S3 integration. No required finding remains in these two bounded gates. Original REVISE reports remain preserved. [Five-slice handoff](https://github.com/arunmenon/Engram/blob/fix/36-missing-relationship-recovery/docs/review/ontology-v2/next-five-slices-handoff.md) lists dependencies, evidence and remaining limits. The monitor and coverage register record final source identities and review status.

All13 calls cost $36.8767508, including three separately user-authorized one-call exceptions; the last check cost $1.6836836. No additional call is authorized or needed for this bounded goal. Five drafts are published, the cumulative candidate is verified, and the [goal contract](../../ontology-v2-next-five-slices-goal.md) is fulfilled. **No new PR is merged or deployed.** Grouped issues36/87 remain open for residual and real-backend work. The next proposed batch is workbench continuity, beginning with download persistence101; it is outside this completed five-slice goal.

**Review complete; architecture and product remediation are not accepted or completed.** No product changes, deployments or new product-provider/cloud runs were performed. Review reports/evidence are local and uncommitted; the GitHub tracking is published.

Start with [the final synthesis and proposed implementation slices](synthesis.md). Then use [what each check proves](guarantees.md), [verification and limitations](verification-inventory.md), [findings register](findings.json) and [completion audit](completion-audit.json).

| Pillar | Final report | Verification | GitHub tracker |
|---|---|---|---|
| 1 — Pack definition and composition | [Report](pillar-1.md) | Fable first pass + Codex;138 passed,1 stale assertion failure | [#90](https://github.com/arunmenon/Engram/issues/90) |
| 2 — Ingestion, projection, extensibility | [Report](pillar-2.md) | Fable + Codex;192 passed,25 stale-count failures; memory probes | [#91](https://github.com/arunmenon/Engram/issues/91) |
| 3A / 3B — Planning, retrieval, indexing, evaluation | [Report](pillar-3.md) | Separate first/second passes;98 and56 selected tests; planning/ranking/evaluation probes | [#96](https://github.com/arunmenon/Engram/issues/96) |
| 4 — Agent authoring and grounding | [Report](pillar-4.md) | First/second passes + focused reconciliation;59 selected tests and fixture probes | [#110](https://github.com/arunmenon/Engram/issues/110) |
| 5A / 5B — Workflow authority and product experience | [Report](pillar-5.md) | Separate passes/rechecks;102 tests, simulated-persona tasks and directed recovery UI | [#118](https://github.com/arunmenon/Engram/issues/118) |
| 6 — Tenant, sandbox and storage | [Report](pillar-6.md) | First/second passes + recheck;290 selected offline tests and adapter/control probes | [#127](https://github.com/arunmenon/Engram/issues/127) |
| 7 — Ownership and maintainability | [Report](pillar-7.md) | First/second passes + recheck;451 selected tests; responsibility map | [#128](https://github.com/arunmenon/Engram/issues/128) |
| 8 — Domain onboarding and pack evolution | [Report](pillar-8.md) | First/second passes + recheck;35 tests, replay/rebuild probes and three-domain matrix | [#129](https://github.com/arunmenon/Engram/issues/129) |

Counts overlap; they are not a summed unique-test total. Original Fable reports, Codex dispositions and five focused rechecks remain alongside the final reports. Findings have stable IDs, evidence, implications, proposed actions, acceptance tests, dependencies and issue URLs. Shared findings are tracked once. Missing proof, policy decisions and demonstrated defects are distinguished.

## Finding context and component map

A pillar groups review questions; it is not itself a software component. Each finding now names the **affected component** and **when in the workflow it applies**. Start with the [readable findings by component](findings.md); the same fields are in [findings.json](findings.json).

For example, **ARCH-1-001** belongs to **the ontology engine's pack change classifier**. It applies **when comparing an existing pack with an update**. Engine code—not the authoring agent—can classify a changed event requirement as documentation-only. Pillar1 owns classification correctness; pillar8 covers the downstream existing-data upgrade. This does not establish that the requirement itself fails at runtime or that unsafe deployment occurred.

| Pillar | Components covered |
|---|---|
| 1 | Pack schema/composition, change classifier, capability diagnostics, identity expressions and pack tests |
| 2 | Ingestion admission/trust, shared projection planner/executor, lookups and worker recovery |
| 3A | Intent classifier/planner, seed discovery, scope and traversal configuration |
| 3B | Candidate fusion/ranking, embeddings/indexing, response/pagination and evaluation |
| 4 | Agent orchestration, proposal repair/replacement, grounding, provenance and diagnostic feedback |
| 5A | Workbench API ownership, saved draft/job state, provider consent and recovery storage |
| 5B | Operator UI review/readiness, request editor/recovery, navigation and export |
| 6 | Tenant runtime bindings, guarded routes, sandbox leases, storage authority and provider egress |
| 7 | Shared ownership and dependency boundaries, capability/API contracts and verification |
| 8 | Replay/rebuild, evaluation readiness, approved handoff, cutover and source integration |

Walkthrough format: **workflow context → responsible component → finding → practical consequence → evidence → proposed correction**. Cross-pillar effects are explained without creating duplicate ownership or implying that the agent owns an engine-code defect.

Scope: [approved execution contract](../../ontology-platform-architecture-review-goal.md) and [scope](../../ontology-platform-architecture-review-scope.md). Source identity: [baseline](baseline.md), manifest.json, supplemental-manifest.json and historical-strata.json. Frozen baseline: feature/engram-walkthrough at ad71ea42c560685e89e295fcb8354a72f071b9dd plus the recorded existing changes. All731 final file hashes match their respective freeze.

Budget: all15 authorized Fable invocations finished, $47.4357026 provider-reported total, below the $75 ceiling. No extra invocation. Review-owned services8160/8162 are stopped; evidence and isolated stores retained. Published issue URLs are recorded in published-issues.json; connected GitHub creation returned403 and authenticated gh fallback was used. Existing issue evidence from other branches was not transferred to this baseline.

Still open: product fixes, exact-build live backend/upgrade proof, live semantic diagnosis, full accessibility and real-human sessions, external tenant-user scope if chosen, and the separate payments onboarding goal. Those limits are not concealed by review completion. See the synthesis for the decisions and small proposed implementation slices.

## GitHub severity and operational priority

GitHub triage is recorded in github-triage-alignment.json. `severity:high`, `severity:medium` and `severity:low` show the highest applicable reviewed impact for an issue; grouped issues retain each finding's own severity in the register. `pillar:1` through `pillar:8` show affected review areas. `review:tracker` identifies an aggregate pillar issue, not one defect.

`priority:P0` marks a prerequisite for the named tenant rollout or existing-data upgrade, not a production emergency. It applies to replay completion #11, rebuild completeness #12, replay convergence #36, readiness #126, approved handoff #104, tenant launch/upgrade #43/#86 and ledger-preserving cutover #13. Tracker priority must not imply every child is P0. Other findings have no invented P1/P2 assignment. Closed historical issues are left unchanged and retain their frozen-baseline caveats.

Retrieval subsection filters: [3A intent/planning](https://github.com/arunmenon/Engram/issues?q=is%3Aissue+label%3A%22pillar%3A3A%22) and [3B execution/ranking/indexing/evaluation](https://github.com/arunmenon/Engram/issues?q=is%3Aissue+label%3A%22pillar%3A3B%22). Both retain parent pillar:3 and shared tracker #96; shared issues can carry both subsection labels. The register contains12 records for3A and13 for3B, consolidated into actionable issues rather than one issue per observation.

## Follow-up: TypeSafe AI Jev research

After the review, the user clarified the formerly ambiguous name as **TypeSafe AI Jev** and requested a separate Fable research pass for3A/3B. Scope: intent choice/multi-intent relevance, ambiguity/abstention, seed disambiguation and bounded candidate reranking, with domain-pack catalog inputs and deterministic tenant/trust/eligibility controls. Research prompt: [prompt-jev-research.md](prompt-jev-research.md); execution status: jev-research-execution.json. This follow-up does not retroactively claim the completed architecture review evaluated Jev. No Jev experiment or implementation is authorized.

Jev follow-up tracking: [#130 — 3A intent/ambiguity](https://github.com/arunmenon/Engram/issues/130) and [#131 — 3B relevance reranking](https://github.com/arunmenon/Engram/issues/131), both priority:P1 for early research/design and evaluation planning. Implementation/live calls remain separately gated; first research report verification is pending.

User-requested shared reranking feature: [#132 — configurable cross-encoder/Jev adapters](https://github.com/arunmenon/Engram/issues/132), priority:P1. This records the feature requirement and acceptance contract; no implementation or live experiment is claimed. Jev-specific evaluation stays in #131, current diversity correctness in #97.

User-approved landing gate: diversity fix #97 waits for configurable reranking #132 to be delivered and verified, or both land together after joint ordering/feature-selection checks. Work may proceed in parallel; this is not a circular requirement to merge each first.

## Proposed implementation plan and regression gates

[Revised plan](implementation-plan.md), [original proposal](implementation-plan-v1.md), [Fable challenge](fable-implementation-plan-review.md) and [Codex disposition](implementation-plan-disposition.md). Fable requested changes before coding: smaller initial scope, evaluation before rollout, earlier operator fixes, complete per-finding coverage and ticket-specific preserved-behavior checks. Revised plan remains a proposal; concrete backend scope for the joint #97/#132 gate is not silently reduced to test doubles.

Cross-domain integration authoring: [#133](https://github.com/arunmenon/Engram/issues/133), primary pillar5 with composition1, agent context4 and onboarding/evolution8 dependencies. [Capability inspection and offline proof](cross-pack-integration-capability.md) distinguish configuration support from the missing guided UI. Priority is unassigned; this follow-up is not a new accepted domain or a product fix.

Jev #130 first-slice clarification: detect relevant domains and declared intents in one optional batched call; report potential cross-domain intent versus ambiguity. Cross-domain plan composition/traversal is deferred and must not be implied by detection. No adapter implementation is claimed.

Single-domain containment: [#134](https://github.com/arunmenon/Engram/issues/134), primary3A/supporting3B. Separates domain/intent detection from code-enforced seed/traversal/result scope with explicit shared Core/provenance policy. Cross-domain planning remains deferred; no implementation or domain-ACL acceptance claimed.

User prioritization update: domain-scoped retrieval #134 is now priority:P1.

Cross-domain feature chain: [#133 authoring](https://github.com/arunmenon/Engram/issues/133) → [#135 authenticated ingestion/link effects](https://github.com/arunmenon/Engram/issues/135) → [#134 scoped retrieval](https://github.com/arunmenon/Engram/issues/134). #135 is primary pillar2 with authority/evolution dependencies6/8; reciprocal issue comments and the pillar2 tracker link the chain. Existing lower-level issues remain owners of their mechanisms.

[Proposed delivery/merge strategy](delivery-strategy.md):69 currently open review-labelled issues (8 trackers +61 other work items), delivered in short-lived focused branches/PRs from an agreed accepted base. Exact issue dependencies, per-slice regression and independent review protect integration; current local dirty work is not a bulk implementation branch. No push/merge was performed.

Delivery strategy reviewed by Claude Fable and reconciled: [review](fable-delivery-strategy-review.md), [disposition](delivery-strategy-disposition.md), [revised strategy](delivery-strategy.md). Verified remote baseline gap94 commits, divergent other-branch work and current CI target limitations require explicit decisions before code delivery. This is planning, not approval to merge the baseline or a completed implementation.

User-selected delivery base: feature/engram-walkthrough is the integration branch. Each focused batch branches from its accepted tip and opens a PR back to that branch, so its diff contains only that batch. Eventual main integration is separate; dirty edits, other-branch changes and CI/candidate verification are not silently accepted by this choice.

Current integration branch: **integration/engram-ontology-v2**, renamed locally and on GitHub at user request from feature/engram-walkthrough. Commit remains ad71ea42c560685e89e295fcb8354a72f071b9dd; historical evidence retains its original branch label. New task PRs target integration/engram-ontology-v2.

First implementation slice: [draft PR #136](https://github.com/arunmenon/Engram/pull/136) for #89, branch fix/89-pack-test-baseline → integration/engram-ontology-v2. Two Codex/Fable feedback rounds complete; accepted test/runbook hashes unchanged. Tests/docs only,216affected tests and CRMmemory control pass. Awaiting colleague merge review; #11 is next after this prerequisite lands. The integration branch is unchanged.

Review-policy clarification: **at most two rounds per slice**, not two mandatory rounds. Stop after one accepted review; use round2 only when corrections warrant independent verification. Slice89 historical two-round evidence is retained without further review.

## Reliable upgrade completion implementation checkpoint

[Draft PR #137](https://github.com/arunmenon/Engram/pull/137) implements #11 / ARCH-8-001 in the ontology engine replay/reconciliation path. A failed required replay stays incomplete and retryable rather than recording false completion. Fable accepted after two rounds;615 local affected tests pass. It depends on draft PR #136 and initially targets that task branch. Merge136 first, then retarget137 to integration/engram-ontology-v2 for colleague review. No integration merge, deployment, full migration or live Spanner recovery is claimed. Status-marker visibility and pre-existing evaluation-pending behavior remain #126; full-history/convergence limits remain #12/#36. [Implementation and reports](https://github.com/arunmenon/Engram/blob/32a00cf/docs/review/ontology-v2/reliable-upgrade-completion.md).

## User-authorized merge checkpoint

PR136 merged first at92c3fc3. PR137 was retargeted to integration/engram-ontology-v2 and merged at7ebe37b. A fresh checkout of that merged commit passes680 tests across both slices and affected paths. Its tree exactly matches the independently reviewed32a00cf candidate. The main local integration branch was fast-forwarded; the four existing dirty product files are byte-for-byte unchanged. No deployment or live backend proof. Earlier draft/unmerged statements above are historical checkpoints.

## Consistent ontology update status checkpoint

[Draft PR #138](https://github.com/arunmenon/Engram/pull/138) implements #126 / ARCH-8-002 and ARCH-8-015 from integration commit7ebe37b. API/CLI status and artifact eligibility distinguish processing permission from evaluated readiness, preserve failed-build evidence and pending evaluation, and explain recovery. Fable accepted after two rounds;701 selected regression tests and2 memory controls pass. One additional post-review recovery test passes and fails under mutation; accepted runtime is unchanged. Known history gaps affect answer eligibility but introduce no new worker ban; full history policy remains #12. Existing failed flags and legacy skips have upgrade notes. PR is unmerged; no deployment or live backend proof. [Record](https://github.com/arunmenon/Engram/blob/2559fa1/docs/review/ontology-v2/consistent-ontology-readiness.md).

## User-authorized readiness merge

PR138 merged to integration/engram-ontology-v2 atb917a07. Fresh-checkout verification passes767 selected tests and2 memory controls (4 external cases deselected). Merged tree matches2559fa1, the accepted runtime plus its documented post-review test addition. The main checkout was fast-forwarded and existing dirty product files are byte-for-byte preserved. No deployment. Next planned slice is #12: required-history completeness and explicit partial-history disposition for rebuilds; not implemented.

## Replacement graph completeness in progress

Issue #12 is now being implemented on isolated branch fix/12-rebuild-completeness fromb917a07. Candidate records build progress, fails known missing data/write errors despite passing/skipped questions, and blocks startup overrides.780 selected tests and2 memory controls pass. A second-pass probe found failed-target reuse can clear missing history after source trimming; correction is pending first Fable report. No independent acceptance, PR, merge or deployment yet. Limited-history normal-use admission is not implemented or implicitly approved.

## Replacement graph completeness acceptance checkpoint

[Draft PR #139](https://github.com/arunmenon/Engram/pull/139) delivers the default #12 / ARCH-8-003 safeguard fromb917a07. Missing required data or failed writes prevent success and startup, despite passing/skipped questions or overrides. Incomplete/interrupted targets require fresh recovery, preserving failure evidence after source trim. Fable accepted after two rounds;787 selected tests and2 memory controls pass. Partial-history normal-use admission remains unsupported. Resource collection follow-up: [#140](https://github.com/arunmenon/Engram/issues/140), related to#123. No merge/deployment or all-time history proof. [Record and reports](https://github.com/arunmenon/Engram/blob/736ca6b/docs/review/ontology-v2/replacement-graph-completeness.md).

## User-authorized replacement-graph merge

PR139 merged into integration/engram-ontology-v2 atd1441c0. The fresh merged checkout passes787 selected tests and2 memory controls (4 external cases deselected). Its tree matches the accepted736ca6b candidate. The local integration branch was fast-forwarded; existing dirty product files are preserved byte-for-byte. No deployment. The default #12 safeguard is merged; partial-history normal use is unsupported and resource follow-up140 remains open. Next planned small slice: #87 event-validation/handling change assessment, before adopting edited pack rules; no code started.


Implementation checkpoint: [draft PR #141](https://github.com/arunmenon/Engram/pull/141), event-admission impact of pack edits, addresses the event-declaration part of ARCH-1-001/#87. Deterministic compatibility diagnostics/version requirements are separate from graph replay/rebuild. 824 selected tests and 2 memory controls pass; Fable bounded PASS with the low owner-change correction subsequently verified locally (no second review required per Fable). Not merged/deployed. #87 remains open for its other mechanisms. Committed [record](../ontology-v2/event-admission-impact.md) and [original peer review](../ontology-v2/event-admission-impact-fable-round1.md).

PR #141 merged at user request into Ontology V2 at b0bfcf6. Fresh clean merge checkout: 826 tests pass, 4 external cases deselected. Existing dirty workbench edits preserved; no deployment. #87 remains open. Next narrow slice: relationship-default impact (ARCH-1-002).

Next implementation checkpoint: [draft PR #142](https://github.com/arunmenon/Engram/pull/142), relationship-default impact (ARCH-1-002/#87). Effective defaults are compared; changes conservatively use the existing breaking/fresh-rebuild path. 895 selected checks pass, 4 external cases deselected. Fable PASS round1; documentation/comment corrections applied. Not merged/deployed. [Record](../ontology-v2/link-default-impact.md) and [original review](../ontology-v2/link-default-impact-fable-round1.md).

PR #142 merged at user request into Ontology V2 at 9013a83. Fresh clean merged checkout: 895 selected tests pass, 4 external cases deselected. Existing dirty workbench edits preserved; nothing deployed. Six focused slices merged (PRs136–139,141–142). Remaining planning inventory: 97 queued original findings across47 currently open issue groups, six requested follow-up tickets and one additional low resource follow-up (#140). This is54 work tickets, not a fixed future PR/slice count.

<details>
<summary>Earlier five-slice checkpoints — historical</summary>

Five-slice goal checkpoint: S1 static removed-property assessment is independently accepted in [draft PR #143](https://github.com/arunmenon/Engram/pull/143), candidate c831f18. 146 focused/956 broader selected tests pass; 4 external cases excluded. Fable used2 rounds, $3.4452006 reported. Not merged/deployed. S2 recovery contract is in progress ([source notes](s2-recovery-contract.md)); S3 ordering-authority decision requested asynchronously; S4/S5 remain queued. Full goal is active, 1 of5 ready and cumulative verification not yet run.

Five-slice checkpoint: S4 identity construction is ready in [draft PR #144](https://github.com/arunmenon/Engram/pull/144), cb302ee. Fable PASS round2; final low compatibility corrections locally verified, final exact hashes not independently re-reviewed. 161 focused/995 selected checks pass,4 external cases excluded. No original oracles changed; no merge/deployment. Full goal active,2 of5 ready. S2/S3 policy questions pending; S5 contribution attribution is in implementation on a shallow stack over S1 draft143.

Five-slice checkpoint (2026-11-28): S5 contributor version attribution is ready in [draft PR #145](https://github.com/arunmenon/Engram/pull/145),05b67a2, stacked on #143. Fable final PASS on unchanged runtime/test hashes;155 focused/1090 selected pass,2 skipped. Whole-pack provenance fallback remains low. Goal3of5 ready; cumulative S1+S4+S5 candidate bb28ff1 is being checked. S2 has a fresh memory missing-link witness; S2/S3 policies remain pending. No merge/deployment or full goal completion.

Combined three-slice verification: bb28ff1 (S1+S4+S5) passes1123 selected tests,2 skipped; Ruff check/format, four-module mypy and purity pass. [Goal monitor](implementation-progress.json) records the source manifest and local evidence. This is not the required all-five candidate, an independent combined review or real-backend acceptance. S2 recovery and S3 source-order policy choices remain outstanding. Six Fable calls used/$14.7327462 reported; no additional calls, merges or deployments.


Next-five checkpoint: S2 draft [#146](https://github.com/arunmenon/Engram/pull/146) stacks on identity draft144. Final Fable review is REVISE; local corrections pass1249 affected tests but independent acceptance remains open after its two-call cap. Do not merge. S1/S4/S5 remain ready drafts. S3 declared-order work is implementing, not reviewed or ready.

All-five code checkpoint: [S3 draft147](https://github.com/arunmenon/Engram/pull/147) is in first independent review, not accepted. Isolated cumulative candidate276e8eb contains S1/S2/S3/S4/S5 and passes1331 selected tests,111 memory conformance checks,24-module mypy and Ruff/format. This is local engineering verification, not five accepted slices: S2 remains changes_requested and S3 reviewing. Source/test identity is in output/implementation/ontology-v2/next-five-cumulative-five-manifest.json (local artifact). The integration branch remains9013a83; original dirty workbench changes are preserved; nothing is merged/deployed.

</details>


### Workbench reliability checkpoint (2026-11-30)

W1 download continuity independently accepted ([draft PR150](https://github.com/arunmenon/Engram/pull/150)); W2 truthful acceptance independently accepted after R1 correction ([draft PR151](https://github.com/arunmenon/Engram/pull/151)). W3 restore/conflict R1 correction is in its final recheck ([draft PR152](https://github.com/arunmenon/Engram/pull/152)); W4 preserving usable pack after failed repair is in first review ([draft PR153](https://github.com/arunmenon/Engram/pull/153)); W5 story preservation is implemented and verifying. Source reports are on their respective task branches. No merge/deployment; combined candidate still pending.

W3 final recheck accepted runtime56a6415b (nine independent concurrent-edit checks); W4 accepted runtime65ad577d on call1 (627 independent backend tests, fresh incident/CRM and stale-input UI). W5 alone remains under first review. Combined runtime checks pass638 backend/19frontend and all five browser flows, plus a cross-feature accepted-pack → rejected repair → retained correct download check. No integration merge/deployment.

W5 accepted runtimeae63cd1b on first call, with629 independent backend cases and fresh browser failure/cancel/origin controls. All five slices independently accepted; seven Fable calls total reported$19.087803. Other grouped issue114 findings remain open, including immediate retry409 after cancellation while a task is stopping. Final publication and completion audit follow; no merge/deployment.

### Workbench batch final verification

All five draft PRs150–154 are implemented, independently accepted and cumulatively verified; none merged/deployed. Combined638 backend,19frontend, build/mypy/Ruff/format pass; all five browser flows, cross-feature retained-pack export and34-check story UI Save201 pass. Seven actual Fable calls total$19.087803. Completion audit and exact source/runtime/copy identities: output/implementation/workbench-reliability/completion-audit.json and combined/manifest.json. Issue114 remains open for its other findings; realbackend/liveagent/human/accessibility limits and lows remain in the original reports.


## Next retrieval batch — scope proposal (2026-12-01)

[Consolidated plan](retrieval-batch-plan.md): **16 new proposed retrieval slices**, separate from the five completed workbench fixes. [Original12-slice draft](retrieval-batch-plan-proposal.md), [Fable source-review opinion](retrieval-batch-plan-fable-review.md), [AGY Neon artifact-only opinion](retrieval-batch-plan-neon-review.md), [Codex reconciliation](retrieval-batch-plan-disposition.md) and [focused Fable recheck](retrieval-batch-plan-fable-recheck.md) are preserved. Fable recommended15, Neon13; final16 additionally names path-preserving pack-result reranking so ontology-aware retrieval and optional reranking can share one flow. Recheck closed Fable's original9 findings and agreed16 is honest; its last2 text edits are applied without another call, as instructed.

Status: awaiting user scope sign-off. No code, provider/model experiment, new implementation goal, merge or deployment. R09 is ontology detection, R10 artifact-domain enforcement, R11–R15 configurable real local/Jev reranking and route integration, R16 measured quality. Generic event-domain attribution remains explicitly unavailable/open; existing route scope, both-adapter joint landing and experiment choices are approval gates, not implied capabilities. Vector/Milvus/embedding lifecycle work remains separately retained. Two Fable calls cost$3.564835; Neon cost unreported, with parser/permission failures and successful artifact-review attempt retained.


## Cross-batch regression check (2026-12-01)

[Fresh combined audit](recent-slices-regression-20261201.md) tests all10 accepted ontology/workbench draft slices together on top of integration9013a83.3165 unit cases pass;6 failures reproduce on the unchanged baseline (5 missing procurement-pack asset cases,1 non-identical retry fixture).111 memory conformance and19 frontend cases, build/lint/format/25-module types, all5 browser flows, retained-pack export and34-check story UI save pass. No new regression found in exercised paths; full suite is not green and procurement coverage is blocked. Exact candidate/evidence: output/review/recent-slices-regression-20261201/manifest.json. No new product edits, model/provider/cloud calls, merges or deployment; services stopped.

### Real Spanner follow-up — 2026-12-01

[Native database check](recent-slices-spanner-20261201.md): combined candidate passes the frozen story (33 passed, 1 unsupported), evaluation-readiness gate, four native recovery cases and concurrent recovery/stale-tenant fencing. All six leases cleaned and released; independent reads find zero application rows and ready slot at epoch39. Bounded native evidence, not full ten-slice Spanner acceptance or production readiness. No merge or deployment.

[Extended Spanner verification](recent-slices-spanner-extended.md) adds browser story execution, ordering, composite identity rejection, replay and rebuild failure checks, and expired lease recovery. Browser cancellation remains open after a reproduced revision conflict.

## Retrieval evidence and provider controls

[Verification record](retrieval-r07-r08/README.md) · [R07 draft PR](https://github.com/arunmenon/Engram/pull/171) · [R08 draft PR](https://github.com/arunmenon/Engram/pull/172)

Both final commits preserved the 40 artifact answers and 28 generic answers on hosted Spanner. Fable accepted the R08 commit. Fable also accepted the final R07 tenant-policy correction. The [two-tenant isolation check](retrieval-r07-r08/two-tenant-result.json) passed for both overlapping business IDs. The recommended next retrieval change is #170, which addresses answers that claim an older event is the latest. [Delivery handoff](retrieval-r07-r08/handoff.md) · [Repeatable Spanner measurements](retrieval-r07-r08/probe-b/hosted-results.md)
