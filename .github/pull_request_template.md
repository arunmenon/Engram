## What this changes

<!-- One or two sentences, then the detail a reviewer needs. -->

## Checks

<!-- Tests run, backend used (memory, emulator, hosted Spanner), and what was not run. -->

## Spanner cost

<!--
Required. See docs/runbooks/spanner-cost-review.md.
If the change has no storage effect, replace this comment with one line: "None: <reason>".
Otherwise answer each point and delete this comment.
- Reads added or changed: operation, table, access path (primary key / named index / scan), bound, growth
- Writes added or changed: rows and index entries per event or request
- Contention: rows written concurrently, behaviour on abort
- Measured on hosted Spanner: yes (probe and numbers) or not measured
- New scans: issue number, or none
-->
