# Guided onboarding checks for #201

## Reproduction

Use PYTHONPATH=src:scripts with the repository Python environment. Run `python -m pytest -q tests/unit/test_guided_onboarding.py tests/unit/test_workbench.py tests/unit/test_workbench_explain.py`. Build with `npm run build:workbench` under demo/frontend. Use synthetic records only. Scripted proposals exercise the real local sandbox and retrieval. No live provider, Spanner, production permission or extraction worker is involved.

- Payments should link P17 to customer C42. Sales should link deal P17 to account C42. In each case the alternative field contains C99. When a faulty mapping chooses C99, expect F1 zero, a failed check and C42 preserved. Both correct and incorrect mappings passed their assertions in both domains.
- A named reference into selected CRM can supply the answer type. Removing CRM must suppress that suggestion. An explicitly rejected P18 can be excluded. An unobserved value alone cannot justify exclusion. Conflicting Sales evidence reopens the affected check and leaves the second deal reviewed.
- Incident examples without a producer and with a new producer run locally without provider permission or trust review. The Payments test compares an untrusted source with the explicitly authorized producer. Only a missing answer recovered in the separate untrusted lookup merits a prompt. This diagnostic does not change scoring.

## Browser and operator protocol

Start a fresh empty draft. Describe the relationship, then add the guide, schema and event from the example helper in test_guided_onboarding.py. Cancel the first agent request and verify zero author requests. Confirm a second request, inspect and accept the model, then confirm and run the suggested question. Compare observed identifiers with source values. Repeat starting with only the description. Verify the conceptual proposal still needs real evidence. Use a separate draft for every attempt.

On 2026-12-15, Chromium on loopback port 18302 with a scripted author and the 8moLPXWt build reached the first result from scope entry in 3.50 seconds for Payments at 1350×900 and 3.48 seconds for Sales at 430×900. Each took one explicit author send after cancellation, no manual question, answer, seed, intent or graph entries and no repeated clarification. Payments passed and Sales deliberately failed as expected at revision 11. Both description-only paths stopped before validation at revision 5. These are automation times. The baseline at 581b0384 requires manual question and expected record selection and explicit trust review.

First-time human comparison remains pending. Give separate novice operators the same synthetic materials on baseline and candidate without coaching. Time from first scope entry to results, count manual test fields, repeated questions and help requests, and ask each to explain the incorrect mapping and whether it changed the expected answer. Record failures and elapsed times separately. Do not infer human speed from Chromium.

## Additional comparisons and combined checks

A Chromium replay on 581b0384 at port 18304 took 3.20 seconds on Payments (desktop, revision 12, F1 1). The baseline script entered a question and a statement, selected the answer, seed, seed mode, intent and answer type, reviewed the answer, chose two graph records and confirmed graph review. The candidate used one confirmation for these 11 inputs. Both scripts used one author request and encountered zero repeated questions from this author. The candidate also exercised cancellation before sending. Automated timings include polling and offer no evidence of a human speed improvement.

In the combined tree with 05462de4 on port 18303, a scripted author asked for a link and repeated it with another ID after the operator accepted the cited suggestion. At revision 14, both domains recorded one suppressed repeat and no pending duplicate. Payments returned C42. Sales returned C99 while retaining C42. For a separate trust case on port 18305, add producer billing to the payment event, source_trust to the Customer properties and the untrusted_uncorroborated admission rule. The first lookup missed C42 and the diagnostic identified billing. Confirming that selection once and rerunning found C42 with no further prompt. The test used only the in-memory backend.

### Repeatable candidate smoke test

Build the Workbench first. From the repository root start `PYTHONPATH=src python tests/e2e/workbench/serve_guided.py` in the repository environment. With Playwright available to Node and Chromium installed, run `node tests/e2e/workbench/guided.cjs` from a second terminal. Add `--combined` only when #203 is present. The harness uses disposable data on loopback port 18303. Stop the server after the run. Output gives mode, domain, draft revision and, for scored cases, author call count, F1 and automated elapsed milliseconds.

A plain identifier supports neutral “linked to” wording. Only an explicit role statement in a source or decision justifies “made”. See the paired examples and the neutral wording regression. On source changes the server resets redaction confirmation. The next agent send requires fresh permission. One-request explanation permission does not mutate the draft.
