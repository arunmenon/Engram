# Independent static review: #198 checkpoint, `560963aa..4d8b763a`

**Recommendation: changes requested.** I found three concrete blockers, all in the UI's handling of state or evidence. The server-side design for grants, journaling and staleness is sound as far as the supplied text shows.

I read only the supplied text and ran nothing, so the test counts and browser observations are the implementer's. This is not an approval or an activation decision.

## Blockers

**B1. Unsaved edits are silently deleted after a configuration change**
- **File:** `PromptLibrary.tsx`, the load effect and the `sessionStorage` effect in `Editor`
- **Problem:** Recovery only runs when `local.base === data.base`. If the base differs, nothing is restored and no notice appears. The persistence effect then sees `dirty === false` with the default sample inputs and calls `sessionStorage.removeItem(storage)`.
- **User path:** After model or pack drift, saving returns "Reload before continuing. Your edits are still here." Following that instruction destroys the edits.
- **Fix:**
  - On a base mismatch, keep the stored copy and enter an explicit recovery state, as the revision conflict already does.
  - Do not remove the stored copy until the user chooses.
  - Add a UI test covering a base change with unsaved edits.

**B2. An enabled step with no dispatch is labelled "scripted response"**
- **Files:** `PromptComparison.tsx` (`Results`), `prompt_comparison.py` (`compare`)
- **Problem:** The server correctly fails an arm when dispatches don't match. However, it collapses facts, outcomes, dispatches and manifests into one `checks_passed` boolean. The UI then shows every `generated` outcome as "scripted response", even when no call was recorded. The user sees "Review differences" with no difference listed, and the only clue is a low call count.
- **Why it blocks:** The stated criterion is that an enabled step without dispatch must be visible.
- **Fix:**
  - Return allowlisted failure codes per arm, such as `dispatch_missing`, `outcome_mismatch`, `manifest_mismatch` and `truncated`, with step and pack.
  - Render them beside the failed status.
  - Show "scripted response" only when a matching dispatch exists.

**B3. A failed rerun leaves the earlier passing report on screen**
- **File:** `PromptComparison.tsx` (`start`, `report`), with `runComparison` in `PromptLibrary.tsx`
- **Problem:** Rerunning a completed draft is allowed. If the rerun fails, `setRecord` is never called, so the old `complete` comparison still renders "Sample checks passed" under the error. It carries the same draft number, while the server's latest run is `interrupted`. The old report also stays visible during the rerun.
- **Fix:** Hide the report while a run is waiting or has errored, and refetch automatically after a failure so the interrupted state appears.

## Should fix (not blocking)

| File | Issue | Remediation |
|---|---|---|
| `prompts.py` `evaluate` | Failures are discarded with `from None` and no log or reason code. A timeout, rejected sample and authority change look identical. Reports from completed arms are also lost. | Store an allowlisted reason code and the completed arm evidence, marked ineligible. Never store raw exception text. |
| `prompt_comparison.py` `_exercise` | Progress stops at `processed`, so a retrieval failure looks like a post-extraction stop. | Record retrieval start and completion per question. |
| `prompt_runs.py` `latest` | A seal mismatch raises inside `view`. This returns 409 for the whole library, including loading and starting a new comparison, with no recovery path. | Return an `invalid` comparison status without the report, and allow a reviewed fresh run. |
| `PromptLibrary.tsx` focus effect, `PromptComparison.tsx` `start` | Two mechanisms compete for focus when a comparison ends. With a preview or "Saved" notice present, focus may land there instead of on the results. This is a timing inference, not an observed failure. | Use one focus owner, and clear the preview and notice when a comparison starts. |
| `PromptLibrary.tsx` term selector | If a pack upgrade removes a term's target, the selector has no matching option and may display a different, valid one. | Add an explicit "No longer available" option and block saving until it is resolved. |
| `PromptLibrary.tsx`, `prompts.py` | Server validation returns one generic 422. `maxLength` counts characters, while the limit is 8 KiB of UTF-8 for the whole step. | Return safe field and reason codes, and show a byte counter. |
| `test_prompt_comparison.py` | Distinct `run_id` values do not prove isolation, because a fallback UUID is generated after each run. The empty-graph check is the real evidence, and it covers only the graph. | Assert separate store instances and an empty event log and indexes. |

## Future gaps

These are outside this checkpoint and are mostly disclosed:
- Model-backed runs, and sandbox credentials and storage. The HTTP route never passes `execution`, so comparisons use memory even when a Spanner pool is configured.
- A separate approver, conditional approval writes, #197 activation, and verification of API and worker versions.
- A composed PDLC and Procurement comparison with ambiguous approval terms, and comparison runs with HyDE enabled.
- Comparison of entity properties and expected ranking order. Current checks use identifiers and set membership.
- A user-facing cancel control and automated frontend tests. None appear in this diff.

## Domain assumptions to confirm

- `bundle_digest` covers every setting that affects results, including decay, PPR, query limits and engine revision. Otherwise, old evidence could still appear current.
- A binding `epoch` change should invalidate evidence. `compare` checks the epoch, but the journal does not record it separately.
- HyDE always precedes intent. `_expected` requires exact order, so concurrent dispatch could cause false failures.
- Every caller of `PromptDispatch.emit` and `record_text_dispatch` now passes the prompt. Only two call sites are visible here.
- Processing one delivery through projection and then extraction represents the separate production consumers well enough.
- Domain owners accept the fixture expectations, including no extraction profile for Procurement.

## Verdicts

| Area | Verdict | Basis and limitations |
|---|---|---|
| **Functionality** | **Changes requested** | Tenant grants, revision checks, stale evidence, interruption recovery and the no-activation boundary look coherent. B1–B3 remain. Browser concurrency is untested. |
| **Visual clarity** | **Conditional** | The configured and draft layout, inherited and disabled states, and scripted-run disclaimers are clear in code. B2 and B3 can mislead. I saw no screenshots, so this is not a visual pass. |
| **Helpfulness** | **Partial** | Step explanations and the replay warning are useful. Results show hashes and UUIDs instead of readable facts, and the sample contents and expected results are not shown. AI helpfulness was not exercised. |
| **Accessibility** | **Not established** | Native dialog, labels, text-based issue markers and focus handling are good foundations. The focus race, the unnamed results region and status messages inserted with their content need checking. Screen readers, zoom, measured contrast and full keyboard coverage are untested. |

**To close this review:** fix B1–B3 with regression tests. Then repeat the browser check for configuration drift with unsaved edits, a missing dispatch, and a failed rerun after a pass.
