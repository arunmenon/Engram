**Verdict: Revise before authoring.** The design has strong foundations—author blinding, paired variants, scenario-family clustering, and pinned Spanner fixtures—but lacks guardrails against repeating the pilot's 34/43 no-intent skew, unobservable clarification labels, asymmetric provider setups, and post-hoc stopping.

**Prioritized Amendments**

1. **Enforce named-intent quotas and split abstention metrics (Realism & Grading).** To avoid repeating the 34/43 no-intent pilot, set explicit per-pack floors for in-catalogue named intents (e.g., ≥60% of everyday cases) and cap no-intent/unsupported share. Report named-intent precision/recall separately from no-intent accuracy, and separate real-log from practitioner-reconstructed everyday cases to expose recall bias.

2. **Pre-register decision and expansion rules (Decision Readiness).** Lock ship criteria before running models: primary routing and downstream citation metrics, latency/cost ceilings, and a fixed dev/holdout split. Replace outcome-driven expansion ("if the apparent winner changes") with pre-specified CI-width triggers on a reserved pool to prevent optional-stopping bias.

3. **Bind labels to router-observable inputs (Grading).** Clarifications like "with multiple matching purchases, ask which one" depend on Spanner record counts a stateless router cannot see. Restrict routing-only labels to what is inferable from text/history, move DB-dependent disambiguation to end-to-end Spanner runs, and report pre-adjudication inter-annotator agreement (κ/α) alongside adjudicated labels rather than masking ambiguity.

4. **Normalize provider contracts and tuning parity (Provider Fairness).** Define how Engram's keyword matcher maps onto multi-turn history, `clarify`, and cross-domain actions alongside Jev and OpenAI Decisions, and cap dev-set tuning effort equally across all three. Require a minimum Spanner-seeded share (e.g., ≥50%) so routing comparisons are anchored to downstream citation quality.

5. **Balance author examples and stratify keyword overlap (Keyword Bias).** The illustration table skews toward anti-keyword traps ("go-ahead", "review passed" distractors), which can prime authors to artificially penalize the keyword matcher. Add natural in-vocabulary examples to author guidance and report results stratified by pack-keyword overlap.
