# Static review: 46ac9800..b98de030

**Verdict: one blocker, in how failed runs are represented.** I found no blocker in paid authority, call ceilings, tenant isolation or quarantine. I read only the supplied text and ran nothing.

## Blocker

**B1. Failed or partial OpenAI runs can show false agreement or name the wrong step.**
Files: `src/context_graph/workbench/prompt_comparison.py`, `demo/frontend/src/workbench/PromptComparison.tsx`

- **False agreement:** If every call fails (for example, a rejected key), both baselines fall back identically and `baseline_variance` is false. The UI then says "OpenAI comparison · gpt-5.2… Both baseline runs agreed" with no verified response.
- **Wrong step:** `output_changes` zips dispatches with receipts by position. If baseline HyDE fails but intent succeeds, the intent receipt is compared with the repeat's HyDE receipt and reported as a HyDE change.
- **Overstated calls:** "N OpenAI calls" counts dispatches recorded before reservation and HTTP, so blocked attempts count too.

The arms do fail their checks, but the summary contradicts them.

**Fix:**
- Compare outputs only when both baseline arms have complete, verified receipts. Otherwise return an explicit "not comparable" state.
- Show "N attempted · M verified" instead of one call count.
- Before the fix, add failing tests for all calls failing and for only baseline HyDE failing.

## Controls that hold on reading

- The grant is keyed by operator and tenant. The server rechecks the ceiling, dataset, base and model before dispatch.
- Each attempt is authorized and persisted before sending. Client retries and redirects are off.
- `generate_text` swallows a revocation error, but later calls recheck authority and the final check quarantines the run.
- Each run gets its own provider and receipts, and each arm its own memory graph. Approval eligibility is always false.

## Non-blocking fixes

- `scripts/compare_openai_prompts.py`: "up to 15 paid calls" is not enforced. Set a `before_call` counter. An exception also leaves an empty output file and loses earlier reports.
- `tests/unit/test_prompt_openai.py`: the receipt-fault test skips the baseline arm. Assert that it fails for missing and mismatched receipts.
- `prompt_openai.py`: pin or clear the OpenAI organization and project, which the SDK can read from the environment.
- `PromptComparison.tsx`: add punctuation after the model name. Label the default and restart buttons "scripted".

## Scope gaps

- **Cancellation:** Only dismissing the confirmation was shown to prevent calls. There is no in-run stop, and nothing shows that closing the browser stops the server. Disclose that calls may continue up to the ceiling.
- **Revocation:** It was tested with simulated HTTP and an in-memory grant change, not a real authority source.
- **Paid browser evidence:** It covers Purchasing only. Delivery's paid CLI runs failed exact graph checks, and no paid Delivery browser run is reported.
- **Traceability:** The browser evidence lacks a run ID, seal and engine digest. Record them.
- **History:** The UI shows only the latest run, so a scripted rerun hides paid evidence.
- **Still open:** distinct approver, #197 handoff, shared sandbox, Spanner, and staging API/worker digests. Keep #198 and #199 open.

## Short verdicts

| Area | Verdict |
|---|---|
| Functionality | Pass for the Purchasing path; failure reporting is blocked by B1 |
| Visual clarity | Reported pass at 430 and 1280 px; I did not see the screenshots. "Baseline runs differed" should separate wording changes from graph or ranking changes |
| AI helpfulness | Useful variance signal; no evidence that guidance improves quality |
| Accessibility | Partial. Named controls, alerts and focus handling are present; full keyboard and screen reader testing is pending |

## Domain assumptions to confirm

- **PDLC:** `APPLIES_TO` is valid in the pack but absent from the fixture's expectations. A domain owner should decide whether it is wrong or the fixture is incomplete. Keep the failure until then.
- **PDLC identity:** A final period changes a decision's identity. Confirm that this strictness is intended.
- **Procurement:** Stock Procurement skips extraction, so its pass says nothing about extraction quality.
- **Model settings:** The sandbox sets `reasoning_effort="none"`, which the LiteLLM path shown does not. Request digests cover only prompt text. Do not assume production parity; record the full settings.
- **Data handling:** Both fixture tenants share one OpenAI key. That suits synthetic data, but real tenant data needs a separate decision.

**Next:** fix B1, rerun the prompt and Workbench suites, then request a focused recheck of the summary logic. Simulated failure responses are enough, so no new paid run is needed. No promotion is implied.
