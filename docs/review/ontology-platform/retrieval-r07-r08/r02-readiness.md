# Inputs still needed for R02

The 40 artifact and 28 generic turns establish route behavior against frozen fixture expectations. The Incident Operations and Procurement probes test evidence selection. Neither is a blind comparison of models.

| Input | Available evidence | Decision or artifact still needed |
|---|---|---|
| Domain and intent detection | The earlier Fable research identified TypeSafe AI Jev and a bounded catalogue-selection use case. | Confirm the current API, model version, score/error semantics, batching and retention from primary sources. Freeze expected domain sets and ambiguity/abstention labels across packs before observing outputs. [#130](https://github.com/arunmenon/Engram/issues/130) |
| Candidate text | Retrieval already supplies records, provenance and limited context. The descriptive Entity discovery ticket records a seed-stage gap. | Inspect the exact authorized fields available for each candidate, especially thin Event records. Prepare bounded, reproducible candidate text and distinguish a missing candidate from a poor score. [#83](https://github.com/arunmenon/Engram/issues/83) |
| Ranking comparison | The current tests identify required/forbidden IDs and a subset of ordering constraints. | Review candidate-level relevance labels across software delivery, CRM and explicitly synthetic payments. Pin local cross-encoder model, weights checksum, licence and execution footprint. Pin Jev model and rubric. [#131](https://github.com/arunmenon/Engram/issues/131) |
| Acceptance | Frozen route controls and policy checks give later adapters regression coverage. | Fix quality, latency, resource and cost targets before exposing model results. Retain independent evaluation questions, then verify both real adapters through the selector. [#132](https://github.com/arunmenon/Engram/issues/132) |

This inventory leaves R02 open. It authorizes no external provider calls.
