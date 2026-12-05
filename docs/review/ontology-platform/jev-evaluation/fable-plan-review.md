**Verdict: REVISE.** The design is sound and the cost is fine, but five things need pinning down before the first live call; none requires relabelling.

I checked the key against the review: 44 cases (30 development, 14 holdout), 10 with a non-empty intent label and 34 empty, conversations kept within one split, and the $0.122 worst-case arithmetic is right.

## Required corrections

1. **Declare the primary domain target.** The review keeps both `wording_domains` and `expected_domains` but never says which is scored. Jev sees only the question text, so make `wording_domains` / `wording_action` primary and report `expected_domains` only as a secondary, retrieval-evidence figure. Otherwise conv-04-t1 and conv-04-t2 (both holdout) are unattainable.

2. **Say what the split is for.** The thresholds (0.70 / 0.30) and instructions are already fixed, and the label reviewer and contract author saw all 44 questions. Either:
   - freeze the contract now and call the splits reporting strata; or
   - list exactly what may change after development, and record a hash of the contract and key before the holdout call.

   Either way, describe the holdout as "untuned", not "unseen".

3. **Pre-register one headline intent score.** "Intersects an accepted label" alone rewards a predictor that says yes to everything. Add a per-case correct rule:
   - non-empty label: at least one accepted intent and none outside the accepted set;
   - empty label: no intent assigned.

   Keep the detection and extraneous counts as secondary.

4. **Stratify the two broken catalogue descriptions.** `justification` is described as "justified" and `dealchange` as "software change". The second will plausibly fire on every pull-request question, inflating false positives across the 34 empty cases. Both appear only in holdout labels (sa-008, conv-04-t1, control-3). Keep the text verbatim, but report these two intents separately as a catalogue defect and compute the headline over the other seven.

5. **Close the scoring gaps in the decision rule.**
   - State that 0.70 also applies to intents and `needs_clarification`.
   - Map "abstain" to the key's `unsupported`.
   - Define domain scoring as exact-set match plus per-domain precision and recall.
   - Score an errored request as a miss, not a dropped case (retries are off).
   - Say whether sa-019 is also excluded from action scoring; holdout domain n is then 13.

## Limits to state in the claims

- **Sample size:** holdout has 4 non-empty intent cases and 3 wording-level cross-domain cases; development has 1 cross-domain case. Report raw counts, not percentages.
- **Control coverage:** both clarify controls are in development and the only unsupported control is in holdout. Clarify behaviour is a development-only observation, and the abstain path is untested before holdout.
- **`status` near-misses:** sa-010, sa-024, sa-026, conv-01-t1 and conv-05-t1 all ask for a current or superseding state but are labelled empty or `why` only. Flag them as a pre-declared near-miss stratum now, so the defensible empty labels are not reinterpreted after results.
- **Scope of the claim:** this measures whether Jev recovers wording-level domain and intent from synthetic question text. It does not show a retrieval benefit; `expected_retrieval_outcome` is unused. The "advisory until a broader holdout" stance and the no-comparative-domain-claim rule are correct, so keep them.

## Before sending

- Confirm the namespace strings in the questions (`northwind-east`, `incops-east`, and so on) are synthetic and not real tenant identifiers, given the "never send tenant information" rule.
- Add an output-token cap; the cost estimate covers input tokens only.

Fable review cost USD 2.099371.
