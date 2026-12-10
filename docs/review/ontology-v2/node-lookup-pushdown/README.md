# Equality lookups on Spanner return only candidates (#167)

## What changed
`find_nodes`, `find_nodes_matching` and `find_latest` fetched the properties of every record of
the type and compared them in Python. On Spanner, equality on text properties is now part of the
query, so only candidate rows come back. The exact comparison still runs afterwards, so answers
are unchanged. Numbers, true/false, lists and unusual property names are not sent to the database;
those lookups read the type as before.

## What did not change
Spanner still scans the type to evaluate the condition: pack properties have no index. The saving
is in rows transferred and decoded, not in rows scanned, so cost still grows with the type, more
slowly. A bounded lookup needs an index on declared business keys, which is a schema change and
is left for a decision under #167.

## Hosted measurement
Database `projects/portiq-mvp/instances/engram-experiment/databases/engram-fable-perf-20261210`
(regional asia-south1), dedicated to this work. Baseline source `ab3edb79`; candidate is this
branch. One client outside the region, one request at a time, 15 samples per case after a warm-up.

| Lookup | Records of that type | Rows returned before | after | p50 before (ms) | after | p95 before | after | Same answer |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| one supplier by key property | 6 | 6 | 1 | 48.4 | 59.7 | 52.9 | 76.9 | yes |
| one order by business key | 11,130 | 11,130 | 1 | 189.1 | 81.8 | 202.6 | 91.4 | yes |
| one audit by business key | 11,070 | 11,070 | 1 | 184.7 | 80.9 | 198.0 | 88.0 | yes |
| no such order | 11,130 | 11,130 | 0 | 180.3 | 80.6 | 193.4 | 86.8 | yes |
| 20 orders in one batch | 11,130 | 11,130 | 20 | 237.8 | 84.9 | 248.6 | 88.4 | yes |

On a type with six records the query form was about 11 ms slower at p50 than the plain read.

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
