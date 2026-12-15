# Slice 2 · Ontology discovery, reuse and tenant isolation

Started 2026-12-15 from integration/engram-ontology-v2 at 5237a899. The target is three independently reviewed draft PRs. No merge, deployment or publication is included.

| Issue | Pillars | Status | Depends on | Next action |
|---|---|---|---|---|
| [#204](https://github.com/arunmenon/Engram/issues/204) | 1, 5, 6, 8 | Done (discovery) | Existing catalog and tenant authority | Obtain policy decision before rollout |
| [#200](https://github.com/arunmenon/Engram/issues/200) | 1, 4, 5, 8 | Fable review | #201 and #203 integrated. Independent of catalog publication | Check remediation against Fable findings |
| [#202](https://github.com/arunmenon/Engram/issues/202) | 1, 5, 8 | Fable review | #204 visibility and #200 revision decisions | Verify field-rule changes against frozen templates |

## Acceptance and counterexamples

- [x] #204 Compare visibility options and document access by action, ownership, versioning and withdrawal. Show the optional catalog UI. Evaluate a standalone Finance starter against its Procurement dependency. Policy defined. Enforcement across tenants remains a future release gate.
- [ ] #200 Preserve a single Payments group for complementary evidence. Distinguish Customer evidence and cross-group links when warranted. Adding evidence later must preserve an approved baseline. Exercise corrections, stale checks, combined retrieval, export and reload. A simple extension must not force another group.
- [ ] #202 Pin a shared CRM version, change one inherited rule for tenant A and show a differing validation result for tenant B with the same input. Preserve the original. Verify unchanged reuse, reset, composition, reload, export and conflicting upgrades.
- [ ] Combined regression checks include #201 and #203. Separate simulated operator flows from human checks and memory from live backend results.

## Review record

| Task | Tested revision | Evidence and PR | Fable verdict | Blockers |
|---|---|---|---|---|
| #204 | 17b001ff | [PR 207](https://github.com/arunmenon/Engram/pull/207) · 13 catalog and visibility checks passed | Fable approved ac81ef0a and owner controls at 17b001ff, no blockers | Tenant binding required before private listing |
| #200 | 587e939c | [PR 208](https://github.com/arunmenon/Engram/pull/208) · 3531 passed, 15 skipped | Changes requested at 43ca28de. Rereview requested | Confirm preservation, replacement and invalid reference fixes |
| #202 | 45203abd | [PR 209](https://github.com/arunmenon/Engram/pull/209) · 28 focused checks passed | Requested | Pending verdict |

Move each task through verification and independent Fable review. Record failed checks, remediation and focused re-review against the tested commit before marking done.

### #204 checks declared before execution

For CRM (accounts and deals) and PDLC (tickets and changes), the API should expose the same public template metadata and deny another owner the draft, its source details and exports. A second credential mapped to the same owner is expected to see both drafts today, demonstrating why that boundary is insufficient for tenant isolation. Private names must never appear in the platform catalog. Finance alone should fail on its Procurement dependency. With all prerequisites explicitly present it should resolve PurchaseOrder. A successful load alone does not authorize publication.

## Combined verification in progress

Local verification snapshot 30679a29 contains the changes from all three branches applied to 5237a899. The branches target integration/engram-ontology-v2 independently. No merge or publication. The browser uses a scripted provider and local isolated memory. Live providers, Spanner and user study remain unverified.

The combined approval check expects Incident AFFECTS Service plus a customized CRM with industry required. An approved version 4 handoff must retain version 3 metadata. Removing a field rule and recomputing the outer checksum must still fail internal verification. Both expectations passed. The owner route independently verified the intact handoff.
