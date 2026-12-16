**Verdict: no blockers in the diff.** It supports "this process composed with this manifest", but not "this prompt was used" or "staging is verified". This was a static review: I didn't run the tests or check the SHAs or Workbench parity.

**Leaks: none found**
- The record contains only role, consumer, digests and epoch. It has no tenant ID, revision name, guidance or settings.
- The trade-off is attribution. Unpinned tenants with the same configuration can emit identical digests, so you need deployment metadata to tell them apart.

**Claims to tighten (non-blocking)**
1. **Loaded doesn't mean pinned.** `prompt_manifest_digest` is set to the computed digest even when there is no pin, so unpinned bindings also emit `prompt_manifest_loaded`. Add a `pinned` boolean, or document that the event doesn't prove a pin.
2. **"After startup" is slightly too strong.** The API logs before `yield`, and the worker logs before `consumer.run()`. "After runtime composition, before serving or consuming" is accurate.
3. **A missing record is ambiguous.** It could mean an unbound process, an uncanonicalizable legacy configuration (digest `None`), failed startup or filtered INFO logs.
4. **The digest doesn't attest prompt text.** The built-in templates contribute only their `PROMPT_VERSION`, so a text edit without a version bump isn't detected through them. The shown code also doesn't check `engine_revision` against the deployed SHA.

**Compatibility: looks good**
- The change is additive, does nothing without a binding, and leaves digest calculation and public signatures alone. The `TYPE_CHECKING` import avoids a new runtime cycle.
- If logging raises, both call sites still reach store cleanup.
- All worker types emit the event, including any that never use prompts, so don't count it as prompt usage.

**Test limits**
- The tests cover both packs, exact fields and no record on mismatched settings.
- They replace the logger, stores, signal registration and consumer loop. That leaves real Spanner checks, log delivery and actual consumption unproven.
- There is no visible assertion for unbound or unpinned startup, or for a store-open failure. The code order does prevent a record if opening stores raises.

**Still needed in staging**
- Match one record per expected API process or bound child, and one per worker, to the expected digest, epoch and deployed SHA.
- Confirm that INFO events reach the log sink.
- Verify prompt use separately through `prompt_dispatch` and `prompt_outcome`.

**Recommendation:** merge after fixing the docstring, preferably with `pinned` added. Apply the same edits to Workbench, and keep #199's staging and activation criteria open.
