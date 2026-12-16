**Verdict: no blockers, and the scope warning fix is correct.** This was a static review: I ran nothing, so the replay still needs a passing run.

## Scope warning
- **False message fixed:** an unexpected link is now ignored when the same DesignElement also has a missing `APPLIES_TO` link. Non-matching missing IDs add `undefined` to the set, but the `target !== undefined` check handles that safely.
- **Accepted limitation:** matching is by target only. If an arm has both a renamed decision and a genuinely extra decision on the same element, the hint is suppressed. The raw differences still show, so this omits guidance but doesn't mislead. I would leave it.

## Tests
- **The new case covers the bug:** it adds the missing link to one arm and expects the scope message count to drop from 3 to 2, while all three raw unexpected links remain. If the injected ID or target were wrong, the count would stay at 3 and the test would fail.
- **Earlier gaps closed:** the replay now checks the "Review differences" status, the missing and unexpected entries, and that Procurement shows no scope or retrieval messages. The fresh database requirement is documented.

## Remaining, all low
1. **Differences are checked across the page, not per arm.** `count() > 0` still passes if one arm drops an entry that another arm shows. Scope the locator to each arm, or compare total counts.
2. **The replay is no longer purely recorded evidence.** The header still says "sanitized Spanner evidence", but one PDLC arm now has an injected link. Say so in the header or the inline comment.
3. **The ID guidance copy is unchanged in this diff.** The earlier suggestion to first check whether it is the same decision is still open, but optional.

Finding 1 from the previous review is resolved. Good to merge once the replay passes against a fresh fixture database.
