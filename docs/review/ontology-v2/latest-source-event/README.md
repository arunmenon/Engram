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
  answer says `truncated=true`, because a newer event may exist. That holds even when
  none of the events compared is usable (all rejected or missing): the record then has no
  cited event and the answer is still marked.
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
| 2 | 8 | 4 | 1,482 | 796 | 421.0 | 190.9 | 444.0 | 226.4 | 475.4 | 369.8 |
| 8 | 26 | 4 | 5,256 | 796 | 429.3 | 174.6 | 448.7 | 191.6 | 448.8 | 194.4 |
| 199 | 599 | 4 | 125,971 | 802 | 540.5 | 201.5 | 601.1 | 222.9 | 612.2 | 256.1 |
| 200 | 602 | 4 | 126,604 | 802 | 532.4 | 205.6 | 566.2 | 227.0 | 573.3 | 233.3 |
| 201 | 602 | 4 | 126,604 | 802 | 533.8 | 206.5 | 596.0 | 219.8 | 614.8 | 219.8 |
| 1,000 | 602 | 4 | 126,792 | 803 | 535.0 | 217.0 | 572.6 | 238.7 | 579.3 | 245.2 |
| 6,000 | 602 | 4 | 127,134 | 805 | 540.1 | 275.3 | 553.2 | 358.5 | 557.5 | 362.7 |

Round trips per request fell from 5 to 4. The baseline hydrated up to 200 full events per
record to pick one; the candidate hydrates one. "Bytes to adapter" is the length of the
returned rows as text, an approximation of what crossed the wire. Every request gave the
same answer on all 31 repeats in both runs.

**Read the latency columns with care.** Rows, bytes and round trips are exact and
repeatable. Latency is not: the two runs were made one after the other on a shared
instance, not interleaved, and an earlier baseline run of the same code and the same
record sizes measured p50 between 221 and 331 ms where this one measured 421 to 540 ms.
The candidate was faster in both rounds (203 to 292 ms p50 in the first, 175 to 275 ms
here), but the size of the gap in this table is partly drift between runs.

### What the server did (`server-profile.json`)

The newest-neighbour statement was run once more per record size in Spanner's PROFILE
mode.

| Source events | Rows scanned | Rows returned | CPU ms | Bytes returned |
|---:|---:|---:|---:|---:|
| 2 | 4 | 1 | 25.7 | 333 |
| 8 | 16 | 1 | 1.1 | 333 |
| 199 | 398 | 1 | 4.3 | 336 |
| 200 | 400 | 1 | 51.0 | 336 |
| 1,000 | 2,000 | 1 | 18.6 | 336 |
| 6,000 | 10,001 | 1 | 108.3 | 337 |

Rows scanned is two per source event: the link and the event it points to. It stops
growing at the scan limit (10,001 for any record above 5,000 events: 5,001 links, the
extra one detecting the overflow, and 5,000 events). CPU is noisy in this run: it was
taken while another measurement was using the instance, and some sizes include 25 to 40
ms of query planning on first use (an earlier quiet run with the plan cached measured
1.0, 1.1, 4.2, 5.0, 17.7 and 73.3 ms for the same sizes). Rows scanned is exact.
Server statistics for the baseline are not available: it reads
through the key-range API, which has no profile mode.

So the server's work still follows the record's number of source events, up to the scan
limit. Making it constant would need the event time on the link or an index ordered by
time, which is a schema change and is not part of this fix.

## Not covered

- **Incident Operations pack.** Its pack file is not on the integration branch, so the
  hosted run used Procurement only. The unit tests cover Procurement and the built-in
  PDLC pack.
- **Second tenant.** Not run. Tenants are separate Spanner databases and this work was
  limited to one. The data did hold two companies with identical supplier names, and no
  request returned the other company's record or one of its events, but each request
  named a record id, so that shows record identity only, not tenant isolation.
- **Frozen 40-question suite.** Not run: it was not located on the integration branch.
- **Concurrency above 1** and timeouts under load. Not measured; the instance is shared
  with a running benchmark.
- **Historical citations** (the newest event may be the wrong citation for a question
  about the past). Unchanged; the issue keeps this as a separate question.
- **Neo4j.** The operation is implemented for Neo4j but was not run against a Neo4j
  server, and it is not optimised there: it sorts all of a record's links on the server
  and returns up to `scan_limit + 1` of them to choose from in Python.
- **Stale records.** When the event Spanner picks is one the pack selection cannot see
  (its stored key does not match where it sits), the view chooses again by reading up to
  `scan_limit` of that record's links and events. Correct, but not cheap; not measured.
- **Spanner emulator.** The backend conformance tests for the new operation run against
  the emulator only in the integration job, which was not run here. The statement was
  exercised on hosted Spanner by the probe instead.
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
