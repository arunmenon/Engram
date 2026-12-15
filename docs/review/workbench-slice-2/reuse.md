# #202 · Reuse and customize inherited pack rules

Fable review · pillars 1, 5, 8. Based on #204 ([PR 207](https://github.com/arunmenon/Engram/pull/207)) and the #200 decision to keep one compiled pack and separate review metadata. #87 handles broader compatibility analysis and #197 owns activation. Preserve guided intake and settled decisions from #201 and #203.

Choose explicit, version-pinned field changes. Compile a private copy in each isolated composition directory. Keep one owner for every type. Only allow tightening optional event fields. Identity, relationship, lifecycle and destructive rule edits require separate migration analysis. Preserve unchanged composition for legacy drafts. The existing owner authorization protects drafts. No cross-tenant catalog listing or new tenant authority is implied.

## Expected outcomes before running tests

- [x] With CRM 1.0.0, requiring industry rejects an account with only account_id for A. B and a reset A accept the same input. Supplying industry succeeds for A. A missing account_id always fails.
- [x] Preserve catalog bytes. Incident and PDLC both define Incident and AFFECTS. The first check correctly rejected this combination. Preserve that negative test. Compose Payments with CRM and PDLC and keep one Account definition. Reject unknown fields, identity rewrites, duplicates and base drift including same-version edits.
- [x] Test owner separation, export, reload, exact reviewed changes and effective identity. A changed catalog must not silently revise the approved artifact.
- [ ] Verify browser review and reset, rerun regressions and obtain independent Fable review. Live and human verification pending.

## Verification · 45203abd

[PR 208](https://github.com/arunmenon/Engram/pull/208) uses versioned group metadata. Version 4 wraps the underlying handoff and records the pinned base and derived definitions. No runtime schema changes. Only catalog templates are selectable. The operator chooses optional fields to require. Local text matching narrows the choices. This does not perform unrestricted natural-language editing. Identity and relationship rewrites are out of scope for this safe operation.

- [x] 28 tests passed across test_workbench_reuse, test_workbench_handoff and test_workbench_catalog. Ruff, mypy and npm run build:workbench passed.
- [x] 2026-12-15 automated implementer run, Chromium 143.0.7499.4, default zoom, localhost 18303, local-scripted author, memory sandbox. Run python tests/e2e/workbench/serve_guided.py and node tests/e2e/workbench/reuse.cjs. Synthetic drafts a47acfba-dc96-4ffc-a141-6849577b6237 (1350×900) and 29104ac4-67bb-4ad5-a69c-350d6d579848 (430×900) selected CRM and reviewed an industry requirement, saved revision 2 and reset at revision 3. Neither width overflowed.
- [ ] Next action · resolve review findings, verify the combined snapshot and report separately on human, live-provider and Spanner coverage. Authenticated draft owners remain the local access boundary.
