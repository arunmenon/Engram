# Independent focused recheck: #198, `3b0b7d79..1715dd0b`

**Verdict: approve for the draft PR. I found no concrete blockers in the supplied text.** This does not approve merge or activation, or closing #198 or #199.

This was a static read of the supplied text only. I ran nothing and did not confirm the SHAs. Test, lint, build and browser results are your reports. `TenantCatalog.authenticate`, `runComparison` and the start of the review click handler were not supplied.

## Prior evidence gaps

| Gap | Status | Basis |
|---|---|---|
| **Real comparison output against `eligible()`** | Closed for record shape | Both packs go through the HTTP comparison endpoint and are read back through the API, with full `attempts`. The real simulated record is rejected. Only a detached copy with `mode` and `approval_eligible` changed passes. |
| **`completion_digest` meaning** | Closed | Identical answers with different completion IDs still meet the uniqueness check. |
| **`slot_manifest` meaning** | Closed for controlled slots | It is asserted equal to the leased slot's manifest. |
| **No approver catalog** | Closed | The endpoint returns 403. |
| **Memory-only evidence, failed cleanup** | Closed at the predicate | `eligible()` rejects both, and the approval endpoint calls it. Neither case is posted to the endpoint. |
| **Second admin handoff** | Closed | Both handoff and verification return 403. |
| **Binding upgrade after approval** | Closed for epoch changes | Mismatched authority returns 403, superseded evidence returns 409, and the stored package is unchanged. A real pack or bundle version change is not exercised. |
| **Another tenant's admin** | **Partly closed** | See follow-up 1. |
| **Malformed verification body** | Closed | The body is canonicalized after authorization and before locking. Failures return 422, and the saved package still verifies. |

## Follow-ups, not blockers for the draft

1. **Strengthen the cross-tenant test before marking isolation met.**
   - The test catalog contains only tenant `b`, so the 403 could come from tenant `a` being absent rather than from rejecting a `b` admin.
   - `authorize()` never compares `principal.tenant_id` with `binding.tenant_id`. It relies on `authenticate(..., tenant_hint=...)`, which I could not see.
   - Test a catalog holding both tenants, with the reviewer as admin only in `b` but still holding a Workbench grant for `a`. An explicit tenant comparison in `authorize()` would be cheap protection.
2. **Give errors focus priority.**
   - The effect checks the approval notice before `error`. If a refresh or verification fails while `notice` is still "Approved", focus goes to the approval status, or nowhere if it is not rendered.
   - The handler may already clear the notice, but that code was not supplied.
   - Check `error` first, and assert focus in the existing failed-verification browser step.
3. **Record one test run at `1715dd0b`.** The 814-pass regression was at `3b0b7d79`, and the later focused results do not name the final SHA. Rerun the selected regression for the combined checkpoint.

## Experience verdicts

| Area | Verdict | Notes |
|---|---|---|
| **Functionality** | Pass on static review | The 422 fix is sound and leaves the digest comparison unchanged. |
| **Clarity** | Pass with follow-up | "Download requested" correctly avoids claiming a file was saved. Still open: explain why approval is unavailable, and show past approvals after invalidation. |
| **AI helpfulness** | Pass | The warning that passing examples does not guarantee improvement appears before the decision. The acknowledgment still appears to be browser-only. |
| **Keyboard accessibility** | Provisional pass | Enter submits the approval, and focus reaches the status on success. The test focuses the button directly and uses pointer-style actions for the checkbox and download. Tab order, keyboard download and error focus are unproven, and no screen reader was used. |

## External gates

These are unproven and do not block the draft:

- A live three-arm OpenAI run on Spanner, with actual call counts and verified cleanup. This includes whether the baseline and repeat runs match closely enough to allow approval.
- #197 import, its own trusted verification path, activation and rollback.
- Deployment wiring for `prompt_approvers`. No wiring was supplied, and approval is denied without it.
- Staging digest proof and the #177/Slice 4 real extraction and retrieval evidence.

## Handoff

- **Review state:** approved for draft at `1715dd0b`, static only. Changes to `authorize()` or the focus logic need a short re-review.
- **Next:** complete follow-ups 1 to 3 on both packs and record the tested SHA.
- **Tracking:** keep #198 and #199 open. Label the SDK evidence as intercepted, the eligible record as synthetic, and the browser evidence as simulated.
