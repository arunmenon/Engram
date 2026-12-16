# Slice 3 combined review: #234 at eadced4a, #235 at 036e88c0, base be250e49

This was a static review of the supplied diff, ledger and evidence JSON. I ran nothing. Where a finding depends on code outside the diff, I say so.

## Verdict

| PR | Verdict |
|---|---|
| **#234 runtime (#199)** | **No code blocker found. Keep it in draft.** The atomic Spanner write path and the event-to-digest contract are still unproven. |
| **#235 Workbench (#198)** | **Changes requested.** There are three code blockers, all in evidence integrity or operator recovery. None is a tenant isolation or live-activation breach. |

Keep both issues open.

## Code blockers (all #235)

**B1. HyDE comparisons appear to discard the HyDE output but still count as coverage.**
- **Cause:** `SandboxRetrieval` uses the generated passage only as input to `_embed_query`. `_exercise` in `prompt_comparison.py` builds `SandboxRetrieval` without an `embedding_service`, although the API passes one.
- **Scenario:** An operator drafts harmful HyDE guidance. The call is made, the outcome reads `generated/expanded`, and ranking cannot change. The step counts as exercised, so the draft can become approvable.
- **Evidence fit:** Procurement HyDE text varied on every arm while ranking stayed identical.
- **Caveat:** This assumes `_embed_query` returns nothing without a service. That body is not in the diff, so confirm it first.
- **Fix:**
  - Supply the local embedder and record whether the embedding was used. Otherwise report HyDE as `not_applied` and exclude it from `exercised_changes`.
  - Add a test where two different passages produce different embedding inputs.

**B2. A bad extraction answer under a draft destroys the comparison instead of being reported.**
- **Cause:** Extraction guidance turns on `_atomic`. Any rejected proposal or malformed answer then raises `ExtractionAnswerError` through `compare`.
- **Scenario:** A PDLC draft yields one disallowed link. Both baseline arms have already been paid for. The operator gets a generic 409, the run is marked `interrupted`, and no arms or reason code are kept.
- **Asymmetry:** A baseline without extraction guidance tolerates the same answer and reports it as an issue.
- **Why it blocks:** The criteria require errors and failed comparisons to be shown side by side.
- **Fix:** Record content and model failures as a failed arm with its reason code, receipts and verified cleanup. Keep `interrupted` for authority, storage and cleanup failures. Test both rejected and malformed candidate answers.

**B3. A pack upgrade can lock the operator out of drafting.**
- **Cause:** The editor shows only current `scopes` but submits every saved step.
- **Scenario:** A draft has PDLC extraction guidance, then the tenant's upgraded packs no longer include that extraction profile. The old step is invisible and cannot be removed. Every preview and save is rejected, and older drafts cannot be restored because their base changed.
- **Fix:** List unavailable steps with a remove action, or add a reset for the whole draft. Test upgrade, removal and save.

## Decisions needed

1. **Approval requires the baseline to pass.** Both `compare` and `eligible` need `checks_passed` on all three arms. A draft that fixes a failing baseline, which is PDLC's current state, can never be approved. Failing closed is safe, but it defeats the main use. Consider requiring complete, comparable controls plus a passing candidate, with the exact graph checks unchanged.
2. **Extraction guidance changes write behavior.** Without it, valid proposals survive a partial rejection. With it, one rejection fails the whole event, which presumably then retries with further model calls. Tell operators this before approval.
3. **Intent and HyDE approvals have no live effect.** API search is local-only, yet these drafts can still be approved and handed off. The editor explains this, but the approval panel and handoff file should too.

## Requirements check

