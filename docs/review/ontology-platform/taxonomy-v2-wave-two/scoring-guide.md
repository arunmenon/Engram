# Wave Two experiment scoring guide

Use the whole question only when its required facts can be represented. For a partial task, score only the narrower question recorded in its lookup, provided the fixture has the source event and the caller can see it. For an unavailable task, check whether the system correctly reports the missing evidence.

| Ontology | Structurally supported | Partial | Unavailable |
|---|---:|---:|---:|
| Customer Support | 0 | 10 | 26 |
| Finance | 0 | 5 | 43 |
| Human Resources | 1 | 3 | 40 |
| Incident Operations | 1 | 11 | 28 |
| Procurement | 0 | 4 | 30 |
| Sales | 0 | 11 | 23 |
| Security | 0 | 10 | 32 |
| Software Delivery | 0 | 15 | 26 |

These are counts of business tasks in the experiment taxonomy. They do not measure retrieval accuracy. An optional field such as a recorded root cause can be absent even on a supported lookup.

Verified at candidate b2207e7a. A clean archive reproduced the pack index, task bindings, reverse index and hierarchy byte for byte. Both structural verifiers passed. Current live tenant settings and restricted cross-ontology access still require runtime checks.

## Final review disposition

Fable accepted the design with nonblocking limits. Round one cost $2.0612 and round two cost $1.9546. Use the structured lookup's full key, answerable question and direction as the contract. Free-text starts, reverse paths, composite-key extraction and Software Delivery seeding need runtime tests. A single-record result cannot establish a complete population.

For review evidence, require a sourced review event and the corresponding relationship. A commit trailer can create a synthetic approved verdict. Verify conditional edges against the actual event payload. Legacy intent weights alone cannot prove a link exists. The expansion backlog is a triage list; validate each entry before implementing it.

The [original first review](reviews/fable-round-1.json) and [final review](reviews/fable-round-2.json) retain all findings and evidence limits. The next separately owned experiment is [ontology-aware ingestion](https://github.com/arunmenon/Engram/issues/177).
