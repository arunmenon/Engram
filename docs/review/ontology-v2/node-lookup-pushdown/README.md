# Equality lookups on Spanner return only candidates (#167)

## What changed
`find_nodes`, `find_nodes_matching` and `find_latest` fetched the properties of every record of
the type and compared them in Python. On Spanner, equality on text properties is now part of the
query, so only candidate rows come back. The exact comparison still runs afterwards, so answers
are unchanged. Numbers, true/false, lists and unusual property names are not sent to the database;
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
| one supplier by key property | 6 | 7 | 2 | 190.4 | 167.6 | 206.2 | 205.6 |
| one order by business key | 11,130 | 11,131 | 2 | 369.9 | 186.0 | 419.9 | 195.3 |
| one audit by business key | 11,070 | 11,071 | 2 | 375.4 | 185.7 | 386.9 | 216.6 |
| no such order | 11,130 | 11,130 | 0 | 275.5 | 103.4 | 286.3 | 109.0 |
| 20 orders in one batch | 11,130 | 22,260 | 40 | 800.3 | 190.2 | 904.6 | 206.1 |

### Directly on the store
| Lookup | Records of that type | Rows before | after | p50 before (ms) | after | p95 before | after |
|---|---:|---:|---:|---:|---:|---:|---:|
| one supplier by key property | 6 | 6 | 1 | 97.2 | 82.6 | 117.6 | 90.4 |
| one order by business key | 11,130 | 11,130 | 1 | 280.4 | 102.1 | 327.5 | 150.3 |
| one audit by business key | 11,070 | 11,070 | 1 | 276.4 | 102.0 | 347.1 | 110.4 |
| no such order | 11,130 | 11,130 | 0 | 276.1 | 103.3 | 287.9 | 107.6 |
| 20 orders in one batch | 11,130 | 11,130 | 20 | 336.7 | 105.6 | 578.2 | 117.5 |

"Rows" counts every row the adapter received from Spanner. The view makes a second, keyed read to
confirm the records it returns.

## Limits of this evidence
- Two type sizes only (6 and about 11,000); the growth curve beyond that was not measured.
- Synthetic records, one tenant, no tenant fence, no concurrency; p99 and server-side rows
  scanned, bytes and CPU were not collected.
- `find_latest`, repeated keys across scopes and number/text distinctions are covered by unit and
  conformance tests, not by hosted timings.
- The issue's projection as-of checks, second-tenant overlap check and frozen 40-question suite
  were not run.

## How to repeat
Load data with `scripts/engram_neighbor_read_probe.py load` (branch for #169), then:
```
PYTHONPATH=src python scripts/engram_node_lookup_probe.py \
  --database <resource> --confirm-database <resource> --label <name> --output out.json
```
