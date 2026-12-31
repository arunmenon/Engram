# The read each worker makes when polling for new events (#255)

## What changed
`SpannerSubscription.read_new` asked for the next undelivered events with one statement that
joined `Events` to the group's cursors, ordered across all shards. Spanner answered it with a
full scan of `Events` on every poll, whether or not anything was new. `lag` ran the same join.

The poll now reads each shard through `EventsByShardPosition`, starting at that shard's cursor
and stopping at the batch size, then merges the shards in position order. The lag count reads
the same index from each cursor to the end of its shard. Same rows, same order. No schema
change.

## Hosted measurement: the statements
Simulation database from #177 (45,612 events, 16 shards), read-only snapshots, Spanner PROFILE
mode for rows examined and CPU, p50 of 7 runs from one client outside the region. Cursors
other than the real ones were placed by replacing the cursor positions in the statement; the
cursor rows are still read from `ConsumerCursors`. `statements.jsonl` holds every case.

| Backlog | Read | Rows examined before | after | CPU before (ms) | after | p50 before (ms) | after |
|---|---|---:|---:|---:|---:|---:|---:|
| None (caught up) | Poll, limit 10 | 91,224 | 16 | 185.0 | 32.7 | 299.1 | 89.9 |
| None (caught up) | Poll, limit 100 | 91,224 | 16 | 163.0 | 37.4 | 207.3 | 84.2 |
| None (caught up) | Lag count | 91,224 | 16 | 156.4 | 14.1 | 212.9 | 93.6 |
| 11,412 events | Poll, limit 10 | 57,024 | 1,792 | 222.8 | 12.4 | 134.4 | 93.8 |
| 11,412 events | Poll, limit 500 | 57,024 | 18,883 | 269.1 | 213.0 | 200.9 | 259.6 |
| 11,412 events | Lag count | 57,024 | 22,840 | 116.8 | 167.2 | 160.9 | 256.2 |
| 22,212 events | Poll, limit 10 | 67,824 | 336 | 268.3 | 58.1 | 160.4 | 91.3 |
| 22,212 events | Poll, limit 500 | 67,824 | 16,016 | 97.1 | 248.0 | 227.6 | 398.7 |
| 22,212 events | Lag count | 67,824 | 44,440 | 172.9 | 220.9 | 180.3 | 283.9 |
| 45,612 events (all) | Poll, limit 10 | 91,224 | 1,792 | 357.5 | 80.1 | 210.0 | 98.0 |
| 45,612 events (all) | Poll, limit 100 | 91,224 | 3,840 | 384.8 | 30.4 | 204.2 | 117.3 |
| 45,612 events (all) | Lag count | 91,224 | 91,240 | 186.5 | 387.4 | 288.2 | 663.6 |

Every one of the 20 cases returned the same rows in the same order before and after.

Reading the table:
- A poll that finds nothing went from the whole ledger to one index lookup per shard.
- A poll with a backlog examines about twice the batch size per shard (index entry plus the
  row, which holds `in_log`), whatever the size of the ledger. Workers poll with a batch of 10.
- At a batch of 500 the new statement examined fewer rows but took as long or longer.
- The lag count now follows the backlog. For a group far behind it examines as many rows as
  before and took up to twice as long; for a caught-up group it is 16 rows. Workers read lag
  once every 50 loops.

## Hosted measurement: several workers
Sandbox database, 600 events in 40 sessions, one group, 4 consumers polling with a batch of 10
and acknowledging each batch (`workers.log`). With the change and without it: all 600 events
delivered exactly once, each consumer in ledger order, lag 600 before and 0 after, 72 polls,
62.5 s with the change and 62.9 s without. At this ledger size the scan is small; drain time
is the transactions, not the read.

## Hosted measurement: pages across shards
Sandbox database, 25 events with one session each (all 16 shards used), one consumer reading
pages of 4 (`pages.log`): events arrived in ledger order without gaps, lag after each page was
21, 17, 13, 9, 5, 1, 0, and the next read was empty. The same scenario is the conformance test
`test_pages_follow_log_order_without_gaps`, which CI runs on the memory backend only.

## Limits of this evidence
- Every event in both databases was in the log. `EventsByShardPosition` does not hold `in_log`,
  so events after a cursor that have left the log (retention) are examined and passed over on
  each poll until the cursor moves past them. A new group over a long trimmed history would
  examine them. Not measured.
- Events of different shards with the same commit time and batch index were not produced by
  the runs here. The several-workers run did cut pages across shards within one commit time
  (batches of 100 events appended at once, polled 10 at a time).
- One ledger size. The claim that poll cost no longer grows with the ledger rests on the plan
  (index range scans from each cursor) and on rows examined at three cursor positions.
- Backlog cases other than the several-workers run used placed cursors in read-only snapshots,
  not the statement inside its read-write transaction.
- The several-workers run is one run per version, 600 events, no worker crash or retry.
- Not run on the Spanner emulator (not part of CI). Throughput of real ingestion not measured.
