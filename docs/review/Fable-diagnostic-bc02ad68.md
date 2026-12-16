**Verdict: no blockers.** I found one latent logic error to fix or record, plus some gaps in the replay assertions. This was a static review: I ran nothing and did not recompute the hashes.

## Findings

**1. Medium, latent: scope guidance can be wrong when only the ID changed** (`PromptComparison.tsx`, `extraScope`)
- The check fires on any unexpected `Decision:… APPLIES_TO DesignElement:…` link and doesn't look at `arm.missing`.
- If a suite expects that link and the decision ID changes, the same link appears as missing under the old ID and unexpected under the new one. The UI would then say "The sample did not expect this APPLIES_TO link", which is false and contradicts the ID guidance above it.
- The shown PDLC fixture has no links in its scripted answer, so today's output looks correct. The `punctuation` case in `test_explicit_scope_diagnostic` appears to produce the problem shape.
- **Fix:** suppress the message when `arm.missing` has an `APPLIES_TO` link to the same DesignElement. Add a case for it.

**2. Low: the replay checks less than the stated plan** (`prompt-diagnostics.cjs`)
- The plan says to preserve "every original difference and the failed gate". The script asserts only the unexpected `APPLIES_TO` rows. It does not assert the missing or unexpected decision IDs, the provenance links or a visible failed status.
- Procurement asserts only that the ID warning is absent. It should also assert that the scope and retrieval messages are absent.

**3. Low: the replay may not be repeatable**
- It saves a draft, then clicks "Compare draft 1". If drafts persist, a second run may fail or compare an older draft. Document the clean-state requirement or select the newly saved draft.

**4. Low: the ID guidance suggests only one cause**
- A genuinely different decision also triggers it, but the text points only to wording and punctuation. Suggested copy: "Check whether this is the same decision, then compare wording and punctuation with the source."

## Assessment

- **Functionality:** The guidance is limited to PDLC extraction. The retrieval message correctly requires at least one question, no truncation and no differences.
- **Clarity:** The text is short and direct. "This APPLIES_TO link" appears before the link is shown, so "an APPLIES_TO link listed below" would be clearer.
- **Accessibility:** Plain paragraphs placed before the differences give a sensible reading order and don't rely on color. They are not live regions themselves, and the diff doesn't show whether new results are announced. Screen reader behavior remains unverified, as the record says.
- **AI helpfulness:** The guidance explains a confusing hash mismatch without excusing it, and sends the user back to the source. "The graph still differs" prevents successful retrieval from reading as a pass.
- **Regressions:** None evident. Raw differences still render, and scoring, approval and provider behavior are unchanged.
- **Tests and record:** The Python cases separate identity from scope well and check exact differences. The record clearly labels the statements as synthetic reconstructions and keeps the original provider trial as failed.
