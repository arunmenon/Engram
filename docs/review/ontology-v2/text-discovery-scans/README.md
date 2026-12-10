# Text discovery reads whole record types (#168)

## What was wrong

A free-text artifact question finds its starting records by text. On Spanner the adapter
read every row of each searchable record type and matched the words in Python. Work grew
with the size of the type, not with the number of matches: at 20,036 suppliers and 11,131
purchase orders, one question fetched 62,334 to 124,668 rows to find at most 8.

The answers were correct. The cost was the problem.

## What was tried first and dropped

Moving the word test into the SQL statement (substring tests on each JSON field) cut the
rows returned to 16 but saved no time at 1,000 suppliers, and a version with a per-field
check for non-ASCII text was several times slower and failed with storage errors at 5,000.
The text sits in a JSON column with no index, so the server still examined every row.
Those versions are in the branch history; their measurements are not in this directory.

## What changed

An optional search index over pack records, off by default
(`CG_SPANNER_NODE_SEARCH_INDEX`).

- Two generated columns on `GraphNodes`, both derived from `props` by Spanner, so no
  writer changes and existing rows are filled when the columns are added:
  - `search_tokens`: substring tokens of the properties as JSON text, in a search index
    partitioned by record type.
  - `search_always`: set where that text has a character outside ASCII or a `\u` escape.
- Event nodes are left out of both.
- With the setting on, text search sends one statement per group of record types: rows
  the index finds for any term, plus every `search_always` row. Python then matches and
  ranks those candidates exactly as before, so the index only has to never miss.
- The index is used only for printable ASCII terms that contain a letter or digit, at
  most 64 terms and 500 characters. Anything else reads the types whole, as before.
- The pack selection view passes the search through with its scope and visibility rules,
  and now searches record types in groups instead of one at a time.
- `schema.add_node_search_index(database)` adds whatever is missing. It is an explicit
  step. Opening a database with the setting on checks that the columns and indexes exist
  and refuses to start otherwise; it never alters an existing database.

With the setting off nothing changes except the grouped search through the view.

## Does the index ever miss a match

Checked on hosted Spanner against Python's substring matching:

- 38 terms against 15 rows with quotes, backslashes, slashes, angle brackets, newlines,
  tabs, accented text, lists and numbers: no match lost for any term with a letter or
  digit. Terms made only of spaces or punctuation (`' '`, `'.'`, `'-'`) lost matches,
  which is why such terms do not use the index.
- 12 terms against 20,036 suppliers (one and two letters, upper case, parts of words,
  multi-word): no match lost; three terms returned extra candidates.
- Terms containing a newline, tab or carriage return against rows holding them: found.
  The review predicted a miss here; it did not reproduce, and the guard was kept anyway.

This is evidence from probes, not a proof about Spanner's tokenizer.

## Measurements

Hosted Spanner, database `engram-fable-perf-20261210`, shared instance, one client, one
request at a time. Four questions, 20 timed repeats each after one warm-up. "Before" is
the integration branch at 8de830db with the same probe script; "after" is this branch at
8bc93f24 with the setting on. Purchase orders stay at 11,131 throughout; unrelated
suppliers vary.

Rows fetched per question, before → after:

| Suppliers | Words only | One identifier | Unknown identifier, then words | Nothing matches |
|---:|---:|---:|---:|---:|
| 1,036 | 24,334 → 16 | 24,334 → 2 | 48,668 → 16 | 48,668 → 0 |
| 5,036 | 32,334 → 16 | 32,334 → 2 | 64,668 → 16 | 64,668 → 0 |
| 20,036 | 62,334 → 16 | 62,334 → 2 | 124,668 → 16 | 124,668 → 0 |

Calls per question fell from 11, 11, 20, 18 to 5, 5, 7, 4 at every size.

Median time per question in ms, before → after:

