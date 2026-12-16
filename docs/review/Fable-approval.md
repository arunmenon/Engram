# Independent static review: #198, `1fea9c60..3b0b7d79`, approval and handoff

**Verdict: approve this checkpoint for the draft PR. I found no concrete blockers in the supplied text.** This does not approve merge, activation or closing #198 or #199.

I read only the supplied diff, criteria and `PromptRuns` source. I ran nothing and did not confirm the SHAs. The test, lint and build results are your reports. Parts of `evaluate`, `compare`, `_candidate`, `_scope`, `fingerprint` and `runComparison` were not supplied.

## Concrete blockers

None. These paths hold on reading:

| Property | Basis |
|---|---|
| **Default deny** | No catalog, a lookup error, the wrong principal, a non-admin or a changed source binding all end in 403. |
| **No self-approval** | `package` rejects anyone who saved the same candidate digest in that scope, so another person restoring the draft does not bypass it. |
| **Revocation** | Authority is checked before the transaction and again before commit. A failure rolls back the insert. |
| **Concurrent edits** | `BEGIN IMMEDIATE` covers the draft, run, evidence and insert. A newer running, failed or stale run blocks approval. |
| **Changed-scope evidence** | `exercised_changes` covers added, edited and removed scopes, and is enforced in both the report and the approval gate. |
| **Tampering** | Verification compares the whole package with one rebuilt from current server state. |
| **Audit and activation** | Approval rows survive invalidation. The package records `activation: "none"`, and I see no runtime control write. |

## Evidence to add before marking the criteria met

These are proof gaps, not demonstrated defects.

1. **The gate is not tested against real comparison output.** The fixture hand-builds the record that `eligible()` reads.
   - `eligible()` needs `run["attempts"]`, which `PromptRuns.start()` does not set. The code that might set it was not supplied.
   - A missing or misnamed field returns `False`, so valid runs could never be approved. That is safe but unusable.
   - Pass real `evaluate`/`compare` output, using the controlled Spanner slots and a test-only SDK double, through persistence and into `eligible()`.
2. **Some required denials have no test shown.** The code appears to reject them, but the 18 tests do not cover:
   - memory-only evidence
   - no configured approver catalog
   - another tenant's admin
   - a binding or pack upgrade after approval
   - failed sandbox cleanup at the approval gate
   - a second admin attempting the handoff

## Residual gates

- A live three-arm OpenAI run on Spanner, with actual call counts and verified cleanup.
- Whether live baseline and repeat runs can match exactly. Any difference in entities, links or question results blocks approval.
- #197 import, acknowledgment, activation and rollback. Only the approving admin can call `/handoff/verify`, so #197 needs its own trusted verification path.
- Deployment wiring for `prompt_approvers`. None is in this diff, so approval is off by default.
- Staging digest proof and the #177/Slice 4 dependencies.

## Domain assumptions to confirm

- **Failing baselines:** all three arms must pass. A candidate that fixes a failing baseline cannot be approved. This matches the written criterion but may block useful corrections.
- **Separation of duties:** this applies per credential and exact candidate. One person with two credentials, or an earlier contributor whose text was then slightly edited, could approve.
- **Disabled steps:** guidance changes for a disabled step cannot be approved.
- **Approver loss:** if the approver is revoked, another admin needs a new comparison.
- **Digest meaning:** `completion_digest` must identify a provider completion, not its output text. Otherwise identical valid outputs would be rejected.
- **Slot manifest:** `slot_manifest` is only checked for presence. Confirm that it describes the slot, and that dispatch digests are the proof of which prompt ran.

## Experience verdicts

| Area | Verdict | Non-blocking improvements |
|---|---|---|
| **Functionality** | Pass on static review | Canonicalization errors on malformed verify bodies may return 500. Map them to 422. |
| **Clarity** | Pass with follow-up | Say why approval is unavailable: own draft, missing role, stale run or failed evidence. Show past approvals after invalidation. |
| **AI helpfulness** | Pass with follow-up | The variation and replay prompts are useful. The acknowledgment exists only in the browser, so record it server-side if it matters for audit. State that passing checks does not prove general improvement. |
| **Accessibility** | Provisional pass | Native labels, the legend and the required checkbox are sound. Check focus after the approval form disappears, confirm the new status is announced, and add a download success message. No keyboard or screen-reader evidence was supplied. |

## Handoff

- **Review state:** approved at `3b0b7d79`, static only. Any change to the approval logic needs a focused re-review.
- **Next:** add the real-output contract test and the missing denial tests, rerun on both packs, and record the tested SHA.
- **Tracking:** keep #198 and #199 open. Label current approval evidence as synthetic and browser evidence as simulated. Live acceptance remains unproven.
