# Bounded neighbour reads at high-degree records (#169)

## What changed
`PackGraph.neighbors` read every link at the starting records, then filtered by link type and cut
to the limit in Python. On Spanner it now reads only the requested link types and at most `limit`
rows per (record, link type) range. The result is unchanged: same rows, same order, same cut.

The primary key `(source, type, target)` and the index `GraphEdgesByTarget (target, type)` already
order each range by the other endpoint, which is the order the cut uses, so no schema change was
needed. Other backends keep the previous read through the default implementation.

## Hosted measurement
Database `projects/portiq-mvp/instances/engram-experiment/databases/engram-fable-perf-20261210`
(regional asia-south1), dedicated to this work. Baseline source `ab3edb79`; candidate is this
branch. Client: one laptop outside the region, one request at a time, 15 samples per case after a
warm-up call. One call: `neighbors([hub], ["ORDERED_FROM"], "in", 50)`.

| Hub | Links on the record | Links of the wanted type | Rows read before | Rows read after | p50 before (ms) | p50 after (ms) | p95 before | p95 after | Same rows returned |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| sparse-100 | 100 | 10 | 110 | 20 | 195.5 | 170.1 | 198.3 | 174.1 | yes |
| sparse-1000 | 1,000 | 10 | 1,010 | 20 | 230.0 | 173.2 | 244.3 | 176.8 | yes |
| sparse-10000 | 10,000 | 10 | 10,010 | 20 | 401.4 | 171.8 | 459.2 | 176.6 | yes |
| dense-100 | 100 | 100 | 150 | 100 | 195.1 | 184.8 | 201.4 | 189.3 | yes |
| dense-1000 | 1,000 | 1,000 | 1,050 | 100 | 213.4 | 187.1 | 217.0 | 190.7 | yes |
| dense-10000 | 10,000 | 10,000 | 10,050 | 100 | 420.3 | 182.1 | 431.5 | 189.3 | yes |

"Rows read" counts link rows plus the neighbouring records fetched for the answer. "Sparse" hubs
hold 10 links of the wanted type among unrelated ones; "dense" hubs hold only the wanted type.

Before, rows read grew with the size of the record. After, they are bounded by the limit. Time
before grew from about 195 ms to about 400 to 420 ms; after, it stays near 170 to 190 ms at every
size. Most of the remaining time is the network round trip from the client, so the absolute
figures are not service latencies.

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
- Synthetic hubs, one tenant, no tenant fence, no concurrency, no cold-start timings.
- p99, server rows scanned, bytes and CPU were not collected.
- Only the incoming direction with one starting record and one link type was timed. Several
  starting records, several types, both directions and the fallback for more than 32 ranges are
  covered by unit and conformance tests, not by hosted timings.
- The retriever's paging loop (`_neighbors_all`) was not measured end to end. It now receives the
  same rows for less work per call; its splitting behaviour is unchanged.
- The issue's Finance and Procurement fixtures, the second-tenant overlap check and the frozen
  40-question regression suite were not run. #169 stays open for those.
- The data remains in the database.
