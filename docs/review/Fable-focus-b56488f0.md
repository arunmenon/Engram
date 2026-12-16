**Verdict: the focus finding is resolved, and I see no new blocker in this diff.**

- **Fix:** `perform()` now calls `setNotice("")` after the guard and before validation. The notice and error updates are batched, so the effect sees an empty notice with the error set and focuses the feedback area. The outdated removal message also clears.
- **Other paths:** Save and Preview share this validation code, so both blank-example and blank-term errors are covered. Clearing the notice on Restore looks harmless.
- **Regression test:** it covers the reported sequence: remove the retired step, save with a blank example, check error focus, correct, save and reload. It runs for both PDLC and Procurement, which closes the earlier Procurement gap. Your reported failure before the fix and pass after it shows the test catches this bug.

**Remaining limits, non-blocking:**
- Preview after removal and blank terminology aren't directly tested, though they use the same fixed path.
- Pressing Save again with the same error unresolved may not move focus back to it, because no state changes to rerun the effect. This isn't caused by the fix.
- My earlier minor notes still apply: `selected === i` versus the `scope` fallback, focus order with several retired scopes, and untested screen reader announcements.

This was a static review of the pasted diff and test only. The Chrome and build results are as you reported, and I didn't check the paste against `b56488f0`.
