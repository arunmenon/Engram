# Overlapping names and concurrent requests (#168, #169, #170)

The three fixes were measured with one client and one company. This run adds the two
checks the issues ask for that were missing: records of two companies sharing names in
one graph, and several requests in flight.

Code under test: integration branch at e8eab9d6, unchanged. This change adds only the
probe (`scripts/engram_overlap_concurrency_probe.py`) and this evidence.

## Setup

Hosted Spanner, database `engram-fable-perf-20261210`, shared instance, one client
process outside the region. Procurement pack. Data: 5,044 suppliers (8 matching in each
of two companies with identical codes and names, 5,000 unrelated), 11,131 purchase
orders, 21 supplier records with 2 to 6,000 source events where two companies share every
supplier name, and six hubs with 100 to 10,000 links.

Each request was first sent alone to fix its answer. Then 48 requests were sent
round-robin at 1, 4 and 8 in flight. A concurrent answer counts as different if it is not
identical to the single-request answer.

## Results

No request failed and no concurrent answer differed from the single-request answer, on
any path at any level.

| Path | In flight | Requests/s | p50 ms | p95 ms | Slowest ms |
|---|---:|---:|---:|---:|---:|
| Text discovery, whole read | 1 | 0.9 | 979 | 1,879 | 2,178 |
| Text discovery, whole read | 4 | 1.7 | 2,271 | 3,349 | 3,549 |
| Text discovery, whole read | 8 | 1.8 | 4,001 | 6,743 | 7,062 |
| Text discovery, search index | 1 | 4.0 | 247 | 305 | 312 |
| Text discovery, search index | 4 | 13.3 | 298 | 359 | 364 |
| Text discovery, search index | 8 | 28.9 | 261 | 336 | 339 |
| Newest source event (#170) | 1 | 4.8 | 198 | 294 | 311 |
| Newest source event (#170) | 4 | 17.0 | 220 | 314 | 331 |
| Newest source event (#170) | 8 | 21.4 | 272 | 788 | 1,000 |
| Neighbour reads (#169) | 1 | 6.3 | 154 | 190 | 273 |
| Neighbour reads (#169) | 4 | 24.0 | 161 | 196 | 208 |
| Neighbour reads (#169) | 8 | 43.7 | 168 | 214 | 218 |

The whole read does not gain from concurrency past 4 in flight: throughput stays near
1.8 requests a second and latency rises with the queue. Whether the limit is the client
decoding rows or the server was not separated. The search index path scales to 8.

### Overlapping names

- Text discovery returned the same answers with the search index on and off for all five
  questions, and no unrelated supplier in any answer.
- Newest source event: 19 of 21 records cited their newest event; the two records with
  6,000 events were answered from the first 5,000 and marked truncated; none was silently
  wrong. No answer contained the same-named record of the other company, and every cited
  event belonged to the record asked about.

### An observation that is not a change in this work

Naming a company in a free-text question did not narrow the answer. "textprobe2 KES-004"
returned the KES-004 supplier of both companies, and so did "KES-004" alone, with no
ambiguity error. The behaviour is identical with the index on and off, so it does not come
from the search index. In `retrieval/artifacts.py` the company check and the ambiguity
error apply only to record types with a declared key pattern, or to identifiers found as
numbers; the example Procurement pack declares no key patterns. This belongs with #93 and
was not investigated further.

## Limits

- "Second tenant" here means a second company inside one graph. A separately fenced
  tenant database was not used: this work is limited to one database.
- 48 requests per level; percentiles above the 95th are close to the slowest sample.
- One client process; all requests share its session pool and its Python interpreter.
- The instance is shared with another benchmark.
- Not run: the Incident Operations pack and the frozen 40-question suite (neither was
  found on this branch), the Spanner emulator, Neo4j, Redis.

## Cleanup

After the run the probe records were deleted and counted: probe suppliers 0 (5,008
before), second-company suppliers 0 (8 before), source-event probe nodes 0 and links 0
(15,468 and 15,447 before).

## Files

- `results.json`: full output, including every single-request answer.
