> Report of the three-arm ingestion benchmark of 9 to 10 December 2026 (issue #177), copied into the repository on 21 December 2026.
> Provider spend figures are removed. The evidence files it names (receipts, scorecards, grading keys) are kept outside the repository, so their links are shown as plain text.

# Jev and OpenAI Decisions in the Engram experiment

## Ingestion under Pillar 2 #177

Run three arms on the same 52 sessions, 250 user turns and 1,223 synthetic events. Use Engram's current ingestion as the control, then run one arm with Jev and one with OpenAI Decisions. Pin the pack bundle, extractor, API delivery schedule, initial graph state and grading key. The tenant's raw ledger receives each event before provider-assisted routing. Both models propose which of the eight ontologies apply. Engram validates the selections and uses its own workers to extract and write evidence. A trace can apply to several ontologies or remain unresolved.

Use only the history available when each event arrives. Compare live pushes, imports, replay and late results. Check tenant isolation with the second tenant. Grade per-event ontology selections, required and forbidden records and links, properties and source citations in hosted Spanner. Include false writes, missed writes and ambiguous outcomes. Measure time through graph availability, worker calls, provider latency, failures, retries and usage. Check the lease against measured worker timings before attempting the full paired runs.

The hosted ledger audit compares event IDs and types to the pinned input. The worker separately reads the accepted event and its visible history from Spanner and checks the context hash before applying each captured decision. A live smoke test accepted and read three events before dispatching one successful request to each provider. The smoke left the graph untouched. The full comparison therefore leaves live routing availability, timeouts, rate limits, and malformed responses in the ingestion path untested. Ledger-before-decision smoke receipt

## Retrieval under Pillars 3A and 3B

Pin one hosted Spanner graph and a question set with independently graded citations. Compare Engram's current retrieval with Jev and OpenAI Decisions in separate arms. First isolate the effect of ontology selection, then add Level 2 and Level 3 taxonomy choices and their links to ontology definitions. Keep question facets such as who, when and why available to Engram when selecting evidence. Use Level 4 tasks for coverage and grading. Engram owns both search and evidence selection.

Include single-ontology, cross-ontology, ambiguous, no-answer and narrower-permission questions, with everyday phrasing and prior-turn references. Report route accuracy and evidence relevance independently, including citation correctness, required evidence coverage, false matches, fallback rate and latency. If testing across graphs produced by the ingestion arms, run that as a separate measurement so changes in stored data are visible.

Use nDCG@5 as the primary ranked relevance metric for answerable questions. Score distinct returned evidence against independently frozen labels: 2 for direct evidence, 1 for useful supporting evidence and 0 for irrelevant evidence. Use the same evidence units and cutoffs for all three arms. Report required-evidence recall@5 and full evidence coverage@5 as well. A cross-ontology answer can rank well and still miss evidence from one ontology. Report citation correctness, correct abstention on unanswerable questions, and any unauthorized evidence separately. Show paired results and question counts overall and for single-ontology and cross-ontology questions.

The hosted evidence handoff maps all 84 amended graph assertions to stable source event IDs and grades across all 15 snapshots. Use the **live-delivery Engram baseline initial snapshot** for the retrieval comparison. Its SHA-256 is `df78c269fff6d0dc29a1b12c1af06ef2303ac7e1e5be265e79187a0da3eef3d4`. This uses ordinary live arrival and gives all retrieval arms the same graph built without a decision provider. The late-delivery graph differed on some invoice facts and belongs in a separate robustness test.

Scope the first retrieval comparison to questions with citable ledger evidence and to Finance questions supported by the stored vendor invoices. All bound source IDs occur in the ledger. The pinned graph fully supports eight of 84 assertions, and none of the 14 required edges resolves. Missing required types include PurchaseOrder, SupportTicket, Change, and TestRun. Tag each question with its expected evidence source. Treat cases that require a missing graph fact or edge as coverage gaps unless an authorized ledger route can establish the answer. Before scoring, rehydrate the pinned fixture through normal ingestion, verify the evidence through Engram's API, and freeze the new keys against that graph. The historical holdout check explains why the older forty question families require their original dataset.

## Provider setup and evaluation

- Use Jev's typed yes/no questions and OpenAI Decisions' predicates as the comparable starting point. Share the event or question state across the ontology predicates. Use choice questions for mutually exclusive decisions where comparison on development examples shows a reason to use them. [TypeSafe System One API](https://docs.typesafe.ai/api/system-one) · [OpenAI Decisions guide](https://developers.openai.com/api/docs/guides/decisions)
- Compare current-event or question-only input with bounded relevant history on development examples. Use the same candidate definitions and information for both providers. Keep provider-specific formatting and any configuration changes in the experiment manifest.
- Tune selection and abstention thresholds per provider and stage on development data. Freeze the model identifiers, schemas, candidate definitions, context rules and thresholds before held-out scoring. Show accuracy and coverage at the chosen thresholds, with counts and representative misses. Keep multi-label cases separate from unclear cases.
- Compare request packing at fixed concurrency with matched inputs, then measure the effect of concurrency separately. Verify each provider's current model and account limits, request isolation, answer completeness under load, malformed responses, refusals, timeout and rate-limit behavior. Check billed usage and estimated cost against the shared experiment authorization before scheduling full runs.
- Run a small credential and contract smoke test before spending on the full comparison. Use approved synthetic inputs, keep the grading key out of provider requests and save sanitized receipts with request hashes, model versions, timing and usage.
- Have Fable review the published experiment setup, held-out evidence and limitations before recommending a provider. Require a material improvement in graph evidence or returned citations, with acceptable false positives, latency and cost. The platforms may have different results for ingestion and retrieval.

## Hosted benchmark results

All 15 runs across the five planned delivery schedules completed on hosted Spanner. The receipt verifier checked the expected ledger event IDs and types, an empty starting state, no dead letters, matching replay snapshots, unchanged second-tenant counts, and verified cleanup. The second tenant was empty, so this checks for unintended writes there. The authoritative run paths are `hosted-luna-pipelined-full` for session import and live delivery and `hosted-luna-pipeline-recovery` for late delivery, turn batches, and replayed session import. The final verification records and hashes are in `~/.local/state/engram/issue-177/final-benchmark-evidence.dE7sBN`.

| Schedule | Exact Jev routes of 1,223 | Exact OpenAI routes of 1,223 | Fully supported required node assertions per arm | Forbidden source matches, baseline / Jev / OpenAI |
| --- | ---: | ---: | ---: | ---: |
| Session import | 384 | 266 | 8 | 8 / 5 / 3 |
| Live delivery | 384 | 266 | 8 | 8 / 5 / 3 |
| Late delivery | 365 | 265 | 9 | 8 / 4 / 4 |
| Turn batch | 384 | 266 | 8 | 8 / 5 / 3 |
| Replayed session import | 384 | 266 | 8 | 8 / 5 / 3 |

These schedules reuse the same 1,223 events. Four schedules also reuse the same per-event decisions. In the replayed import, each initial pass created 1,223 events and acknowledged 1,223 duplicates. Replaying all 2,446 submissions produced zero extraction deliveries. Both provider arms reduced logical extraction work and forbidden source matches. Required graph coverage was identical across arms within each schedule, with all 14 required edges missing at least one endpoint. The evidence supports carrying both routing candidates into retrieval. It leaves a provider choice open.

## Setup and run history

Both providers returned validated decisions for all 1,223 events, with coverage verified against live, batch, import, replay and late-delivery inputs. The one-event smoke test and 28-event hosted pilot completed all three arms. The larger pilot verified ledger parity, replay, cleanup and stable counts in the second tenant. It detected real extraction errors even when routing was correct. Pilot results · Ingestion scorer

The first hosted import attempt exposed a missing authenticated writer binding and cleaned up successfully. The next attempt was interrupted during the Engram baseline and its temporary receipts directory disappeared. A read-only Spanner check on December 9 verified 624 of 1,223 raw events, 816 graph nodes, 1,427 edges, and zero dead letters. The second tenant still had zero events, nodes, and edges. No arm completed in that attempt. Full runner

On December 9 at 19:27 IST, the recovery job verified that the interrupted lease had expired, checked the sandbox owner, and cleared the benchmark data using the fenced cleanup path. It verified zero ledger, graph and worker rows before starting the new baseline. The first import receipt and a separate Spanner read confirmed that ingestion had resumed. The run reuses the pinned Jev and OpenAI decisions, with receipts under `~/.local/state/engram/issue-177/hosted-20261209-rerun`. It starts with session imports, then proceeds through live delivery, late delivery, turn batches, and import replay. The runner checks its code fingerprints before and after every arm.

The restarted baseline's first API import accepted 23 events in 0.32 seconds. The worker made 57 local extraction calls totaling 226.84 seconds before the second import receipt, which arrived 259.60 seconds after the first. The benchmark waits for workers to settle between requests to preserve the delivery schedule. These figures describe the sequential benchmark harness. Provider decision latency is measured separately from the saved Jev and OpenAI receipts.

The Qwen run was stopped by request before any full arm completed. Its partial receipts show 63 accepted events, 47 handled events, and 118 model call records. A read-only Spanner check verified the sandbox was ready and the event and edge tables were empty before the remaining process exited.

The replacement benchmark uses GPT‑6 Luna for extraction in all three arms. Jev and OpenAI Decisions still supply the captured routing suggestions. A four-case extractor probe took 13.61 seconds with serial requests, 1.36 seconds with concurrent separate requests, and 2.16 seconds with one packed request. The packed response proposed one extra link. The hosted harness uses separate requests within an event when the packs' graph reads and writes are independent. It applies completed proposals in pack order and keeps events in ledger order.

The three-arm Luna pilot covered 28 events per arm. All arms passed replay, isolation, and cleanup checks. Each wrote and cited the expected vendor invoice, and each missed the purchase order and its related edge. Luna also avoided the spurious Approval or VendorInvoice that the Qwen runs had associated with that purchase order. The baseline, Jev, and OpenAI routing arms used 70, 9, and 10 extraction calls. The full Luna run started with session import, with receipts under `~/.local/state/engram/issue-177/hosted-luna-full`. The pilot receipts are under `~/.local/state/engram/issue-177/hosted-luna-pilot-live-retry`.

All 19 assisted pilot prompts matched complete prompts from the unassisted arm. One identical prompt returned a different confidence value across repeated calls. The comparison reuses the first valid Luna response for an exact prompt and model configuration. Each arm still writes and verifies its own graph. An earlier Luna attempt stopped with verified sandbox cleanup, and 87 distinct prior responses seeded the replacement. That replacement handled 260 events with 87 cache hits and 562 fresh calls before it was stopped to test larger delivery windows. Prior run identity

The pipelined harness accepts events in windows of 32, prepares up to 12 independent Luna requests concurrently, and preserves the API request shape and ledger order for each delivery schedule. Its first cached 28-event pilot cut the baseline from 110 to 39 seconds, but the two assisted arms wrote an invoice before the source event had been projected, so the invoice lacked its citation. The corrected harness overlaps projection with model inference and checks that source events have been projected before releasing extraction writes. All three corrected pilot arms preserved the invoice citation and passed replay, isolation, and cleanup checks. Baseline time was 95.8 seconds, then 67.9 and 69.4 seconds for the assisted arms. The corrected pilot demonstrated a faster baseline. Total three-arm time was similar to the previous pilot. The full pipeline run has started, with receipts under `~/.local/state/engram/issue-177/hosted-luna-pipelined-full`.

The full session-import baseline processed all 1,223 events, with zero model errors, dead letters, or worker restarts. Replay acknowledged 1,223 duplicates, produced zero extraction deliveries, and left all recorded rows identical. The second tenant stayed empty, and the sandbox was successfully released. Grading against the reviewed checkpoint found eight fully supported invoices, eight incomplete invoices, and 54 missing required nodes across types the configured text extractor cannot propose. All 14 required edges lacked one or more endpoints. Eight forbidden invoice assertions had a match tied to the forbidden source. These results precede the independent grading-key closure and the two assisted arms.

Within the declared extraction types, the baseline fully supported 8 of 16 required nodes. The other 8 invoices existed with missing fields or citations. None of the 14 expected edge types is enabled for extraction in this bundle. Keep the full graph counts alongside the narrower totals so the routing comparison shows both extraction quality and the limits of the current pack configuration. Type coverage and baseline grade

All three session-import arms handled all 1,223 events. Their matched ledger and isolation checks passed, replay left the data unchanged, and cleanup was verified. Jev and OpenAI routing reduced logical extraction requests from 3,042 to 660 and 818 respectively. Both assisted arms reused every Luna response. The grade of every required node and edge assertion was identical across arms. Forbidden invoice matches with a citation to the forbidden source decreased from eight to five with Jev and three with OpenAI. In both cases, two forbidden records disappeared entirely. One additional record with Jev and three with OpenAI remained without the forbidden citation. These are provisional findings for session import. The full benchmark has advanced to the live-delivery schedule.

The session-import baseline issued 2,393 fresh Luna requests during prefetch and reused 649 prepared responses. The Jev and OpenAI Decisions arms issued zero fresh Luna requests because all of their extraction inputs matched responses already in the cache. Use the logical request counts to compare the extraction work each route selected. The elapsed times and billed Luna usage reflect this shared cache and the baseline-first run order. A cold end-to-end latency or cost comparison would also need fresh extraction timings and live decision-provider timings for each arm.

All three live-delivery arms handled all 1,223 events. Resubmitting those events left the ledger, graph, and worker state unchanged in each arm. Cleanup and second-tenant isolation passed for all three. The live scorecard reproduced the session-import result for required assertions and forbidden source citations: eight fully supported nodes and 14 unresolved edge endpoints in each arm, with eight forbidden citation matches in the baseline, five with Jev, and three with OpenAI Decisions. The receipts are `live/*/summary.json`, `live/compare-jev.json`, `live/compare-openai.json`, and `live/ingestion-scorecard.json` under the full pipeline run directory. The benchmark has advanced to late delivery.

Time from first API request to the initial graph snapshot, with fresh / cached Luna requests in parentheses. The hosted times exclude live decision-provider latency.

| Schedule | Engram baseline | Jev | OpenAI Decisions |
| --- | ---: | ---: | ---: |
| Session import | 57m 19s (2,393 / 649) | 32m 28s (0 / 660) | 49m 29s (0 / 818) |
| Live delivery | 39m 29s (0 / 3,042) | 51m 20s (0 / 660) | 29m 09s (0 / 818) |
| Late delivery | 57m 23s (0 / 3,042) | 24m 43s (0 / 651) | 23m 07s (0 / 817) |
| Turn batch | 33m 07s (0 / 3,042) | 24m 14s (0 / 660) | 48m 59s (0 / 818) |
| Replayed session import | 54m 00s (0 / 3,042) | 35m 45s (0 / 660) | 26m 12s (0 / 818) |

These times include worker processing and the snapshot read. They reflect one sequential run per arm on a shared sandbox, with captured decisions and different cache conditions. A provider latency comparison would need live provider calls, controlled cache state, and repeated runs.

Both providers sent `s0002-e06` only to Sales. The configured Sales pack has no text extractor, so the worker skipped Finance and avoided writing two customer invoices as vendor invoices. That explains the two forbidden records that disappeared in both assisted arms. Both providers still selected Finance for the earlier `INV-20931` customer bill, and its incorrect vendor classification remained. Some other improvements were citation-level only. For example, OpenAI left `al1-s02-e07` without a selected ontology and the two wrong citations disappeared, but matching records were still present from other events. Report these differences separately when judging whether routing improved the graph.

Two baseline examples distinguish model classification from graph write behavior. For `INV-90844`, the tool call at `al0-s4-e03` created an invoice with only its ID. Luna later extracted the correct amount, `18400`, from `al0-s4-e05`. The extraction planner puts the amount in creation defaults, so the existing record remained without an amount even though it cited the result. For `INV-20931`, the assistant looked up a customer bill through `billing.get_invoice`. The baseline extractor proposed a `VendorInvoice` for that source. The stored citation points to the billing event while the graph record uses the wrong invoice type. The assisted arms will show whether ontology routing reduces that classification error. They still use the same graph-write rules.

The earlier 20-trace hosted experiment checked two tenants with overlapping business identifiers and distinct fixture data. All four arms reported zero foreign fixture items. The current 28-event pilot observed an empty second tenant before the run, after initial processing, after replay and after cleanup. The full run repeats the count checks at those stages. Current pilot checks

The Jev batch sweep finished on 240 matched events. Sizes one, four and eight returned all decisions at fixed concurrency. Larger sizes had request failures. Size eight changed 106 of 240 selections from the single-event setting and was correct on 31 of 93 independently reviewed events, compared with 32 for single calls. Batch results

| Events per request | Valid decisions out of 240 | Requests rejected | Serial provider request time at concurrency 1 | Exact matches among reviewed events with a response |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 240 | 0 / 240 | 72.52 s | 32 / 93 |
| 4 | 240 | 0 / 60 | 21.09 s | 33 / 93 |
| 8 | 240 | 0 / 30 | 11.56 s | 31 / 93 |
| 16 | 176 | 4 / 15 | 6.22 s | 23 / 69 |
| 32 | 96 | 5 / 8 | 3.40 s | 15 / 41 |
| 52 | 52 | 4 / 5 | 2.19 s | 9 / 20 |

The totals at sizes 16 and above include time on rejected requests and leave decisions missing. The first rejections appeared at size 16. One size-52 request succeeded and some smaller payloads failed, so the observed failures do not establish a universal event or byte limit. Eight was the largest size with no rejections on this fixture. Four and eight changed 95 and 106 selections relative to single calls. The completed hosted comparison therefore uses the pinned single-event decisions. Request receipts

The ingestion scorecard uses the hashed checkpoint and reports coverage, outcomes by ontology, and attribution for required edges. Reconciled ontology routing labels and the independent graph-review amendments are versioned separately. The retrieval scorer passed controlled checks, and all required references in the historical holdout keys match unique prior ingest events. The final retrieval keys still need verification against the shared Spanner dataset. Fable key audit · Retrieval scorer · Historical evidence bindings

The current ingestion checkpoint contains 70 required node assertions, 14 required edge assertions, and 65 forbidden graph assertions. All nine secondary citation references point to an earlier event in the same session under each of the five delivery schedules, including late delivery. This checks source availability. A passing graph grade still requires Engram to write the expected facts and cite those sources in the stored graph. Checkpoint manifest

The checkpoint incorporates the earlier audit's bare-key and order-date corrections. All three remaining nodes with only a key are endpoints of required edges. Of the nine secondary citations, eight supply an exact record key or filter from a preceding tool call. One supplies an account name from a sidebar observation that identifies the same support ticket as the result. The scorecard currently requires exact property values, with decimal equivalence for invoice amounts, and reports summary wording mismatches separately. Conclusions about summary equivalence require a separate evidence review. Graph grading audit

Fable independently rechecked all 84 required assertions against their cited synthetic sources with provider outputs withheld. It confirmed the order-date and paired-call rules and identified several cases that needed consistent treatment. The versioned amendments preserve the original checkpoint. The final score summary links the amended results from all 15 arms to their verified snapshots. The independent source review and input hashes are under `~/.local/state/engram/issue-177/fable-graph-key.07nSL8`. Exact property scores describe conformance to the key's recorded values.

The existing holdout contains 20 hard and 20 everyday question families. The hard cohort maps to 78 unique historical ledger IDs and the everyday cohort maps to 50. No ID in either cohort matches the current 1,223-event delivery manifest. Retain the older questions as a baseline with their original data. To test retrieval against these ingestion results, freeze a key that maps each expected fact to independently reviewed source events in the new corpus. Verify those sources and their graph citations against the selected hosted snapshot before grading. Exact event ID check

The handoff now maps the 84 reviewed-checkpoint graph assertions to 61 unique expected ledger IDs in the new corpus. These are candidate sources for authoring questions. Accept or reject each citation against the hosted snapshot without dropping questions simply because ingestion missed the evidence. Candidate source bindings

The graph checkpoint has 70 required node assertions and 14 required edge assertions across Finance, Procurement, Software Delivery, and Support. HR, Incident Operations, Sales, and Security have no positive graph assertions in this checkpoint. The separate Security checks cover unsupported contractor grants. Graph assertion coverage

The live routing key independently covers 472 events. Late delivery changes the ordered history for 1,092 events. Reuse the live label only where the history matches, and review the changed contexts independently before reporting late-delivery accuracy. Review instructions · Context parity

Fable completed the blind first pass over 751 previously unreviewed live events and all 1,092 changed late-delivery contexts. The checksummed copy in `~/.local/state/engram/issue-177/fable-labels-frozen.BSQ3jO` matches the completed review and passes exact event ID, turn, session, history order, and ontology selection validation. Reconciliation covers 592 cases, including draft disagreements, late selection changes, reviewer-flagged cases, and two previous empty labels that need a status. It uses the same synthetic sources and keeps provider predictions out of the review.

The routing-key assembler verifies a decision for every case, rejects citations outside the event's arrival history, and produces complete live and late keys. The late key reuses the live decision for the 131 events with identical arrival history. An unresolved route is an expected engine outcome. An unsettled grading decision remains visible as an unscored case.

The hosted routing scorer compares the key with decisions the workers actually applied. It verifies the schedule hash, ledger event identity, and shared arrival context. The session-import verification matched all 1,223 Jev and all 1,223 OpenAI Decisions receipts to the intended ledger events.

The first late-delivery baseline handled all 1,223 events, then Spanner aborted a transaction during duplicate replay. The arm failed and verified cleanup. Its original receipts remain under `hosted-luna-pipelined-full/late_results/unassisted`. The recovery run resumes at late delivery in `hosted-luna-pipeline-recovery` and keeps the completed session-import and live receipts. The benchmark driver retries a replay request up to twice only when the storage error is caused by Spanner aborting the transaction. It records each retry separately and still requires matching graph snapshots, unchanged worker state, and verified cleanup.

Both versions of the runner are reproducible from the recorded fingerprints. The original `run_hosted_comparison.py` is preserved as `pipelined-original-run_hosted_comparison.py` in the experiment state directory. All 13 files in each runtime manifest match the corresponding version.

The recovery baseline and Jev arms completed all 1,223 initial deliveries and all 1,223 replay requests each. All seven snapshot tables matched after replay, including the ledger, graph, and worker tables. Sandbox cleanup passed in both arms, and neither needed a replay retry. The OpenAI Decisions late-delivery arm started after the Jev sandbox was released.

The full late-delivery comparison passed replay, isolation, and cleanup for all three arms. Jev exactly matched the reconciled key on 365 of 1,223 events (29.8%) and OpenAI Decisions on 265 (21.7%). The three arms had the same required graph grades: nine fully supported invoice assertions, seven incomplete, 54 missing nodes, and 14 unresolved edge endpoints. Compared with live delivery, the two required assertions for invoice INV-49201 gained the correct amount, and the assertion for INV-90315 lost the expected supplier. Those changes occurred in all three arms. From a baseline of eight forbidden source matches, both assisted arms dropped to four. The completed receipts and reviewed scores are in `hosted-luna-pipeline-recovery/late_results` and `recovery-reviewed-scores` under the experiment state directory. The benchmark has advanced to turn-batch delivery.

For OpenAI Decisions, late delivery changed the forbidden counts from 3 violations, 30 absent, and 9 unattributed matches to 4 violations, 36 absent, and 2 unattributed matches. The six newly absent assertions refer to two invoice records, INV-20877 and INV-20902. In live delivery, both were created from `al1-s02-e06`, where OpenAI selected Finance. In late delivery, that event selected no ontology and neither invoice was written. Separately, OpenAI added Finance on `al1-s04-e03` under late arrival; invoice INV-21044 then gained the forbidden citation to that event. The two records and the changed citation explain the full count difference.


Fable returned all 592 adjudications. The first assembled key differed on 112 events between the live and late versions even though the review summary said they agreed. A separate blind review examined all 112 with both arrival histories. Under a consistent rubric the expected labels agree for this late-delivery schedule. In the reviewed cases the delayed event either did not affect which ontology applied or supplied facts also available in both histories. Both reviews were conducted with provider predictions withheld. The previous key and scores remain in `~/.local/state/engram/issue-177/final-routing-key.u30XN2`.

Using the reconciled key, both session import and live delivery yielded the same exact routing scores. Jev matched 384 of 1,223 events (31.4%). OpenAI Decisions matched 266 (21.7%). Selecting extra ontologies alone accounted for 521 Jev misses and 678 OpenAI misses. These results use the fixed decision settings and grade the full ontology set per event. The required graph assertion grades were identical across arms. The validated keys and both scorecards are in `~/.local/state/engram/issue-177/reconciled-routing-key.Iiep0K`.

| Ontology | Expected selections | Jev missed | Jev extra | OpenAI missed | OpenAI extra |
| --- | ---: | ---: | ---: | ---: | ---: |
| Finance | 269 | 99 | 54 | 91 | 109 |
| Human Resources | 112 | 56 | 56 | 34 | 93 |
| Incident Operations | 205 | 18 | 207 | 15 | 285 |
| Software Delivery | 206 | 5 | 181 | 5 | 309 |
| Procurement | 207 | 30 | 75 | 21 | 103 |
| Sales | 139 | 21 | 85 | 9 | 178 |
| Security | 228 | 98 | 39 | 110 | 42 |
| Customer Support | 181 | 8 | 218 | 5 | 243 |

Both providers most often added Incident Operations, Software Delivery, and Customer Support where those ontologies were absent from the key. Finance and Security were the most frequently missed expected selections for both. An event can contribute to more than one row. Jev's exact-match advantage is larger on single-ontology events (273 of 868 versus 164) than on events with multiple expected ontologies (108 of 324 versus 99). The shared exact scores on 31 events with an empty expected set are 3 of 31 each. This is error analysis at the tested settings. Threshold changes would need a separate development set and fresh evaluation.

All 1,223 inputs use four generic event types, and none triggers a structured projection in the pinned pack bundle. Only Finance, Procurement, and Software Delivery have text extraction profiles. The 28 expected Support tickets therefore measure a capability gap in this configuration. A correct Support routing decision alone cannot create those tickets. Report routing, graph coverage and citation quality separately, and carry these gaps into the retrieval handoff. Pack capability audit · Routing outcomes by ontology
