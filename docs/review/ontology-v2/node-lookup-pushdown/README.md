# Equality lookups on Spanner return only candidates (#167)

## What changed
`find_nodes`, `find_nodes_matching` and `find_latest` fetched the properties of every record of
the type and compared them in Python. On Spanner, equality on text properties is now part of the
query, so only candidate rows come back. The exact comparison still runs afterwards, so answers
are unchanged. A batch is compared as whole
combinations of values, not property by property. Numbers, true/false, lists and unusual property
names are not sent to the database;
those lookups read the type as before.

Retrieval reads through the pack selection view (`ComposedReadView`). Its single lookups already
passed the condition down; its batched lookup (`find_nodes_matching`) read the whole type and now
uses the same narrowed read.

## What did not change
Spanner still scans the type to evaluate the condition: pack properties have no index. The saving
is in rows transferred and decoded, not in rows scanned, so cost still grows with the type, more
slowly. A bounded lookup needs an index on declared business keys, which is a schema change and
is left for a decision under #167.

## Hosted measurement
Database `projects/portiq-mvp/instances/engram-experiment/databases/engram-fable-perf-20261210`
(regional asia-south1), dedicated to this work. Baseline source `ab3edb79`; candidate is this
branch, run back to back. One client outside the region, one request at a time, 15 samples per
case after a warm-up. Every case returned the same records before and after.

### Through the selection view (the path retrieval uses)
| Lookup | Records of that type | Rows before | after | p50 before (ms) | after | p95 before | after |
|---|---:|---:|---:|---:|---:|---:|---:|
| one supplier | 6 | 8 | 2 | 96.2 | 94.5 | 106.3 | 107.6 |
| one order by its key property | 11,130 | 11,132 | 2 | 234.3 | 115.8 | 270.3 | 129.3 |
| one audit by its key property | 11,070 | 11,071 | 2 | 240.1 | 118.3 | 271.3 | 154.7 |
| no such order | 11,130 | 11,131 | 0 | 185.7 | 69.2 | 215.8 | 76.8 |
| 20 orders in one batch | 11,130 | 22,262 | 40 | 664.4 | 118.3 | 711.9 | 129.2 |

### Directly on the store
| Lookup | Records of that type | Rows before | after | p50 before (ms) | after | p95 before | after |
|---|---:|---:|---:|---:|---:|---:|---:|
| one supplier | 6 | 7 | 1 | 48.3 | 47.6 | 90.9 | 58.2 |
| one order by its key property | 11,130 | 11,131 | 1 | 190.5 | 71.7 | 224.0 | 94.4 |
| one audit by its key property | 11,070 | 11,070 | 1 | 189.0 | 68.7 | 226.2 | 75.6 |
| no such order | 11,130 | 11,131 | 0 | 180.4 | 66.8 | 200.8 | 155.2 |
| 20 orders in one batch | 11,130 | 11,131 | 20 | 250.5 | 70.3 | 360.2 | 139.6 |

"Rows" counts every row the adapter received from Spanner. The view makes a second, keyed read to
confirm the records it returns. Each lookup names one text property that holds the record's whole
key; the synthetic records have no separate scope and number.

### Correctness check on the same database
A small set of records with a scope, a number, a session and awkward text (quotes, a backslash, an
empty value, the internal separator character) was written and looked up through the new query
forms: one and two properties, a batch, one and two sessions, number versus text, and latest with
a tie. All eleven expected answers matched.

## Limits of this evidence
- Two type sizes only (6 and about 11,000); the growth curve beyond that was not measured.
- Synthetic records of one made-up domain, one tenant, no tenant fence on the hosted run, no
  concurrency; p99 and server-side rows scanned, bytes and CPU were not collected.
- Timings cover single-property lookups only. Scoped two-property lookups and `find_latest` were
  checked for correctness, not timed.
- A batch is narrowed only up to 500 distinct value combinations; a larger batch reads the type.
- The issue's projection as-of checks, second-tenant overlap check and frozen 40-question suite
  were not run. Not run against the Spanner emulator or Neo4j.

## How to repeat
Load data with `scripts/engram_neighbor_read_probe.py load` (branch for #169), then:
```
PYTHONPATH=src python scripts/engram_node_lookup_probe.py \
  --database <resource> --confirm-database <resource> --label <name> --output out.json
```
