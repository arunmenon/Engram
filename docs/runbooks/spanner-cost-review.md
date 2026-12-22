# Spanner cost review

Every change that reads or writes storage states its Spanner cost before merge. This page is the rule set; `CLAUDE.md` and `AGENTS.md` carry the short form, and the pull request template asks for the answers.

Why this exists: `tests/conformance/` proves a backend returns the same results as the memory backend. It does not measure the work done to produce them. "Read every record of a type, then filter in Python" is cheap in memory, passes every conformance test, and is a table scan on Spanner. The read inventory in issue #252 found this pattern on the ingestion and retrieval paths.

## What Spanner charges for

- Cost and latency follow the rows a query examines, not the rows it returns.
- A row is found quickly only by its primary key or through an index. Anything else scans.
- Every index is written inside the same transaction as the row. More indexes mean slower writes and smaller batches.
- Writers that touch the same row conflict. Spanner aborts one and expects a retry.
- A caller that times out does not stop the database unless the request carried a deadline.

## Rules

1. **The database filters, orders and limits.** Send the predicate, the ordering and the limit in the query. Do not read a label or a table and then filter, sort or slice in Python.
2. **Name the access path of every read:** primary key (point or prefix), a named index, or a scan. If an index exists but the query does not force it, write "index available, not forced".
3. **A limit bounds the output, not the work.** State how rows examined grow: constant, with one session, with one record's links, with all records of a type, or with the whole table.
4. **Every storage operation is one of three kinds:**
   - bounded lookup: rows examined stay close to rows returned
   - paged listing: reads in key or index order with a cursor, one page at a time
   - approved bulk operation: reads everything on purpose (rebuild, migration, a full export), named as such, never on a request path or per event
5. **A new scan needs a ticket.** A read that grows with a type or a table and is not an approved bulk operation is recorded with an issue number before merge.
6. **Pack fields have no index today.** Record properties live in one JSON column. A lookup by a pack field examines every record of that label (issues #167, #252). Do not add another one without saying so.
7. **State the write cost:** rows and index entries written per event or per request, and whether the write stays inside the budgets in `adapters/spanner/commits.py`. A new index states what it adds to every write on that table.
8. **State the contention:** which rows several workers or requests write at the same time, and what happens when the transaction is aborted. Transient storage errors are retried, not allowed to end a worker (issue #251).
9. **Say what was measured.** The memory backend is not a stand-in for Spanner, and the emulator does not show the production query plan. Evidence of cost is a run on hosted Spanner: `scripts/engram_node_lookup_probe.py`, `engram_text_search_probe.py`, `engram_neighbor_read_probe.py`, `engram_latest_source_event_probe.py`, `engram_overlap_concurrency_probe.py`. When nothing was measured, write "not measured".

## The pull request section

Every pull request has a `## Spanner cost` section. CI fails when the section is missing or still holds only the template text, and the change touches storage code (`src/context_graph/adapters/`, `ports/`, `retrieval/`, `worker/`, `migration/`, `ontology/rebuild.py`).

A change with no storage effect writes one line saying why, for example "None: documentation only" or "None: changes prompt text; no read or write added".

Otherwise answer:

- Reads added or changed: operation, table, access path, bound, growth
- Writes added or changed: rows and index entries per event or request
- Contention: rows written concurrently, behaviour on abort
- Measured on hosted Spanner: yes (with the probe and numbers) or not measured
- New scans: issue number, or none

## Limits of this rule set

It makes the cost visible at review. It does not prove the cost: only a query profile on hosted Spanner does. Automated checks of rows examined are planned in issue #252.
