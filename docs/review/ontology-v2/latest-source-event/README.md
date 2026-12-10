# Latest source event beyond the neighbour limit (#170)

## What was wrong

An artifact answer cites, for each record, the newest event that produced it. The
retriever found that event with the ordinary neighbour read, which returns a record's
first `neighbor_limit` source events in key order. Event keys are UUIDs, so key order
says nothing about time. A record with more source events than the limit was cited with
whichever event was newest among an arbitrary subset, and the answer said
`truncated=false`.

## What changed

A new graph operation, `PackGraph.newest_neighbors`, returns for each record its one
linked node with the greatest value of a named property. The retriever uses it for
provenance instead of the neighbour read.

- Spanner chooses on the server: one query for all records in the answer, one row back
  per record.
- The pack selection view (the path retrieval reads through) keeps Spanner's choice only
  when it can see both the record and the chosen event through its own scope; otherwise
  it chooses again from the links it can see.
- A record is compared across its first `scan_limit` source events (5,000 by default, the
  retriever's existing scan limit). A record with more is answered from those and the
  answer says `truncated=true`, because a newer event may exist.
- Equal timestamps go to the smallest event id, which is what the old code did whenever
  it saw every event.

## Measurement

| Setting | Value |
|---|---|
| Baseline commit | `8de830db` (integration/engram-ontology-v2) |
| Candidate | this branch |
| Pack | `procurement_ops` (docs/examples/procurement), record type `Supplier` |
| Database | hosted Spanner, dedicated database, region asia-south1, shared instance |
| Client | one laptop outside the region, one request at a time (concurrency 1) |
| Limits | neighbour limit 3 and 200, scan limit 5,000, depth 1 |
| Samples | 30 timed requests per case after one warm-up; p99 of 30 is the slowest sample |
| Data | 21 suppliers with 2 to 6,000 source events each, 15,447 events in total |

Each case is one artifact request for one supplier through the pack selection view. The
expected event is computed from the generated input list alone (greatest timestamp, then
smallest id), not through the code under test.

Three shapes of record: `scattered` (event ids are hashes, so the newest falls anywhere
in key order), `last` (the newest event has the greatest id) and `tied` (the two newest
share a timestamp).

### Correctness, 31 cases

| | Baseline | Candidate |
|---|---:|---:|
| Cites the newest event | 22 | 29 |
| Wrong event, `truncated=false` (the defect) | 9 | 0 |
| Not the newest, `truncated=true` (more than 5,000 events) | 0 | 2 |
| Requests that failed or timed out | 0 | 0 |
| Answers identical to baseline | | 22 |
| Answers changed | | 9, each a case the baseline got wrong |

The nine baseline failures: neighbour limit 3 with 4 events (`scattered`, `last`) and 8
events (`last`, `tied`); neighbour limit 200 with 201 (`last`), 1,000 (both shapes) and
6,000 events (both shapes). Where the baseline was right above the limit, the newest
event happened to fall inside the first page.

### Cost, neighbour limit 200, `scattered` records

| Source events | Rows to adapter, before | after | Bytes to adapter (approx.), before | after | p50 ms, before | after | p95 ms, before | after | p99 ms, before | after |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2 | 8 | 4 | 1,482 | 796 | 235.6 | 191.7 | 266.3 | 218.2 | 328.1 | 239.8 |
| 8 | 26 | 4 | 5,256 | 796 | 220.8 | 210.4 | 249.4 | 224.4 | 264.8 | 232.6 |
| 199 | 599 | 4 | 125,971 | 802 | 313.9 | 215.0 | 398.0 | 263.5 | 403.5 | 271.8 |
| 200 | 602 | 4 | 126,604 | 802 | 317.9 | 202.2 | 371.9 | 217.0 | 402.5 | 220.1 |
| 201 | 602 | 4 | 126,604 | 802 | 322.2 | 229.7 | 374.3 | 248.6 | 489.9 | 260.8 |
| 1,000 | 602 | 4 | 126,792 | 803 | 330.7 | 226.0 | 360.6 | 245.0 | 370.0 | 257.1 |
| 6,000 | 602 | 4 | 127,134 | 805 | 320.7 | 291.8 | 349.6 | 340.0 | 372.7 | 343.3 |

Round trips per request fell from 5 to 4. The baseline hydrated up to 200 full events per
record to pick one; the candidate hydrates one. "Bytes to adapter" is the length of the
returned rows as text, an approximation of what crossed the wire.

### What the server did (`server-profile.json`)

The newest-neighbour statement was run once more per record size in Spanner's PROFILE
mode.

| Source events | Rows scanned | Rows returned | CPU ms | Bytes returned |
|---:|---:|---:|---:|---:|
| 2 | 6 | 1 | 48.3 | 333 |
| 8 | 24 | 1 | 1.1 | 333 |
| 200 | 600 | 1 | 3.6 | 336 |
| 1,000 | 3,000 | 1 | 16.0 | 336 |
| 6,000 | 15,001 | 1 | 67.3 | 337 |

Rows scanned is three per source event: the link, the event it points to, and the count
that detects records over the scan limit. It stops growing at the scan limit (15,001 for
any record above 5,000 events). CPU for the smallest sizes includes about 40 ms of query
planning on first use; later runs reuse the plan.

So the server's work still follows the record's number of source events, up to the scan
limit. Making it constant would need the event time on the link or an index ordered by
time, which is a schema change and is not part of this fix.

## Not covered

- **Incident Operations pack.** Its pack file is not on the integration branch, so the
  hosted run used Procurement only. The unit tests cover Procurement and the built-in
  PDLC pack.
- **Second tenant.** Tenants are separate Spanner databases and this work was limited to
  one. The run used two companies with identical supplier names in the same database:
  no request returned the other company's record or cited one of its events (0 of 31 in
  both runs).
- **Frozen 40-question suite.** Not run: it was not located on the integration branch.
- **Concurrency above 1** and timeouts under load. Not measured; the instance is shared
  with a running benchmark.
- **Historical citations** (the newest event may be the wrong citation for a question
  about the past). Unchanged; the issue keeps this as a separate question.
- **Neo4j.** The operation is implemented for Neo4j but was not run against a Neo4j
  server.
- **Fixtures were written straight to the graph tables**, not through event ingestion
  and projection.

## Reproduce

```
DB=projects/<project>/instances/<instance>/databases/<dedicated database>
PYTHONPATH=src:scripts python scripts/engram_latest_source_event_probe.py \
    --database $DB --confirm-database $DB load
... measure --label candidate --output candidate.json
... profile --output server-profile.json
... cleanup
```

`baseline.json` came from the same `measure` command with the source tree at the
baseline commit.
