# Workbench clarification reliability (#203)

## Baseline at 581b0384

Local FastAPI requests through HTTPX, isolated SQLite draft storage, actual ModelAuthor request serialization and engine validation. Scripted LiteLLM replies using tests/fixtures/workbench/incident.json. No external model or Spanner. These probes isolate host behavior and do not establish which reply occurred in a customer session.

| Incident Operations reproduction | Observed |
| --- | --- |
| Answer which service an incident affects. Return the same question reworded under d1 and then d2. | Same sources retained. Two new blocking questions across three authoring rounds. |
| Add an unrelated UTC note after answering d0. | All four sources and the answer were present. Prior proposal and original question were absent from the request. |
| Return no clarification in the intervening round. | The request on round three lacked the original question even with unchanged sources. |
| Return a pack without edges or retrieval and no model questions, keeping the requested incident_status intent. | Engine rejected the missing intent. The host returned retrieval-evidence-status in all three rounds. After the answer, it was displayed but no longer a missing readiness item. |

## Expectations recorded before regression checks

For the operator applying saved answers, an Incident-to-Service decision must remain intelligible after a new source, even if answered with one word. A repeated linkage question must not be counted as a new unresolved choice. A genuinely new service role must remain available. In Sales, Deal-to-Account and Contact-to-Account both reference Account but involve different relationships. Resolving the former must not decide the latter, even if an ID is reused. Both domains must keep prior answers on a harmless upload, surface a material conflict once and avoid sending removed evidence. A retry must not turn an unresolved conceptual proposal into an accepted pack. Compare raw replies, submitted context, displayed choices, rounds and readiness.

## Where context is lost

1. The operator answers a blocking question. Workbench saves the text in `content.decisions`, keyed only by the agent's question ID. The original question and its consequence remain in the proposal.
2. On a source edit, `save` in the Workbench API drops the previous authoring context. This existing behavior protects removed excerpts from being sent again. Simply forwarding the old proposal would violate that protection.
3. With unchanged inputs, `proposal_context` includes the latest proposal. Once a decision falls out of that proposal, an older answer such as “yes” can survive without its question. The structured expected-answer fields are deliberately excluded from authoring requests and should remain excluded.
4. The API readiness calculation and OperatorFlow pending count look for the exact ID. A fresh ID can reopen a settled decision. Conversely, if a different question reuses an ID, the UI looks up the previous answer for the new textarea. The explanation path also pairs the current question with the old answer by ID.
5. When the only engine error is an unsupported intent on a proposed pack with no edges, `clarify_missing_retrieval_evidence` can generate a question itself. It returns a conceptual proposal with no pack. On the next round that proposal still has no previous pack, so the initial-draft fallback can fire again. An already answered ID prevents a new readiness item but the UI renders the entire question list.

A resolved business choice and an executable relationship are separate requirements. An operator can resolve which service an incident affects while the pack still fails to implement that relationship. Report that implementation failure separately. Never use question suppression as evidence that a pack passed validation.

## Candidate checks

Run `PYTHONPATH=src:scripts python -m pytest -q tests/unit/test_workbench_clarifications.py` in the repository environment. In both Incident Operations and Sales, two scripted rounds after first authoring retain the answered question when the decision queue becomes empty. The third round with a changed ID suppressed the repeated choice while presenting the distinct one. Adding a conflicting policy elicited one clarification per domain. The host fallback stopped unchanged requests before another model call. The matcher covers conservative phrasing variants and cannot guarantee arbitrary semantic equivalence.

Implementer UI check, 2026-12-15 IST, branch fix/203-onboarding-decision-retention, synthetic author and local SQLite, no external requests. The browser used the candidate working tree before commit, bundle workbench-DFfqLy4V.js and backend 6b756e7dca49f4fb8fcb6b6bda07a98fd26d87c1b7e36f3db0c6e18c145fc3c2. Local Chromium via Playwright, 127.0.0.1:18301, default zoom, operator qa. Fresh test copies only, from revision 1 to 6. Local screenshots in /private/tmp/203-{1350,430}.png.

- Sales (1350×900, draft 83c37792-c6a0-4543-a340-b77684104255). Select the deal to account example. Expect account_id and no silent application. Observed the expected suggested answer and an editable saved answer after explicit application.
- Payment example (430×900, draft 95ed1c6b-0af9-4949-aa29-327b4a5619b7). Select the payment to customer example. Expect customer_id, never account_id. Observed the correct source and mapping. These are sample events, not a verified Finance deployment.
- In both cases a deliberately repetitive author returned the same question on round two. The workspace recorded one repeat and zero pending duplicates, showing a blocker rather than claiming a working pack. No horizontal overflow. Functionality and clarity passed for these interactions. AI helpfulness with a live provider, human comprehension and assistive technology were not exercised.
