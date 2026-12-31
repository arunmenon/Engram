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
- `update_importance_from_centrality` and `delete_orphan_nodes` still read whole labels.
- The cutoff read needs `occurred_at` outside the properties (a stored column, as `session_id`
  has) to stop parsing them. That is a schema change and is not in this change.
- The embedding inside the properties is what makes every read of Event properties heavy,
  retrieval included. Removing it is a write-path and data change. Not in this change.

## Limits of this evidence
- One database size, one client, before timings from a single run.
- A session id that is not text is counted under its text by the Spanner form; events carry a
  text session id.
- Rows examined by Spanner are unchanged: every Event row is still scanned. What fell is the
  data returned and, for the two counts, the parsing.
