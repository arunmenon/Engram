# Bounded neighbour reads at high-degree records (#169)

## What changed
`PackGraph.neighbors` read every link at the starting records, then filtered by link type and cut
to the limit in Python. On Spanner it now asks, in one query per direction, for at most `limit`
links of each requested type at each starting record. Spanner seeks to each range and scans only
rows it returns (checked once with query statistics: 1,920 scanned for 1,920 returned across 64
ranges read from their start). A resumed range can scan up to twice the page. The answer is unchanged: same rows, same order, same cut. No schema change.

Retrieval reads through the pack selection view (`ComposedReadView`), which hides links that are
out of the selection, rejected, or point at a missing record before they count towards the limit.
The view now reads pages: if hidden links leave a range short, it reads on from the last link
with a doubled page (capped at 1,000, or the limit if larger) until the range has `limit` visible
links or ends. Work follows the limit unless most of a record's links are hidden. Directions the
selection does not allow for a record type are not read.

A request that names no link types still reads every link at the records (no caller does this).
Memory and other backends keep the full read through the default implementation.

## Hosted measurement
Database `projects/portiq-mvp/instances/engram-experiment/databases/engram-fable-perf-20261210`
(regional asia-south1), dedicated to this work. Baseline source `ab3edb79`; candidate is this
branch. One client outside the region (each round trip costs roughly 80 ms), one request at a
time, 15 samples per case after a warm-up call, limit 50. Hubs: `sparse-N` holds 10 links of the
wanted type among N in total; `dense-N` holds N of the wanted type. Single-hub calls ask for
incoming `ORDERED_FROM` links. Every case returned an identical answer before and after
(compared by hash of the complete ordered rows, including properties and neighbouring records).
The measured links carry no properties; one link with decimal and nested properties was written
and read back unchanged through the store, the view and a full read.

### Through the selection view (the path retrieval uses)
| Call | Rows before | Rows after | Round trips before | after | p50 before (ms) | after | p95 before | after |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| sparse-100 | 211 | 31 | 3 | 3 | 204.0 | 155.7 | 284.0 | 161.3 |
| sparse-1000 | 2,011 | 31 | 3 | 3 | 259.2 | 154.5 | 275.8 | 196.0 |
| sparse-10000 | 20,011 | 31 | 3 | 3 | 648.6 | 160.9 | 722.7 | 189.7 |
| dense-100 | 251 | 151 | 3 | 3 | 198.8 | 165.7 | 217.9 | 188.7 |
| dense-1000 | 2,051 | 151 | 3 | 3 | 246.4 | 164.0 | 269.0 | 171.1 |
| dense-10000 | 20,051 | 151 | 3 | 3 | 709.8 | 165.5 | 820.4 | 179.0 |
| all six hubs, both types, both directions | 44,456 | 716 | 4 | 3 | 1247.4 | 214.2 | 1453.1 | 223.1 |

### Directly on the store
| Call | Rows before | Rows after | Round trips before | after | p50 before (ms) | after | p95 before | after |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| sparse-100 | 110 | 20 | 2 | 2 | 133.5 | 102.7 | 151.1 | 130.7 |
| sparse-1000 | 1,010 | 20 | 2 | 2 | 168.5 | 103.2 | 197.9 | 127.2 |
| sparse-10000 | 10,010 | 20 | 2 | 2 | 275.2 | 101.2 | 320.1 | 108.4 |
| dense-100 | 150 | 100 | 2 | 2 | 131.0 | 110.8 | 154.2 | 124.8 |
| dense-1000 | 1,050 | 100 | 2 | 2 | 167.7 | 108.8 | 414.5 | 121.8 |
| dense-10000 | 10,050 | 100 | 2 | 2 | 274.9 | 114.6 | 308.6 | 146.8 |
| all six hubs, both types, both directions | 22,250 | 380 | 3 | 3 | 461.0 | 176.4 | 530.6 | 186.8 |

"Rows" counts every row the adapter received from Spanner, links and records together.

Before, rows grew with the size of the record; after, they are bounded by the limit. Small records
have little to save, so their timings move within run-to-run noise at this sample size.

## How to repeat
```
PYTHONPATH=src python scripts/engram_neighbor_read_probe.py \
  --database <resource> --confirm-database <resource> load
PYTHONPATH=src python scripts/engram_neighbor_read_probe.py \
  --database <resource> --confirm-database <resource> measure --label <name> --output out.json
```
The loader writes about 22,000 records and 22,000 links and installs the schema if the database is
empty. Use a database nothing else depends on.

## Limits of this evidence
- Synthetic hubs, one tenant, no tenant fence on the hosted run, no concurrency, no cold starts.
- p99 was not collected. Server rows scanned were checked once by hand for the query shape, not
  recorded per case; bytes and CPU were not collected.
- Hidden links (rejected, out of selection) were not present in the hosted data; the paging that
  handles them is covered by unit tests that compare against a full read, not by hosted timings.
- The retriever's paging loop (`_neighbors_all`) was not measured end to end.
- The issue's Finance and Procurement fixtures, the second-tenant overlap check and the frozen
  40-question regression suite were not run. #169 stays open for those.
- Not run against the Spanner emulator or Neo4j.
- The data remains in the database.
