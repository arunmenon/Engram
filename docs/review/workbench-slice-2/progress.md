# Slice 2 · Ontology discovery, reuse and tenant isolation

Started 2026-12-15 from integration/engram-ontology-v2 at 5237a899. The target is three independently reviewed draft PRs. No merge, deployment or publication is included.

| Issue | Pillars | Status | Depends on | Next action |
|---|---|---|---|---|
| [#204](https://github.com/arunmenon/Engram/issues/204) | 1, 5, 6, 8 | Done (discovery) | Existing catalog and tenant authority | Obtain policy decision before rollout |
| [#200](https://github.com/arunmenon/Engram/issues/200) | 1, 4, 5, 8 | Done for draft review | #201 and #203 integrated. Independent of catalog publication | Human and live model evaluation |
| [#202](https://github.com/arunmenon/Engram/issues/202) | 1, 5, 8 | Done for draft review | #204 visibility and #200 revision decisions | Broader edits and impact analysis remain open |

## Acceptance and counterexamples

- [x] #204 Compare visibility options and document access by action, ownership, versioning and withdrawal. Show the optional catalog UI. Evaluate a standalone Finance starter against its Procurement dependency. Policy defined. Enforcement across tenants remains a future release gate.
- [x] #200 Preserve a single Payments group for complementary evidence. Distinguish Customer evidence and cross-group links when warranted. Adding evidence later must preserve an approved baseline. Exercise corrections, stale checks, combined retrieval, export and reload. A simple extension must not force another group.
- [x] #202 Pin a shared CRM version, change one inherited rule for tenant A and show a differing validation result for tenant B with the same input. Preserve the original. Verify unchanged reuse, reset, composition, reload, export and conflicting upgrades.
- [x] Combined regression checks include #201 and #203. Separate simulated operator flows from human checks and memory from live backend results.

## Review record

| Task | Tested revision | Evidence and PR | Fable verdict | Blockers |
|---|---|---|---|---|
| #204 | 17b001ff | [PR 207](https://github.com/arunmenon/Engram/pull/207) · 13 catalog and visibility checks passed | Fable approved ac81ef0a and owner controls at 17b001ff, no blockers | Tenant binding required before private listing |
| #200 | 270b0c9c | [PR 208](https://github.com/arunmenon/Engram/pull/208) · 3532 passed, 15 skipped | Approved after corrections at 587e939c and 270b0c9c | None for the draft milestone |
| #202 | c731e2a8 and test 3d408889 | [PR 209](https://github.com/arunmenon/Engram/pull/209) · 28 pack checks and 30 binding/reuse checks passed | Approved after offline rebuild and isolation checks | None for the draft milestone |

Move each task through verification and independent Fable review. Record failed checks, remediation and focused re-review against the tested commit before marking done.

### #204 checks declared before execution

For CRM (accounts and deals) and PDLC (tickets and changes), the API should expose the same public template metadata and deny another owner the draft, its source details and exports. A second credential mapped to the same owner is expected to see both drafts today, demonstrating why that boundary is insufficient for tenant isolation. Private names must never appear in the platform catalog. Finance alone should fail on its Procurement dependency. With all prerequisites explicitly present it should resolve PurchaseOrder. A successful load alone does not authorize publication.

## Earlier combined verification

Local verification snapshot 30679a29 contains the changes from all three branches applied to 5237a899. The branches target integration/engram-ontology-v2 independently. No merge or publication. The browser uses a scripted provider and local isolated memory. Live providers, Spanner and user study remain unverified.

The combined approval check expects Incident AFFECTS Service plus a customized CRM with industry required. An approved version 4 handoff must retain version 3 metadata. Removing a field rule and recomputing the outer checksum must still fail internal verification. Both expectations passed. The owner route independently verified the intact handoff.

## Final combined checks · 41c37929 · Fable approved

Reproduce the tested code locally by applying the patches from 5237a899 through 17b001ff (#204), 270b0c9c (#200) and c731e2a8 (#202) to a fresh copy of 5237a899. Documentation updates do not affect these checks. Snapshot 41c37929 is local only. No integration ref was changed.

| Domain | Expected and observed |
|---|---|
| Payments | Retrieved Customer C42 for P17. F1 1. Five-document first batch, extension and subsequent split covered. |
| Sales | Deliberately wrong Account C99 instead of C42 scored F1 0 and blocked approval. The correct API variant retrieved C42. |
| Incident | Preserved scoped account and id, lifecycle and AFFECTS Service. Operator confirmed the grouped pack and the owner verification endpoint accepted its combined handoff. |
| CRM | Requiring industry rejected an account only in the customized draft. Reset restored admission. Unchanged catalog bytes. Rebuild from the package after catalog drift preserved the rule. A resealed weaker rule was rejected. |
| PDLC | Composed with CRM and Payments. Duplicated Incident and AFFECTS from incident_ops were correctly rejected. |
| Finance | Discovery only. The local example requires Procurement and HR. No pack was added to the catalog. |

- Python unit suite · python -m pytest -q tests/unit with PYTHONPATH=src:scripts. Standalone #200 passed 3532, combined passed 3542. Each skipped 15. Combined emitted 239 warnings. Ruff and git diff --check passed. mypy passed on all nine changed application modules.
- Frontend · npm run build:workbench and node --experimental-strip-types --test tests/workbench*.test.ts passed 20 tests. Chromium 143.0.7499.4 default zoom, 1350×900 and 430×900, 2026-12-15, implementer-run against localhost 18303, synthetic isolated memory, workbench-CVpkMWbf.js and engine 6acbb5408f6cb11187e98bca4ca468f192ad2c6732763d41ef38df71f1b5d5d0.
- Run python tests/e2e/workbench/serve_guided.py, then node tests/e2e/workbench/reuse.cjs and node tests/e2e/workbench/guided.cjs --combined. Reuse tests used 4302c8c5-8489-4006-ab2a-5e437374ca8d and 352377c2-4ad6-4fe5-a9fa-017c2de4ae66 at revisions 1–3. Group tests used 564dffc8-f958-4e3d-b09d-20801be0d65a and afeb3ef1-7c8b-41bc-b307-7a3d783298c3 at revisions 1–14. An additional local browser probe selected Restore revision after each result. Both drafts returned to local-only at revision 15 with approval and sandbox cleared.
- Scripted author tests prove the handoff of context, correction controls and results with synthetic data. They cannot establish live inference quality. Spanner, real tenant authorization, live model behavior, human usability and accessibility review remain open. Verify those separately before rollout. No hosted CI results reported for the drafts at the time of checking.

## Outcome

Fable approved all three bounded milestones and their combined diff, with no blocking findings. Fable independently inspected submitted code and test evidence and did not rerun the tests. All issues remain open. The PRs are drafts. #200 needs human and live evaluation. #202 supports making optional fields required. Broader editing of inherited definitions, suggestions from source documents and migration impact remain open.

The test-only follow-up at 3d408889 was applied to 41c37929 as 7daa935d. All 30 focused reuse and tenant catalog tests passed. Fable approved the follow-up. Synthetic authenticated bindings retained different CRM policies, rejected attempts to select the other tenant and required no live services. This proves offline isolation of policies and principals. It does not change Workbench access control.

**Release gate for #204.** A second tenant must never learn the name of a private derivative through a shared operator login, search, dependency, preview or direct URL. Private listing remains blocked until the server verifies active tenant membership and enforces it on every route. Do not infer ownership from a draft name.
