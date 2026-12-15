# #200 · Grouping documents within one pack

Done for draft review on feature/200-ontology-groups, pillars 1, 4, 5 and 8. Builds on #201 and #203. ADR 0018 keeps the executable unit a pack. Use versioned authoring metadata for document groupings. Leave activation to #197 and cross-pack integration to #133.

## Checks specified before implementation

The operator API must accept a shared guide in two groups, show the correct direction between them and reject duplicate ownership. Projection and retrieval in local memory should return Customer C42 for Payment P17 and Account C42 for Deal P17. An alternative C99 must never replace the reviewed answer. A single group should retain normal review. Verify handoff by loading the exported YAML in Engram and verify the accompanying source IDs and links. Model replies are scripted here. Browser tests must separately exercise editing and refresh. Include Incident Operations to cover scoped keys and lifecycle differences.

## Verification milestone · Fable review

- [x] Single group extension and incremental addition with stable identity. Require explicit multi-group confirmation.
- [x] Shared guide, single entity owner, recalculated links, correction retention, baseline restoration with renewed consent and retesting.
- [x] Version 3 contains authoring metadata alongside the executable pack. Legacy handoffs remain version 2. The existing #87 pack difference check covers runtime definitions separately.
- [x] At 43ca28de, 3 focused API checks, 20 frontend tests, TypeScript build, Ruff, mypy and scripted Chromium checks passed. Full unit run started on the working tree immediately before the final warning-confirmation guard, 3528 passed and 15 skipped. Repeat at final review.
- [x] Fable review and the five-document first batch completed below. Live model and human checks remain open. No tenant activation. #204 decision in [PR 207](https://github.com/arunmenon/Engram/pull/207).

2026-12-15 · Implementer browser automation, local-scripted author, memory sandbox, localhost 18303, Chromium default zoom. Bundle workbench-efem7HKm.js. Run tests/e2e/workbench/serve_guided.py then node tests/e2e/workbench/guided.cjs --combined. Synthetic Payment draft 351b5614-5f08-4418-91fe-9b91d6681bf0 at 1350×900 and Sales draft e20339e1-ea9e-42ed-a205-1d121aaf90f8 at 430×900 went from revision 1 through assignment review at 9 to results at 12. Both saved the hint, rename and directed link. Payments retrieved C42 (F1 1). Intentional Sales counterexample retrieved C99 (F1 0). Logged Incident story stayed local. No horizontal overflow on tested screens. Visual, accessibility and live-provider assessments remain separate.

## Revision 270b0c9c · verification

- [x] At 587e939c, six API regressions and 3531 unit tests passed (15 skipped). The real ModelAuthor path with a scripted completion received the saved baseline. Five-source Payments and Sales tests passed. The Incident lifecycle and confirmed AFFECTS link survived approval. The split and merge controls were exercised after page reload. Browser bundle workbench-B6-3TzXG.js.
- [x] Fable requested changes at 43ca28de for lost accepted assignments, replacement documents and invalid references. At 587e939c Fable confirmed all three fixes and found a stale manual baseline after a later addition.
- [x] Reproduced the newer issue with Billing → Audit. The prompt baseline contained only Billing after accepting Audit. Refreshing manual choices on acceptance and requiring confirmation whenever groups or links disappear passed the seven focused tests. Scoped Incident key is account plus id.
- [x] Repeated the full suite and Fable review. Human assessment, live generation and Spanner coverage are outstanding. All browser and API data are synthetic. Review and activation remain separate.

[Draft PR 208](https://github.com/arunmenon/Engram/pull/208) · [catalog discovery](https://github.com/arunmenon/Engram/pull/207) · [tenant-specific rules](https://github.com/arunmenon/Engram/pull/209).

## Final verdict · done for draft review

Fable approved 270b0c9c and the combined 41c37929 snapshot with no code blockers. Standalone 3532 passed, combined 3542 passed, 15 skipped in each run. Both browser restore checks passed after the new guard. The [full verification ledger](https://github.com/arunmenon/Engram/pull/207) records revisions, test cases and limits. Fable reviewed the supplied diff and evidence independently and did not run the suite.

Keep #200 open for human and live verification. Reviewers should confirm that suggested boundaries match real business semantics and that changed evidence is understandable. Group coverage is attributed from questions on the combined execution. Uncovered groups are shown as lacking questions. Independent storage or deployment per ontology is outside this design.