| Suppliers | Words only | One identifier | Unknown identifier, then words | Nothing matches |
|---:|---:|---:|---:|---:|
| 1,036 | 1,349 → 426 | 1,378 → 304 | 2,638 → 332 | 2,500 → 263 |
| 5,036 | 1,503 → 394 | 1,593 → 357 | 3,026 → 1,208 | 2,761 → 623 |
| 20,036 | 2,248 → 278 | 2,235 → 248 | 4,354 → 363 | 4,171 → 214 |

95th percentile in ms, before → after:

| Suppliers | Words only | One identifier | Unknown identifier, then words | Nothing matches |
|---:|---:|---:|---:|---:|
| 1,036 | 1,400 → 618 | 1,555 → 549 | 2,792 → 352 | 2,624 → 506 |
| 5,036 | 1,657 → 684 | 1,849 → 604 | 3,165 → 3,166 | 2,975 → 1,421 |
| 20,036 | 2,417 → 347 | 2,419 → 319 | 4,662 → 394 | 4,651 → 241 |

Every request returned exactly the expected records, the same answer on every repeat, with
no failed requests, before and after.

Server statistics (profile mode, 20,036 suppliers, the two-stage question): the four
search statements scanned 45 to 246 rows each and used 17 to 20 ms of CPU.

### Limits of these numbers

- The "before" runs were taken about two hours earlier, before the index columns existed
  on the database. The two sides were not interleaved.
- The 5,036 "after" run was noisy: one question had a median of 1,208 ms and a slowest
  sample of 15.8 s. It ran seconds after 5,000 rows were loaded on an instance shared with
  another benchmark. The cause was not investigated. The 20,036 run did not show it.
- 20 samples per question; percentiles above the 95th are not meaningful.
- One client. Concurrency was not measured.
- Index storage size and the write cost of the generated columns were not measured.
  Building the index on 51,000 rows (20,000 of them Event rows that it skips) took about
  five minutes of schema change time.
- Only the Procurement pack and one probe company. A second tenant was not run.
- Not run: Spanner emulator, Neo4j, Redis. Whether the emulator supports search indexes
  was not checked.

## Review

Independent read-only review by Gemini 4 Neon (`agy`, plan mode) of the index design.
Findings and what was done:

1. Terms with control characters could miss rows: did not reproduce on hosted Spanner;
   such terms now read the types whole anyway.
2. With the setting on, creating a new database put `ALTER TABLE` into database creation:
   fixed, the index is added after creation; tested.
3. Very long searches could error: a 200-word term did not error on hosted Spanner; a
   character limit was added anyway.
4. Test stand-in looser than the real index, and `open_database` untested: stand-in now
   uses the schema's own non-ASCII rule, control-character and long-term cases added,
   `open_database` tested both ways. The stand-in still does not model token adjacency.

The fixes for these findings were not re-reviewed.

## Correction after merge

The first merged version allowed 2,000 characters of search terms. Hosted Spanner refuses
a search that expands to more than 1,000 index lookups: 64 terms of 20 letters (1,280
characters) were refused with an error, where the whole read would have answered. 40 terms
of 25 letters (1,000 characters) ran. The limit is now 500 characters; larger searches
read the types whole. Review finding 3 above was therefore right in substance, though its
example (one 200-word term) did not fail.

## Files

- `baseline-{1000,5000,20000}.json`, `candidate-{1000,5000,20000}.json`: probe output.
- `server-profile.json`: server statistics for the indexed statements.
- Probe: `scripts/engram_text_search_probe.py` (`load`, `measure`, `profile`, `cleanup`).

## Not done

- The index is not on any database except the dedicated probe database. Adding it
  elsewhere is a schema change and a separate decision.
- Business-key lookup (#167) is not part of this change.

## Cleanup

After the last run the probe records were deleted from the probe database and counted:
probe suppliers 0, probe rows under any record type 0, probe links 0, tokenizer check rows
0. The search index columns and indexes remain on that database only.
