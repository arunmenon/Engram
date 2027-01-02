# Maintenance reads over every Event (#253, and `get_graph_stats` of #258)

## What was measured first
Simulation database from #177 (45,612 Event nodes, 49,357 nodes and 100,220 edges in all),
read-only, through the product's Spanner store, at v2 `d47e963a`. One client outside the
region; three runs each (`baseline.jsonl`).

| Read | Rows brought to the service | Time (s) |
|---|---:|---:|
| `get_session_event_counts` | 45,612 | 113 to 117 |
| `get_archive_event_ids` | 45,612 | 111 to 121 |
| `delete_cold_events`, read part | 45,612 | 111 to 126 |
| `update_importance_from_centrality`, read part | 144,797 | 124 to 129 |
| `get_graph_stats` | 120,677 | 113 to 118 |
| `delete_edges_by_type_and_age`, read part | 0 (no SIMILAR_TO links in this data) | 0.1 |
| `delete_orphan_nodes`, read part | 0 (none of its five labels in this data) | 0.4 |

Each whole read of the Event label takes about two minutes, and a consolidation cycle makes
several. The reason is the size of an Event's properties: 13,469 bytes on average, of which
13,046 are the `embedding` property (the vector is kept in the properties as well as in the
`embedding` column). A whole-label read moves about 600 MB.

## What changed
Three reads now have a Spanner form that counts or filters in Spanner and returns only what the
caller uses. The default (memory backend) is unchanged in behaviour.

- Session counts: grouped on the stored `session_id` column.
- Graph stats: `COUNT(*)` grouped by label and by edge type.
- Events before a cutoff (`get_archive_event_ids`, `delete_cold_events`): Spanner drops events
  whose `occurred_at` is text at or after the cutoff and returns four fields of the rest.

No schema change.

## After (`comparison.jsonl`)
Same database, read-only, new read against the default read on the same store.

| Read | Rows before | after | Time before (s) | after (s) | Same answer |
|---|---:|---:|---:|---:|---|
| Session event counts | 45,612 | 6,176 | 120.4 | 0.26 | yes |
| Graph stats counts | 120,677 | 3 | 116.8 | 0.24 | yes |
| Events before a cutoff, none older | 45,612 | 0 | 125.8 | 42.8 | yes |
| Events before a cutoff, half older | 45,612 | 22,000 | 111.5 | 77.4 | yes |
| Events before a cutoff, all older | 45,612 | 45,612 | 128.0 | 109.7 | yes |

The cutoff read is still slow: Spanner has to parse each event's 13 KB of properties to read
`occurred_at`. Counting from the stored column avoids that, which is why the first two rows fell
to a quarter of a second.

## Not changed, and why
- `update_importance_from_centrality` and `delete_orphan_nodes`: done later, see the last section.
- The cutoff read needs `occurred_at` outside the properties (a stored column, as `session_id`
  has) to stop parsing them. That is a schema change and is not in this change.
- The embedding inside the properties is what makes every read of Event properties heavy,
  retrieval included. Done for new writes in #274 (`../embedding-storage/`).

## Limits of this evidence
- One database size, one client, before timings from a single run.
- A session id that is not text is counted under its text by the Spanner form; events carry a
  text session id.
- Rows examined by Spanner are unchanged: every Event row is still scanned. What fell is the
  data returned and, for the two counts, the parsing.

## Later: the centrality and orphan reads (v2 `e953bc00`)
Both jobs now ask Spanner for the answer and not for the nodes.

**Centrality** (`centrality-reads.jsonl`, simulation database, read-only). Spanner counts the
incoming links of each Event in the target index and returns the id, the count and
`importance_score` of the events that have any.

| | Rows to the service | Time (s) | Same answer |
|---|---:|---:|---|
| Default read | 144,797 | 237.0 | |
| Spanner form | 43,553 | 19.3 | yes |

Spanner still examines 144,797 rows and spends 5.0 s of CPU, most of it reading one field out of
each event's properties; these rows still hold the embedding in the properties.

**Centrality writes** (`centrality-writes.jsonl`). The job wrote every Event with an incoming
link on every cycle, whether or not its score changed; each write rewrites the whole node and
its copy in the session index. An event that already holds exactly the value (same number, an
integer) is now skipped. On the simulation data 32,078 of 43,553 events already hold their
value, so a first cycle writes 11,475 nodes and not 43,553 (counted from a read; the job was
not run there). The returned count is unchanged: events with incoming links. On the sandbox,
with 40 synthetic events: scores 10, 8, 6 for 12, 6 and 3 links, an existing 7 kept, a missing
score set to 5; four nodes written on the first run and none on the second.

**Orphans** (`orphan-reads.jsonl`, sandbox, 3,000 synthetic entities and 1,999 links, loaded
and deleted). Spanner returns the ids of the nodes with no link in either direction.

| | Rows to the service | Time (s) | Same answer |
|---|---:|---:|---|
| Default read | 5,998 | 1.74 | |
| Spanner form | 1,001 | 0.19 | yes |

Spanner examined 4,999 rows, 31 ms CPU. `delete_orphan_nodes` then deleted those 1,001 and
returned their ids.

Limits: one run each; synthetic data for the orphan read; the orphan read uses the node id
where the default reads the key property (the store writes them equal); between the read and
the delete a node can gain a link, as before.