| Area | Result |
|---|---|
| **Local-only API (e25bb50d)** | **Pass.** `_prepare_query` makes no provider call with either flag state and audits both skips. The provider rejects non-built-in suites before any attempt. |
| **Tenant isolation** | **Pass statically.** Prompts, drafts, slots and archives are tenant-bound, and a slot aliasing the live database is refused. |
| **Pins and legacy snapshots** | **Pass.** Unbound or mismatched pins are rejected, and the ambient pin leak is fixed and tested for both packs. |
| **Approval** | **Pass on safety.** It enforces a separate admin, rechecks authority before commit, and invalidates on edit or rebinding. |
| **Audit** | **Partial.** Approvals are stored, but they disappear from the UI after an edit. Handoff exports and denied attempts are not journaled. |
| **Staging boundary** | **Pass.** There is no activation path, and the handoff says `activation: none`. |
| **Event-to-digest binding** | **Unproven.** No visible check compares an event's admission digest with the worker's manifest. Point to the existing base check, or assign it to #197. Test an event admitted under r1 and processed under r2. |

## Per-domain assumptions

**PDLC (decision extraction)**
- It depends on model extraction, and a Decision ID is a hash of the exact statement. A wording or punctuation change therefore creates a different entity.
- It is the only one of the two domains whose guidance can affect live behavior today.

**Procurement (structured supplier, no extraction profile)**
- The supplier and its provenance come from deterministic projection. Extraction is correctly skipped as `no_profile`.
- Its pass proves projection, storage and prompt dispatch. It says nothing about extraction quality, and its editable prompts have no live effect.

**Both**
- Each suite has one event and one question, so ranking has nothing to discriminate between. Add distractor events before citing ranked evidence as prompt quality.
- There is no dedicated Finance evidence.

## Empirical model failures (not code defects)

- **PDLC OpenAI failed on all three arms.** Each missed the expected Decision and its provenance, and added a different Decision and an `APPLIES_TO` link.
- **The baselines disagreed with each other.** The candidate matched the repeat control's ID. Extraction requests were identical across arms, so the intent edit did not cause this.
- **Procurement OpenAI passed its checks.** It was marked eligible, but no approval was issued.
- **Next step for PDLC:** Review the fixture without loosening the checks. `explicit_scope_probe` is a reasonable candidate, but `synthetic_suite` currently blocks it from paid runs.

## Evidence gaps and external gates

1. **Atomic extraction has no live evidence.** Every live candidate changed only intent, so `SpannerGraphStore.apply_extraction` never ran. Its tests use mocks, and the 13 emulator tests were skipped. Run one sandbox comparison with extraction guidance.
2. **The production worker entrypoint was not exercised live.** The comparison builds the consumer directly. Verify `_build_consumer` with a real `tenant_processing_check`.
3. **Two tenants on the same pack with different prompts** is covered by unit tests only.
4. **No shipped entrypoint wires real tenants or approvers.** Only `--fixture-prompts` supplies grants, and nothing supplies `prompt_approvers`.
5. **Staging is unproven.** Matching API and worker digests, mismatch refusal and #197 promotion all remain open. The prompt archive directory must also be present and private for both processes.
6. **CI does not cover #235** while it is stacked.
7. **The Cloud Monitoring export error** remains unresolved.

## Experience verdicts

| Aspect | Verdict |
|---|---|
| **Functionality** | **Changes requested.** Drafting, preview, restore, comparison and handoff are coherent, but B1 to B3 break key paths. |
| **Clarity** | **Partial.** Sandbox, paid-call and no-activation labels are strong. Results show hashes and UUIDs, so an operator cannot see what decision the model wrote. Show the synthetic statement beside its ID. |
| **AI helpfulness** | **Partial.** It separates scripted, simulated and real calls honestly. It does not explain why a draft failed or what to change. |
| **Accessibility** | **Conditional pass.** The native dialog, labels, keyboard approval and error focus are good, and the supplied browser run covers part of this at e5e931d3. Removing a term or example appears to drop focus, and the scrollable prompt blocks lack accessible names. No screen reader, zoom or contrast evidence was supplied. |

## Next steps

1. Fix B1 to B3, writing the regression tests first, and settle the three decisions.
2. Run a Spanner comparison with extraction guidance, using a reviewed PDLC fixture and distractor events.
3. Rerun the full unit suite, lint, types and browser checks on the new SHA, then request a focused recheck of `prompt_comparison.py`, `sandbox_retrieval.py` and `PromptLibrary.tsx`.
