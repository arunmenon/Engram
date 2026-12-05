# Retrieval verification

## What the user sees

An incident has eight source events. With a limit of three neighbours, does “most recent” return the newest event, or tell the caller its evidence is incomplete? Does “what originally justified this?” find the historical event? The same cases exercise Procurement orders. The expected IDs come from the fixture and are fixed before each query.

## Integration and regression controls

The seven changed paths on PR #162 match integration commit 48a35307 byte for byte. All 35 tests in test_artifact_route.py and test_resolved_artifact_seeds.py passed on that integration revision. #164 delivered the code and tests. #162 has no remaining difference that blocks R07 or R08.

The frozen d7278342 baseline contains 500 events, 40 artifact questions and 28 generic turns with a session. The remaining 12 questions have no session for the generic route. No conversation history is carried between turns. The checksum manifest verified 18 input and evidence files. The first integration run accepted 500 events and completed all 68 requests. frozen-to-integration.json gives the individual observable differences, including exact IDs and the ranking constraints affected. There were 28 changed artifact turns and zero changed generic turns. These changes predate the new provider policy. The comparison against a more recent pre-R07 run found the same record sets in two different orders, affecting one ordering constraint (last-verified-base-deltas.json).

The starting integration revision passed 96 focused tests. Both revised implementation candidates independently passed 219 regression/conformance tests, with 223 environment-dependent skips. The local checks include ineligible packs, ambiguous vs exact IDs, requested and effective traversal depth, invalid and truncated evaluations, and a legitimate empty-negative control. The R08 tests also force disabled, empty, operational failure, partial evidence and typed refusals at the generic response.

## Reproducing the measurement

Use the Engram repository root and the specified application revision. Set PYTHONPATH to the absolute directory containing this report, followed by the application src and scripts directories. The probe-a and probe-b scripts use the repository's normal event batch API and projection consumer and an allowlisted hosted sandbox from .workbench/spanner-pool-live.json. Existing gcloud credentials are required. Supply the gcloud executable path for the machine running the fixture. Each probe takes an exclusive lease and releases it on exit. A single-slot pool must run the probes sequentially.

Each fixture has four order and four incident records with 2, 3, 4 and 8 source events. The four-event case has a tied latest timestamp. Three repetitions exercise the business key, latest vs historical evidence and text-only search. The first repetition requests a Spanner profile. The others use ordinary execution. Graph-call counts are distinct from SQL and key reads; adapter payload serialization is a local size estimate. Do not interpret it as Spanner bytes scanned. memory-probe.py repeats the questions over the in-memory projector. The full 40/28 regression runner uses the retained R01 inputs and oracle named in the original baseline manifest.

## Scope and tracking

R07 is the retrieval subset of #121; simulation remains open. R08 is the generic route subset of #100; vector and cursor follow-ups remain open. #161 remains the owner for competing domain workloads. The two-pack probes contribute to R02. Candidate text representation, reviewed model-evaluation labels and versioned model research remain prerequisites for later reranking. Each implementation PR remains draft; cleanup and review evidence are recorded separately from implementation.

Individual pass records for each pillar promise are in [regression-gates.json](regression-gates.json). The [R02 inventory](r02-readiness.md) distinguishes present evidence from remaining model-evaluation inputs. To run the grader separately, place the checksum-verified R01 generated/oracle.jsonl beside grade.py in a generated directory; per-question records must refer to the same fixture and pack versions.

### Hosted evidence and scale

The first instrumented hosted run completed 72 calls across both packs. The [results table](probe-a/hosted-results.md) gives stage-level correctness and timeouts by question and degree. The [run conditions](hosted-conditions.json) pin the region, concurrency, neighbour cap and fixture hashes. At degrees 2, 3, 4 and 8 the latest-record request made 24 SDK reads every time, returning respectively 31, 34, 36 and 44 SDK rows across methods. Even at degree eight, only three source events reached citation selection. All three were older than the fixture’s newest event. See the expected and observed event IDs for each trial in the compressed trace.

The recommended first fix is #170. Make an answer claiming “latest” either use the newest eligible source event or disclose that the read limit prevented that conclusion. Historical citation selection is separately observable even below the limit. Issue #168 owns the text-entry measurements, including time spent following candidates after seed discovery. These fixtures establish single-request behavior; production throughput and simultaneous workloads remain under #161.

The [second lease](probe-b/hosted-results.md) used the same business keys and new event IDs. The six newest-event misses and 24 earlier-citation misses reproduced exactly. Text search timed out on zero of 24 requests on the repeat, versus 16 of 24 initially. All 48 text requests together establish a repeatable increase in calls compared with exact-key lookup, while observed latency varied enough to cross the configured deadline on only one run. Both leases passed cleanup. The separate tenant isolation control still requires two tenant identities.

## Final distinct-tenant control

Verified on acc3f789 with two simultaneous authenticated Spanner tenants. Each retrieved only its own source for the same incident and purchase order keys. All four conflicting tenant hints returned 401. Cleanup verified on both databases. A first natural-language request on tenant B exceeded the five-second deadline. The completed isolation control used exact seeds. [Result](two-tenant-result.json).
