# Focused static recheck: B1, B2, B3 (`4d8b763a..f59d9cc0`)

**All three blockers are clear, with no new blockers in the supplied text.** I ran nothing, so test and browser results are the implementer's. This is not an approval or activation decision.

| Finding | Result | Reason |
|---|---|---|
| **B1** | **Clear** | Any stored copy is now restored. A base mismatch sets `conflict`, and the user chooses which version to keep. |
| **B2** | **Clear** | Each arm returns coded issues with step and pack, shown beside the failed status. "Scripted response" needs exact call and outcome sequences; otherwise it says "call unverified". |
| **B3** | **Clear** | The report is hidden while waiting or after an error. A failed run triggers a refetch, and a failed refetch keeps the report hidden with its own message. |

## Non-blocking follow-ups

- **B1, unresolved conflict:**
  - The probe removes the simulated drift before reopening, then saves without choosing a version. It doesn't show that the choice survives a close and reopen under sustained drift, or that Save is blocked until the user chooses.
  - Assert both, and test the discard choice.
- **B2, misattributed steps:**
  - `zip_longest` compares by position. If `[intent, A, B]` is required and `[A, B]` is sent, A and B are also reported as both missing and unexpected.
  - The arm still fails and the missing step is still named, so this doesn't reopen B2. Use a multiset or sequence diff, and test one missing call among several. The current unit test suppresses all of them.
- **B2, truncation:** There is no `truncated` issue code. Confirm the UI shows truncation per question, or that failure may still have no stated cause.
- **B3, automatic refetch:** Confirm that a refetch returning a newer revision or base can't silently pair it with older editor steps. The end of `runComparison` isn't shown.

## Limitations

- The persistence effect, Save gating, `invalidate()`, `Differences`, `PromptRuns` and the construction of `expected` and `required_calls` are not in the supplied text.
- The browser probe intercepts responses for drift, missing dispatch and interruption. It doesn't test the refetch itself failing.
- The evidence notes don't name `f59d9cc0`, so I rely on your statement that this range was tested.

## Domain assumptions to confirm

1. Every rebinding that matters changes the epoch, scope or bundle digest. In particular, activating a different prompt revision must do so, or a saved comparison could keep an outdated configured arm.
2. `required_calls` lists every enabled step for both PDLC and Procurement, in a deterministic order.
3. Making older drafts and reports stale under the new base format is acceptable. Older versions can't be restored directly.
