Still on it: all checks are done, and here is the verdict.

## Verdict

- **S2 / PR146 at `6a081be6a4e4f274cf0fb372b61e72e8c595a6b1`: PASS.** R3 is closed; R1 and R2 remain fixed.
- **S3 / PR149 at `21f4f7319fd17d3c7b3ec62d7ed8ba84dfb5f0de`: PASS.** Its own integration still passes and it no longer inherits R3 on unordered links.
- **Candidate `9a2e3afd77cf4d5002803e0795aae532b9fbce43`:** it carries the same affected runtime and test files as the S3 head (identical blobs for `relationship_recovery.py`, `test_relationship_recovery.py`, `test_relationship_recovery_spanner.py` and `test_declared_write_order.py`). It differs from S3 in three other `src`/`tests` files; the only `src` one is `pack_versioning.py`, from another slice.
- **Gates:** these two bounded independent review gates can close. No required finding remains.

All three trees were clean at the stated heads before and after my runs.

## Executed

- **Narrow diff:** the only runtime change since `5017998` / `958182c` is the predicate in `domain/relationship_recovery.py`, and it is exactly the one I proposed. The rest of each diff is one test file and two docs.
- **Focused tests:** 79 passed on S2, 161 on S3 and 161 on the candidate (local Python 3.14, memory and the Spanner adapter over the transaction fake).
- **R3 witness (`probe2.py`):** on S2 and S3, memory and Spanner fake, ordinary and explicit replay all end with `a=reviewed`, `b=later`, complete.
- **Call12 matrix (`probe.py`, S3):** all 40 result lines were regenerated. Every difference I examined from call12 was the listing order of recovery rows. Stored edges, completion and error outcomes matched, including the R1 before-commit and lost-reply cases.
- **Changed-mapping replay (new probe, S3 tree only):** 24 cases across four backends, with and without a reviewed value, and with no pending patch, a failed settlement or a lost reply.
  - Output is byte-identical between pre-fix `958182c` (extracted to `/tmp`) and the final head, so the correction did not touch authorized changed-mapping replay.
  - Unordered links apply the changed value and the later field and complete in every state.
  - Ordered links with a reviewed value stay incomplete with the reviewed value kept, which is the stated guarded-lifecycle limit.
- **Manifests:** heads match, and the recorded SHA-256 for `relationship_recovery.py` and `test_relationship_recovery.py` match the files on disk in all three trees.

## Inspected only

- **Test changes:** the new regression test and the failure injection moved to `settle_relationship_intent` are the same change on S2 and S3. No expected answer or fixture was loosened.
- **Red evidence:** `red-r3.txt` shows 2 failed / 2 passed, with the explicit-replay cases failing on memory and Spanner fake.
- **Logs:** the regression logs show 1267, 1352 and 1382 passed with 2 deselected; conformance shows 111 passed with 222 deselected; source hashes are recorded unchanged. I read only the tails and did not rerun these suites.
- **Not checked:** I did not open the Ruff, format or mypy logs. I verified two of the manifest hashes per tree, not the full list. Neo4j was not re-inspected, since no adapter file changed.

## Retained lows and limits

- The earlier low, speculative replay-flag corner cases stay lows; I did not demonstrate a required failure in the affected behavior.
- Real backends, CI on Python 3.12 and the human gates remain separate and were not exercised.
- All original limits stand: explicit required exact identity, optional empties preserved, one trusted declared ordering source, reversed guarded lifecycles may stay incomplete pending explicit retry, and no automatic migration or activation.

New probe artifacts are in `/tmp/fable_probe/call13/`; the call12 artifacts are untouched. I made no repo edits and used no agents, network or backends; spend was about $1.40 of the $5 cap.
