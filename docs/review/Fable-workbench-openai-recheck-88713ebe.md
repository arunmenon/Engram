**Verdict: CLEAR. B1 is resolved on the supplied text.**

**Why**
- **False agreement:** Comparison now requires both baseline arms to have no issues and identical dispatches. Failed or missing receipts raise `unverified_completion`, so `baseline_variance` becomes `None` and the UI says the comparison is unavailable. Older reports without the new field also show as unavailable.
- **Wrong step:** Output changes are computed only when comparable. By then, each arm's receipts match its dispatches in order, so the strict zip cannot misalign steps.
- **Overstated calls:** `attempts` increments after `before_call` succeeds, so blocked reservations are excluded. The UI shows attempted and verified counts separately.
- **Tests:** The new cases cover total and first-HyDE failure in both domains. Total PDLC failure raises and interrupts, so no report can claim agreement.

**Non-blocking**
- No shown test asserts `baseline_comparable is True` for a successful provider run. A regression to "always unavailable" could go unnoticed, so add that assertion to `test_workbench_paid_authority`.
- "Attempted" means the SDK call was entered, not that OpenAI received it.

**Assumptions**
- Receipts are appended only after response validation.
- Dispatch records contain no per-run values. If they did, the result would be a false "unavailable", not false agreement.
- Unshown code feeds `issues` as its visible use suggests.

**Limitations**
- I reviewed only the supplied diff and ran nothing. Test, build and browser results are as you reported.
- The browser check used an intercepted response, and no paid run has exercised the revised display.
- I did not recheck the replay changes or anything else outside B1.
