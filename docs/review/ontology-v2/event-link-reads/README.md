# Newest events that reference an entity (#257)

## What changed
Two reads want the newest events that reference an entity: events of other sessions that share
an entity with the current session (`cross_session_entity_events`) and an entity's detail with
its latest events (`get_entity`, `get_entity_with_cluster`). Both read every REFERENCES link
into the entity, then every source of those links, and sorted and cut in Python.

On Spanner the sort and cut now happen in one statement (`_newest_references`), so the adapter
receives only the rows it returns. The selection view passes its own conditions into that
statement: the link type is in the selection, the link is not rejected, and its event exists.
Memory and other backends keep the full read through the default implementation. No schema
change.

Spanner still examines every link into the entity and each link's source, about two rows per
reference. Links carry no time, so there is no index to stop early on. #268 covers that.

## Hosted measurement
One hosted Spanner sandbox database, one client outside the region, one request at a time, 15
samples per case after a warm-up call. Baseline is `integration/engram-ontology-v2` at
`4972c251`; candidate is this branch. Three entities are referenced by 100, 1,000 and 10,000
events of 20 other sessions, plus 5 events of a home session. Every case returned the same
answer before and after (hash of the ordered ids); the cross-session answer also matched the
newest events computed from the generated input.

Events of other sessions sharing an entity, through the selection view (the path retrieval
uses):

| References | Rows before | Rows after | p50 before (ms) | after | p95 before | after |
|---:|---:|---:|---:|---:|---:|---:|
| 100 | 337 | 32 | 635.1 | 539.6 | 936.7 | 550.2 |
| 1,000 | 3,037 | 32 | 824.1 | 540.6 | 941.0 | 2,309.6 |
| 10,000 | 30,037 | 32 | 2,805.8 | 632.6 | 4,507.5 | 1,061.1 |

Entity detail with its events, directly on the store (the entity routes call the store; this
read has no selection view path):

| References | Rows before | Rows after | p50 before (ms) | after | p95 before | after |
|---:|---:|---:|---:|---:|---:|---:|
| 100 | 211 | 101 | 294.0 | 221.9 | 338.1 | 272.2 |
| 1,000 | 2,011 | 101 | 415.0 | 222.6 | 473.7 | 524.9 |
| 10,000 | 20,011 | 101 | 1,563.9 | 290.8 | 3,773.4 | 591.5 |

"Rows" counts every row the adapter received. Server rows examined by the new statement were
215, 2,015 and 20,015 (cross-session) and 210, 2,010 and 20,010 (entity detail). The
cross-session read directly on the store and the three reads this change does not touch are in
`baseline.json` and `candidate.json`.

Without a join hint Spanner read every Event row of the database to join against (11,215 rows
examined for the entity with 100 references). The statement asks for a keyed lookup join.

## How to repeat
```
PYTHONPATH=src:scripts python scripts/engram_event_link_probe.py \
  --database <resource> --confirm-database <resource> load
... measure --label <name> --output out.json
... cleanup
```
The loader writes about 11,100 records and 11,100 links. Use a database nothing else depends on.

## Limits of this evidence
- Synthetic records, one tenant, one caller, no cold starts, p99 not collected.
- With 15 samples p95 is the slowest run. Two cases were slower after (941.0 to 2,309.6 ms and
  473.7 to 524.9 ms); not investigated.
- The Spanner statement assumes `occurred_at` and `session_id` are stored as text. Another JSON
  type would order or compare differently from the default read.
- If the view hides an event the statement returned (stored under an id that is not its
  `event_id`), the view takes the full scoped read for that request.
- Events with equal times: the order among them is covered by unit tests on the shared code, not
  by the hosted data, whose compared answers have distinct times.
- No rejected links, hidden types or second tenant in the hosted data; unit tests cover the
  selection view's conditions against the memory backend.
- Event neighbours, links inside a session and the newest events of a session are unchanged.
  The last still reads the whole session.
- Not run against the Spanner emulator or Neo4j. The records were deleted after the run.
