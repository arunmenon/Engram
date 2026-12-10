# Bounded neighbour reads at high-degree records (#169)

## What changed
`PackGraph.neighbors` read every link at the starting records, then filtered by link type and cut
to the limit in Python. On Spanner it now asks, in one query per direction, for at most `limit`
links of each requested type at each starting record. Spanner seeks to each range and scans only
the rows it returns (checked with query statistics: 1,920 rows scanned for 1,920 returned across
64 ranges). The answer is unchanged: same rows, same order, same cut. No schema change.

Retrieval reads through the pack selection view (`ComposedReadView`), which hides links that are
out of the selection, rejected, or point at a missing record before they count towards the limit.
The view now reads pages: if hidden links leave a range short, it reads on from the last link
with a doubled page until the range has `limit` visible links or ends. Work follows the limit
unless most of a record's links are hidden.

A request that names no link types still reads every link at the records (no caller does this).
Memory and other backends keep the full read through the default implementation.

## Hosted measurement
Database `projects/portiq-mvp/instances/engram-experiment/databases/engram-fable-perf-20261210`
(regional asia-south1), dedicated to this work. Baseline source `ab3edb79`; candidate is this
branch. One client outside the region (each round trip costs roughly 80 ms), one request at a
time, 15 samples per case after a warm-up call, limit 50. Hubs: `sparse-N` holds 10 links of the
wanted type among N in total; `dense-N` holds N of the wanted type. Single-hub calls ask for
incoming `ORDERED_FROM` links. Every case returned an identical answer before and after
(compared by hash of the ordered rows).

### Through the selection view (the path retrieval uses)
| Call | Rows before | Rows after | Round trips before | after | p50 before (ms) | after | p95 before | after |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| sparse-100 | 211 | 31 | 3 | 3 | 250.8 | 246.3 | 270.4 | 628.8 |
| sparse-1000 | 2,011 | 31 | 3 | 3 | 301.1 | 244.1 | 442.8 | 261.1 |
| sparse-10000 | 20,011 | 31 | 3 | 3 | 751.7 | 250.2 | 830.0 | 637.9 |
| dense-100 | 251 | 151 | 3 | 3 | 248.9 | 259.8 | 259.2 | 272.3 |
| dense-1000 | 2,051 | 151 | 3 | 3 | 297.3 | 260.3 | 318.0 | 281.1 |
| dense-10000 | 20,051 | 151 | 3 | 3 | 782.7 | 260.8 | 870.4 | 289.3 |
| all six hubs, both types, both directions | 44,456 | 722 | 4 | 5 | 1339.1 | 488.3 | 1594.6 | 508.4 |

### Directly on the store
| Call | Rows before | Rows after | Round trips before | after | p50 before (ms) | after | p95 before | after |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| sparse-100 | 110 | 20 | 2 | 2 | 168.2 | 164.1 | 177.2 | 186.1 |
| sparse-1000 | 1,010 | 20 | 2 | 2 | 209.1 | 164.1 | 235.4 | 539.9 |
| sparse-10000 | 10,010 | 20 | 2 | 2 | 365.7 | 164.4 | 391.6 | 172.7 |
| dense-100 | 150 | 100 | 2 | 2 | 168.6 | 175.7 | 180.3 | 186.5 |
| dense-1000 | 1,050 | 100 | 2 | 2 | 181.0 | 174.4 | 201.2 | 187.5 |
| dense-10000 | 10,050 | 100 | 2 | 2 | 395.4 | 175.5 | 443.9 | 187.5 |
| all six hubs, both types, both directions | 22,250 | 380 | 3 | 3 | 572.2 | 281.7 | 634.5 | 304.3 |

"Rows" counts every row the adapter received from Spanner, links and records together.

Before, rows grew with the size of the record; after, they are bounded by the limit. On the
retrieval path a 10,000-link record went from about 780 ms to about 260 ms at p50. For a record
with 100 links there is little to save: p50 is within about 10 ms of before, in either direction.
Two candidate cases on the view path (sparse-100, sparse-10000) had a single slow sample of about
630 ms, which is the p95 at 15 samples; the cause was not investigated.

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
