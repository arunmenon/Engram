**Verdict: changes requested, with two blockers.** This is a static review of the diff only. I did not reproduce the 138 passes.

**Blockers**
1. **The override renderer is not pinned.** `prompt_revision.py:59-61` hashes only the base digest and revision data. The wrapper instructions and escaping at `:38-45` have no version. Changing them alters model requests while the old pin still validates, the same class of defect as the earlier renderer blocker. Add schema and override-renderer versions to the digest, plus a mutation test and golden fixture. Dismiss this only if the base digest, whose construction isn't shown, already covers this source.
2. **Worker wiring is unproven.** `test_pack_extraction.py:444` injects revisions directly into the consumer. Nothing shown covers `TenantBinding` → `_build_consumer` → rendered request. Deleting `worker/__main__.py:170` would silently serve default prompts under a valid pin, apparently with tests still passing. Add a bound A/B/A test through `_build_consumer`.

**Domain assumptions**
- I found no hardcoded domain in the runtime code. Eligibility comes from pack declarations.
- Extraction rendering is tested only on PDLC. Procurement correctly rejects extraction guidance.
- Add a composed revision with two extraction-capable packs to prove routing.
- Retrieval tests use identical generic guidance and one tenant, so they prove neither domain separation nor A/B isolation.

**Non-blocking**
- `app.py:103`: explicit `use_hyde` requests now do nothing when HyDE is disabled, including for unpinned tenants. This matches the contract but changes behavior, so document it.
- `app.py:138`: the configured HyDE timeout replaces the engine's 2.0s default. Confirm the defaults match.
- `prompt_revision.py:34,40`: size is checked before escaping, so `<` or `>` can expand sixfold.
- Confirm deployment validation errors cannot expose guidance.

**Remaining gates**
- Typed descriptions, schema references and shared-term conflict resolution (terminology is currently free text)
- Admission and event bindings, revocation, commit fences and retention
- Execution, skip and fallback traces
- Isolated Workbench mode and #198
- Real provider, sandbox Spanner and retrieval evidence
- API/worker staging digest match, mismatch refusal and rollback
- Full regression, including Finance where supported
