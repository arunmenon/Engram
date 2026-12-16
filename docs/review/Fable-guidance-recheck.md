**Verdict: both blockers are resolved, and I found no new blockers in this increment.** This is a static review of the supplied diff only. I did not reproduce the reported 140 passes.

**Prior blockers**
1. **Override renderer pinning: resolved.**
   - `prompt_revision.py:62-72` hashes the schema version, renderer version, full revision and rendered wrapper. A wrapper change therefore invalidates the pin even without a version bump.
   - `tenancy.py:162-165` compares that digest with the pin and rejects mismatches.
   - `prompt_revision.py:37` now checks size after escaping.
   - `test_tenant_catalog.py:325-334` covers the golden wrapper, renderer mutation and escaped size.
2. **Worker wiring: resolved.**
   - `test_runtime_tenant_binding.py:249-277` runs A/B/A from `TenantBinding` through `_build_consumer` to the rendered request.
   - Removing `worker/__main__.py:170` would now fail the guidance assertions at `:276-277`.

**Non-blocking**
- There is no literal digest fixture or `SCHEMA_VERSION` mutation test.
- "Restart" means reconstruction within one process.
- Accepted records are stubbed at `test_runtime_tenant_binding.py:244`, so this does not prove durable provenance lookup.

**One-domain assumptions**
- I found none in the runtime code shown. Eligibility comes from pack declarations (`tenancy.py:149-153`).
- Positive extraction evidence is PDLC-only. Routing between two extraction-capable packs in one revision is unproven.
- Retrieval covers PDLC and Procurement, but with identical guidance and one tenant (`test_runtime_tenant_binding.py:169-174`). It proves neither domain-specific guidance nor A/B retrieval isolation.

**Remaining gates**
- Typed descriptions, schema references and shared-term conflict resolution
- Admission and event bindings, revocation, commit fences, retention and backlog migration
- Execution, skip and fallback traces
- Isolated Workbench mode and #198
- Real provider, sandbox Spanner and retrieval evidence
- API/worker staging digest match, mismatch refusal and rollback
- Full regression, including Finance where supported

This approval covers the typed guidance and rendering checkpoint only. #199 should stay open.
