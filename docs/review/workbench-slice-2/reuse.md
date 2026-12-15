# #202 · Reuse and customize inherited pack rules

Done for draft review · pillars 1, 5, 8. Based on #204 ([PR 207](https://github.com/arunmenon/Engram/pull/207)) and the #200 decision to keep one compiled pack and separate review metadata. #87 handles broader compatibility analysis and #197 owns activation. Preserve guided intake and settled decisions from #201 and #203.

Choose explicit, version-pinned field changes. Compile a private copy in each isolated composition directory. Keep one owner for every type. Only allow tightening optional event fields. Identity, relationship, lifecycle and destructive rule edits require separate migration analysis. Preserve unchanged composition for legacy drafts. The existing owner authorization protects drafts. No cross-tenant catalog listing or new tenant authority is implied.

## Expected outcomes before running tests

- [x] With CRM 1.0.0, requiring industry rejects an account with only account_id for A. B and a reset A accept the same input. Supplying industry succeeds for A. A missing account_id always fails.
- [x] Preserve catalog bytes. Incident and PDLC both define Incident and AFFECTS. The first check correctly rejected this combination. Preserve that negative test. Compose Payments with CRM and PDLC and keep one Account definition. Reject unknown fields, identity rewrites, duplicates and base drift including same-version edits.
- [x] Test owner separation, export, reload, exact reviewed changes and effective identity. A changed catalog must not silently revise the approved artifact.
- [x] Browser review, reset, regressions and independent review passed. Live and human verification pending.

## Verification · 45203abd

[PR 208](https://github.com/arunmenon/Engram/pull/208) uses versioned group metadata. Version 4 wraps the underlying handoff and records the pinned base and derived definitions. No runtime schema changes. Only catalog templates are selectable. The operator chooses optional fields to require. Local text matching narrows the choices. This does not perform unrestricted natural-language editing. Identity and relationship rewrites are out of scope for this safe operation.

- [x] 28 tests passed across test_workbench_reuse, test_workbench_handoff and test_workbench_catalog. Ruff, mypy and npm run build:workbench passed.
- [x] 2026-12-15 automated implementer run, Chromium 143.0.7499.4, default zoom, localhost 18303, local-scripted author, memory sandbox. Run python tests/e2e/workbench/serve_guided.py and node tests/e2e/workbench/reuse.cjs. Synthetic drafts a47acfba-dc96-4ffc-a141-6849577b6237 (1350×900) and 29104ac4-67bb-4ad5-a69c-350d6d579848 (430×900) selected CRM and reviewed an industry requirement, saved revision 2 and reset at revision 3. Neither width overflowed.
- [x] Initial review conditions resolved below. Authenticated draft owners remain the local access boundary.

## PR 209 · c731e2a8 · verification

Fable conditionally approved 45203abd pending an offline handoff rebuild and passing combined checks. The earlier loader reopened the live catalog. The new handoff stores canonical snapshots of every dependency from the tested registry. The verifier replays each allowed change against its base and reconstructs the registry offline. A consistent-looking change to both the rules and the effective template still fails the snapshot and bundle checks.

- [x] Reproduced the missing rebuild and added a same-version catalog change. The archived rule still rejects a missing industry after the catalog changes. Resealing the weakened rule is rejected. The 28 related checks pass, including unchanged CRM and composition.
- [x] Chromium 143.0.7499.4 at 1350 and 430 verified a reload, individual undo, dismissal, reset and saved selection on 0da3b5d6-e5c5-4e11-99c0-fbe912817867 and 292336e5-d13c-4443-9dc5-b3860b791333. A request to make industry optional yielded no tightening suggestion.
- [x] Combined regression and Fable review repeated. See the [milestone ledger](https://github.com/arunmenon/Engram/pull/207).

The catalog UI shows the old and new fingerprints and whether each requested field is still optional. Before validation the full old template is unavailable. #87 owns wider migration and downstream consumer analysis. #197 must key activation by effective identity, since two tenants may use the same CRM version with different rules. No live authorization or deployment is implied.

## Final review · [PR 209](https://github.com/arunmenon/Engram/pull/209)

Fable approved c731e2a8 and combined 41c37929, then approved test-only 3d408889 with no blockers. Combined unit suite 3542 passed and 15 skipped. After adding the offline binding test, 30 focused tests passed on 7daa935d. Reproduce with python -m pytest -q tests/unit/test_workbench_reuse.py tests/unit/test_tenant_catalog.py. Fable reviewed supplied diffs and output without executing them.

Two synthetic TenantBindings retained distinct effective policies after the temporary composition directories were deleted. A rejected an account without industry and B admitted it. Both admitted a complete example. Mismatched tenant hints and cross-tenant principals were rejected in both directions. This checks offline policy selection. It does not provision storage or prove a restart from temporary paths. Use the frozen handoff for offline reconstruction. Workbench draft access remains owner-scoped.

Keep #202 open for broader inherited definition editing, suggestions from new evidence and impact analysis. This slice supports optional-to-required changes only. Human and live verification remain outstanding.
