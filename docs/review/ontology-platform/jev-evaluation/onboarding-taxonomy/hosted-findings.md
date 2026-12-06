# What the hosted graph actually returned

Two fresh runs used the pinned eight-domain bundle, the normal event-ingestion and artifact-retrieval APIs and an isolated Spanner lease. The first ingested the 15 original topology events. The second ingested 30 events, including a second employee, invoice, order, approval and other records with similar identifiers. Both leases report verified cleanup. The synthetic test principal had access to the compared fixture records.

| Pack and narrow lookup | Original wording, 15 events | New wording with distractors, 30 events |
|---|---|---|
| Procurement: approval to employee | Passed | Missed employee and link |
| Finance: invoice to order | Passed | Missed order and link |
| Security: grant to employee | Passed | Passed |
| Sales: commitment to release | Passed | Passed |
| Incident Operations: incident to deployment | Passed | Passed |
| Support: ticket to incident | Passed | Passed |

Passing requires the expected target, directed edge, both required node citations, a successful untruncated response, and zero forbidden citations. In the second run, all 15 synthetic distractor event IDs were forbidden; none appeared in the six responses. Explicit-ID reads are a separate control, not proof that a natural-language lookup works. Both wording and distractor count changed between runs, so these results do not identify the causal variable. The tests demonstrate narrow record/relationship lookups, not whole business jobs, historic entitlement, or enterprise completeness.

[Original questions and expected evidence](../eight-domain/topology-search-controls.json) · [Baseline result](hosted-controls.json) · [New questions and deterministic distractor construction](hosted_near_miss.py) · [Distractor result](hosted-near-miss.json)

## Follow-up separating wording from additional records

Two further hosted runs varied one input at a time. All four leases were released with verified cleanup.

| Question wording | 15 original events | 30 events including near matches |
|---|---:|---:|
| Original wording | 6/6 | 6/6 |
| Fresh paraphrases | 4/6 | 4/6 |

The approval and invoice paraphrases lost their expected links on both datasets. Their original wordings passed on both. In this fixture, the failure tracks question wording; the extra records were unnecessary to reproduce it. No distractor citations appeared. These controls do not pinpoint the responsible code or establish reliability on all paraphrases.

[Reworded questions on original data](hosted-reworded-only.json) · [Original questions with distractors](hosted-distractors-only.json)

## Sales and Software Delivery checks

A fifth leased Spanner run exercised three fresh business questions through the discovery API, with required source event IDs and forbidden near matches chosen before querying. All three responses contained the target, expected directed link, and required citations, with zero tagged forbidden citations and no reported truncation. Cleanup was verified.

- Sales returned the change linked to DEAL-610. A second deal had a longer, similar ID and a change with the same number in another repository.
- Software Delivery traced the password-reset requirement to its specification and returned the two related design versions for a replacement question. Events from the separate newsletter fixture were forbidden. The assertions cover the specified source events; they do not certify that every returned node was necessary.

This brings the tested narrow business behaviors to nine of the twelve declared intents. These API checks observe the returned evidence and do not instrument which internal classifier branch produced it. PDLC impact, preflight and completeness have no dedicated hosted case in these receipts. [Questions and fixtures](hosted_additional_paths.py) · [Results](hosted-additional.json).

## Later explicit-route controls

A sixth Spanner lease supplied the known task and starting records directly to the ordinary retrieval endpoint. Impact returned the incident affecting the billing component and excluded the shipping incident. Preflight returned the failed test run for the correct change. Completeness received one reviewed change and one unreviewed change, reported one confirmed review and one missing link, and returned only the unreviewed change. Each passed the predeclared citation and truncation checks; cleanup was verified.

All twelve declared tasks now have at least one narrow hosted behavior check. Nine were tested with natural-language discovery, and the three above used explicit task and seed selection. A passing narrow lookup does not certify all related business jobs. [Grading key](explicit-evidence-key.md) · [API requests and responses](hosted-explicit.json) · [Per-route results](route-observations.json).
