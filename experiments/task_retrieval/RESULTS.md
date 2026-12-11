# Results (run of 2026-12-11, Spanner)

Not independently reviewed. One synthetic tenant, 48 questions, no confidence
intervals: differences of a few hundredths are within noise.

## The run

- Backend: Cloud Spanner, regional `asia-south1`, client on a laptop (one round trip is about 86 ms).
- Graph: 1,398 nodes, 2,403 edges, digest `01911df26c36...`. The in-memory reference build has the same digest.
- Records extracted: 77 incidents, 26 invoices, 24 purchase orders, 24 constraints, 7 support tickets, 5 decisions, 5 employees, 4 approvals, 1 deployment, 1 sales commitment.
- Record-to-record links: 10 invoice-to-order, 1 ticket-to-incident. No access grants or deals were extracted.
- Full tables for every arm, order and slice: `out/results.md`, `out/scores.json`.

## Retrieval, held-out questions (36)

Evidence order `records_first` was chosen on the 12 development questions
(baseline nDCG@5: records first 0.406, events first 0.312, events only 0.206).

| Arm | nDCG@5 | Required evidence in top 5 | Right to answer or abstain | Median ms |
|---|---|---|---|---|
| baseline | 0.395 | 0.516 | 0.778 | 1699 |
| jev:ontology | 0.409 | 0.548 | 0.833 | 1278 |
| jev:task | 0.409 | 0.548 | 0.833 | 1146 |
| jev:task+intent | 0.405 | 0.516 | 0.833 | 1138 |
| openai:ontology | 0.386 | 0.516 | 0.806 | 1235 |
| openai:task | 0.386 | 0.516 | 0.806 | 1360 |
| openai:task+intent | 0.382 | 0.484 | 0.806 | 1528 |
| label:task (key's task) | 0.378 | 0.516 | 0.833 | 1384 |
| fixed:why | 0.338 | 0.419 | 0.778 | 1652 |
| fixed:what | 0.391 | 0.500 | 0.778 | 1706 |
| fixed:how_does | 0.476 | 0.645 | 0.778 | 1552 |

What this shows:

1. **Naming a task changed nothing.** Each provider's task arm scores exactly as its ontology arm. Even the answer key's own task (`label:task`) does not beat the baseline. On this graph the hypothesis is not supported.
2. **Why:** the graph has 11 record-to-record links. A task's contribution is the links it follows, and the baseline already follows the invoice-to-order link when the question names the invoice.
3. **Restricting to the chosen ontologies is within noise:** +0.014 for Jev, -0.009 for OpenAI.
4. **Records matter more than any routing choice.** Events only scores 0.178; adding record evidence gives 0.395. Questions asked from a new session score 0.000 on events alone and 0.350 with records.
5. **One event-search intent stands out.** `how_does` for every question scores 0.476 against 0.395; `why` scores 0.338. Not explained yet.

## Routing accuracy, held-out

| | Jev | OpenAI Decisions |
|---|---|---|
| Top ontology correct | 32/34 | 30/34 |
| Ontology set exactly right | 9/34 | 17/34 |
| Chose a task when one fits | 15/29 | 16/29 |
| Top task is a labelled task | 15/29 | 13/29 |
| Chose a task when none fits | 0/7 | 0/7 |
| Shared intent is a labelled one | 34/36 | 25/36 |

Both choose the right ontology. Both leave about half the task questions
without a task (threshold 0.70). OpenAI Decisions returned an unreadable answer
for one development question (d07) twice.

## Storage findings (Spanner)

| Stage | Spanner | In-memory reference |
|---|---|---|
| Submit 1,223 events | 1.9 s | 0.1 s |
| Projection | 718 s (1.7 events/s) | 0.1 s |
| Extraction writes (9,157 cached answers) | 319 s | 0.9 s |
| Record search, median per call | 1,251 ms | about 5 ms |
| Event search, median per call | 870 ms | about 5 ms |

- **Projection does not batch.** A flush costs about 0.6 s whether it carries 1 event or 20 (`profile_projection.py`: write 1 node 175 ms, 20 nodes 181 ms; 1 edge 238 ms, 33 edges 270 ms). The 100 ms batch timeout is measured from the start of the previous flush, so it has always expired: 159 flushes carried 1 event, 306 carried 2, 3 carried 3, against a configured batch of 50.
- **Reads are slow.** A record search takes over a second, about 15 round trips' worth. Not profiled.
- **The record search index takes about 10 minutes to create on a new, empty database.**
- **Stored JSON comes back with sorted fields,** so extraction prompts differed between backends until the scaffold sorted payload fields before submitting.

## Data findings

- **Duplicate incidents break lookups.** The extraction model invents the incident's scope, so one incident becomes several records (77 incident records). Five held-out questions got "Several records have this identifier" (HTTP 422) from the record search and no record evidence.
- Vendor invoice numbers such as `KD-INV-20931` are stored as `INV-20931`.
- A record's provenance names one source event, although several events may state it.

## Cost (estimate, not an invoice)

Extraction answers were fetched twice (payload field order changed): about
15.9 M input and 0.30 M output tokens in 18,093 calls. Routing: 281 requests.

## Rerun with L3 capability bindings (2026-12-11, Spanner, same graph)

The taxonomy's own L3 bindings (`verified_graph_elements` in
`inputs/taxonomy/hierarchy.json`) were loaded for the 39 capabilities that have
them. The decision models scored capabilities next to L4 tasks.

Routing, held-out, 29 questions with a labelled task or capability:

| Selected (0.70 or more) and correct | Jev | OpenAI Decisions |
|---|---|---|
| L4 task | 15/29 | 13/29 |
| L3 capability | 24/29 | 17/29 |
| Selected something when nothing fits | 1/7 | 1/7 |

Retrieval, held-out, records first, nDCG@5:

| Arm | Jev | OpenAI Decisions |
|---|---|---|
| ontology only | 0.409 | 0.386 |
| L4 task (0.70 or more) | 0.409 | 0.386 |
| L4 task (top ranked) | 0.406 | 0.382 |
| L3 capability (0.70 or more) | 0.411 | 0.388 |
| L3 capability (top ranked) | 0.411 | 0.388 |

Baseline 0.395; the answer key's capability 0.378.

L3 routing is clearly easier for the models. Retrieval does not move: with a
capability named, the record search returned the same answer as without it for
30 of 36 held-out questions (Jev). The graph still has 11 record-to-record
links, so there is little for any binding to follow.
