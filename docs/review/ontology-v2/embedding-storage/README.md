# The embedding is stored once (#274)

## The problem
The Spanner store kept a node's embedding twice: as JSON text inside `props` (each number as
`{"$float": "<text>"}`) and in the `embedding` vector column. With 384 numbers the copy inside
`props` is about 12.5 KB, and `props` is stored again by the `GraphNodesBySession` index. Every
read of a node's properties moved and parsed that text, whether or not the caller wanted the
vector.

## Measured before building (`storage-forms.jsonl`)
Sandbox database, 1,000 synthetic Event nodes in each form, loaded and deleted by the probe.
One client outside the region; median of five runs; time includes decoding in Python.

| Read of 1,000 events | Form | Time (ms) | Spanner CPU (ms) | Bytes returned |
|---|---|---:|---:|---:|
| By session (index) | today: `props` holds the embedding | 2,394 | 60 | 12,968,188 |
| By session (index) | `props` plus the column | 1,596 | 105 | 3,878,670 |
| By session (index) | `props` only | 554 | 3 | 418,250 |
| From the table | today | 4,578 | 54 | 12,968,188 |
| From the table | `props` plus the column | 1,842 | 10 | 3,878,670 |
| From the table | `props` only | 255 | 3 | 418,250 |
| Four JSON fields | today | 1,617 | 465 | 65,040 |
| Four JSON fields | embedding out of `props` | 212 | 10 | 65,040 |

Average `props` size: 12,957 bytes today, 412 bytes without the embedding.

## What changed
- **Write:** when the vector column holds a node's embedding (Event or Entity, and the length
  matches the configured dimensions), the embedding is left out of the stored `props`. Any other
  embedding (another label, another length) stays in `props` as before.
- **Read:** every read that returns node properties also reads the column and gives the
  embedding back as the `embedding` property. Callers see the same properties as before, with
  one difference: the column holds 64-bit floats, so a whole number written in an embedding
  comes back as a float (`1` as `1.0`), and a whole number beyond 2^53 loses precision.
  The workbench evidence snapshot (`workbench/storage_views.py`) reads the column too.
- **Rows written before the change** still hold the embedding in `props`. They are read as
  stored, and move to the new form the next time the store rewrites the whole row. The
  read-count update changes `props` in place and does not convert a row. No backfill is run.

No schema change.

## The changed store on hosted Spanner (`store-check.log`)
Sandbox database: 500 events written by the changed store, 500 written in the old form, one
entity, ten links; all deleted afterwards (0 Event and 0 Entity nodes before and after).

- Stored by the changed store: column set on 500 of 500, embedding inside `props` on 0, average
  `props` 368 bytes (old form: 12,913 bytes).
- The embedding came back, equal to what was written, from every read path for both forms: key
  read, session read, whole-label read, text search, linked sources, newest neighbour.
- Event vector search and entity vector search found the expected node.
- An update of another property, and a read-count update, kept the embedding. A new embedding
  replaced the column.
- Session read of 500 events through the store, embedding included: 1,862 ms old form, 570 ms
  new form.

## Limits
- **Do not run old and new code against the same database.** Code from before this change
  derives the column from `props` on every node write, so an old writer that updates a new-form
  row would clear its embedding; old readers would not see the embedding of new-form rows. All
  API and worker processes must move together, and going back after new rows are written needs
  the embeddings copied back into `props` first.
- A session read that returns the embedding now looks each row up in the table as well as in
  the index (rows scanned double; Spanner CPU 60 to 105 ms per 1,000 rows in the probe) because
  the index does not store the column. Elapsed time still fell. Storing the column in the index
  would remove the lookup: a schema change, not in this change.
- Reads still return the embedding to every caller. Reads that do not use it could skip the
  column and get the "`props` only" figures above; not in this change.
- Commit size estimates still count the embedding inside `props` as well as in the column, so
  commits are split earlier than needed. Not tuned.
- Existing rows are not converted, so existing databases get the benefit only as rows are
  rewritten. Reads of old-form rows now fetch the column as well as `props`; the cost of that
  on the simulation database is not measured (that database is read-only for these probes).
- One client, one database size, synthetic events.
