# Slice 3 combined recheck: #198 and #199 at 3eb5f4e8

This is a static review of the supplied text only, and I ran nothing. Test results are as reported in the ledger.

## Verdict

**B1 to B3 are cleared, and I found no new code blockers.** Keep both PRs in draft and both issues open, because the external gates below are unmet.

| Blocker | Verdict | Basis | Remaining gap (non-blocking) |
|---|---|---|---|
| **B1: HyDE coverage** | **Cleared** | The outcome is now set after embedding and reports `not_applied_no_embedding`. `exercised_changes` excludes HyDE, and both `compare` and `eligible` use it, so mixed intent and HyDE drafts also fail closed. | The exclusion is unconditional, so revisit it if an embedder is added. In the new test, `not approval_eligible` proves nothing because scripted runs are never eligible. The direct `exercised_changes` assertion is the real proof. |
| **B2: failed candidate** | **Cleared** | Malformed, rejected and no-response candidates keep both controls, the reason and the attempt counts. Authority is rechecked. Storage, authority and cleanup errors still interrupt. A failed arm cannot pass, because the skipped retrieval outcomes always raise issues. | The tests run without Spanner, so cleanup after a failed candidate is enforced in code but not demonstrated. They also don't assert that the valid Decision was left unwritten after a rejected link. |
| **B3: retired scope** | **Cleared** | Retired steps are visible and removable. Preview and Save stay disabled until they are removed, and valid guidance survived a real save and reload. | Chrome used an injected snapshot, not a real pack upgrade. Test PDLC plus Procurement reduced to Procurement against a genuinely stale server draft. |

## Remaining worker risk (#199)

The new test closes the earlier event-to-digest question **at the ledger layer**. An epoch-only restart reads an r1 event, and an r2 worker is fenced from it. Three risks remain:

1. **Re-pinning can strand accepted events.** The test changes only intent guidance, which has no live API effect, yet r2 still cannot process r1 events. #197 needs a drain, replay or re-admission rule before activation.
2. **Consumer behavior on that fence is not shown.** It could retry, dead-letter or stop. Test `_build_consumer` with a real `tenant_processing_check`.
3. **Atomic failure is unproven on Spanner.** The live trial covers one successful write of one node and one edge. Rejection, rollback and retry cost are still open.

## Domain evidence

| Domain | Supported | Not supported |
|---|---|---|
| **PDLC** | Unapplied HyDE, all three candidate failures, the ledger fence, and one atomic Spanner write with verified cleanup at epochs 207–209. | Real-model extraction quality. The Spanner trial was scripted and all three arms failed strict checks. |
| **Procurement** | Unapplied HyDE, distinct embedding inputs and the ledger fence. | Extraction quality, since it has no profile. The new tests don't explicitly assert the `no_profile` skip. |

- **Ledger test scope:** it uses the same generic event for both packs, so it proves binding behavior, not domain payload handling.
- **PDLC trial failure:** this is a fixture and scoring limit, not a code defect. The expected event ranked first and nothing was missing. The failures came from the `FOLLOWS` link and the second-ranked release. Add a new suite version that expects `FOLLOWS` and scores rank order, and leave v1 unchanged.

## Experience verdicts

| Aspect | Verdict |
|---|---|
| **Functionality** | **Pass for sandbox use.** Comparison, failure reporting and draft recovery now hold together. Strict all-arm approval still prevents approving a draft that fixes a failing baseline, as you chose. |
| **Clarity** | **Pass with follow-ups.** The HyDE and atomic-write notes are clear. A failed extraction also generates secondary intent and HyDE issues, so the root cause should lead. The approval panel omits possible retries and extra model calls. The handoff package lacks the sandbox-only note for intent and HyDE. |
| **AI helpfulness** | **Partial.** Reasons and unused output are reported honestly. Operators still get no safe detail on which proposal type failed or what to change. |
| **Accessibility** | **Conditional pass.** Keyboard removal works and the prompt blocks now have names. The Remove button disappears when used, with no visible focus handoff or confirmation, so move focus to the step list and announce the removal. Screen reader, zoom and contrast evidence is still missing. |

## Gates

**Before merge**
- Run the full unit suite, lint, types, build and browser checks on 3eb5f4e8. The supplied results are not tied to that SHA, and the Spanner trial ran at 1676754f.
- Get CI coverage for #235, which the stacked branch did not trigger.

**Before live acceptance or closing the issues**
- Prove matching API and worker digests in staging, including mismatch refusal.
- Run the production worker entrypoint with real tenant and approver wiring.
- Show two tenants on the same pack with different prompts in a live environment.
- Complete a passing real-model PDLC extraction comparison on Spanner.
- Agree the #197 promotion and in-flight event policy.
- Resolve the Cloud Monitoring export error, since no fix was supplied.
