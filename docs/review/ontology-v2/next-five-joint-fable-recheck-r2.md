## Verdicts

- **S2 / PR146 at `5017998`: REVISE.** R1 and R2 are both fixed, but one new narrow silent-loss case (R3 below) reproduces by probe and has a one-line fix.
- **S3 / PR149 at `958182c`: PASS for its own integration.** It stacks on `5017998`, and R3 reproduces on its tree for unordered links, so it should not merge ahead of the S2 fix.

Identities check out:
- **Heads and parents:** all three heads match; S3's parent is `5017998`, and the `958182c` and `b009616` trees are identical.
- **Hashes and worktrees:** every manifest hash matches (28 / 18 / 47 files), and worktrees are clean before and after.
- **Candidate:** `b996f43` has the same recovery, projection, adapter and write-order files as the S3 head, so it carries R3 too. Its direct parent is `0d573b0`.

I edited nothing in any repo; probes are in `/tmp/fable_probe/call12/`.

## S2 required finding

**R3. An explicit same-mapping replay of an original deferred event can overwrite a person-reviewed field while a later patch is still pending.**
- **Cause:** `capture` sets `normal_patch` whenever `self.reinterpreting` is true. If a later event's settlement failed, the reopened row no longer holds the older event's pointer, so replaying that older event is treated as a new contribution and journalled as `replace`.
- **Witness:**
  1. Deferred event writes `a=one`.
  2. The target arrives, a reviewed edge has `a=reviewed`, and recovery completes.
  3. A later event (`b=later`) fails once at settlement.
  4. The first event is delivered again.
- **Result:** as an ordinary redelivery the edge keeps `a=reviewed, b=later`. As an explicit replay under the same mapping it ends `a=one, b=later` with `complete=True`. Same on memory and the Spanner fake, on both the S2 and S3 trees.
- **Outside the window:** the same replay against a settled row keeps `a=reviewed`.
- **Smallest fix:** in `merge_relationship_intent`, never grant `replace` when the field's recorded winner is already this exact order key: `replace_existing = old_winners.get(name) != entry["order_key"] and (normal_patch or older-winner)`.
- **Verification:** the witness ends `a=reviewed, b=later` in both modes on both backends, and the focused tests still pass. I checked this with an out-of-repo monkeypatch on the S3 tree: the witness passes and all 157 focused tests still pass.

## Corrections that held

- **R1:** the patch and terminal status now commit together. I injected a settlement failure before commit and after commit (lost reply) on the changed-mapping replay path, then followed up three ways: replay retry, background recovery after restart, and ordinary redelivery. All 24 combinations across the four backends below ended with the new field stored; none reported complete without it.
- **R1, ordinary later event and rollback:** the repo tests for the ordinary later event and the buffered Spanner rollback pass; I did not probe those separately.
- **R2:** the middle-order test passes in both endpoint orders on memory and the Spanner fake, ordered and unordered. I did not rerun my original R2 probe.
- **Reviewed edge:** ordinary redelivery of the original deferred event never overwrote the reviewed field, including while a later patch was pending.

## S3 integration

- **No authority for ordinary delivery:** a changed effect under a new bundle without replay is refused on all four backends, the edge is unchanged, and recovery reports incomplete.
- **Pinned replay authority:** a replay row whose settlement crashed is completed by background recovery with the stored effect present.
- **Piggyback attempt:** I tried to get an ordinary older event to inherit a crashed replay row's authority. It was refused before reaching the merge, on ordered and unordered backends.
- **Reviewed edge on an ordered link:** it fails closed with `write_order_existing_data_needs_explicit_rebuild`. The later field is not applied and recovery reports incomplete, not a false complete.

## Executed vs inspected

- **Executed:** 75 focused tests on the S2 tree and 157 on the S3 tree, plus the probes above, on local Python 3.14 with memory and the Spanner adapter over the transaction fake. The full probe matrix ran on the S3 tree only; on the S2 tree I ran only the R3 witness.
- **Inspected only:**
  - Neo4j settlement and ordered-patch code.
  - Manifest logs (all exit 0); I did not rerun the 1263 / 1348 / 1378 selections, conformance, mypy or lint.
  - The cumulative candidate: no probes run there.

## Retained lows and limits

- **Test gap:** `test_failure_after_capture_never_loses_the_tracked_patch_on_retry` injects on `upsert_edges`, which tracked edges no longer call, so it does not exercise the replay failure path. My probe covered it.
- **New lows, code reading only:**
  - The replay flag is stored per row, not per effect, so an ordinary older effect merged into a pending replay row could inherit it. Not reproduced.
  - An ordinary redelivery at the same order key drops the flag, which on ordered links should leave a blocking row until replay is retried.
- **Unchanged:**
  - A first-delivered field with no recorded winner is fill-missing only.
  - The four earlier lows: equal-position conflict fence, capture cost per flush (now also a log read per tracked edge), dangling optional rows, and reserved-row counts.
  - `semantic_digest` raises on NaN or Infinity.
- **Limits:** as you stated them, including no real Spanner or Neo4j, no CI 3.12, and no migration or cutover claim.

Spend was about $3.3 of the $5 cap.
