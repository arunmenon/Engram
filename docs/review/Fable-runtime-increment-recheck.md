# Recheck: Engram #199, `b70c84bf..554b614d`

**Verdict: the three prior blockers are resolved as originally stated, but there is one new narrow blocker in default parity.** This was a static review of the supplied text. I ran nothing, and the test results are as you reported them.

## Prior blockers

**1. Tenant archive isolation: cleared.**
- Archive failure is now recorded per tenant. `binding()` denies only that tenant, and restore review still works through `_review_binding`.
- Credential collisions are checked across all configured tenants before filtering, so a denied token cannot authenticate as a healthy tenant.
- The tests cover a damaged PDLC tenant beside a healthy unpinned Procurement tenant, and a restore from intact earlier history.
- This relies on `_read_snapshot` converting every read, permission and parse failure to `DeploymentError`, because nothing else is caught. I can't see that function.

**2. Default extraction behavior: cleared for answer handling.**
- Strict handling now requires both an authority and an extraction step. Otherwise, invalid JSON is skipped and valid proposals survive rejected ones.
- The added authority check before legacy writes is a revocation fence, not a change to acceptance.
- With an extraction override, rejecting the whole event across all packs matches your stated decision.
- Candidate search still has a parity gap, described below.

**3. Missing ledger entry: cleared, and I withdraw the original concern.**
- `SpannerEventLog.get_accepted_records` already raises `RuntimeFencedError` for missing input, so the consumer check adds no new failure mode on that path.
- The worker stops without acknowledging the message. That is fail-closed and consistent with treating this as an integrity failure.
- A missing graph endpoint is now a `ConflictError`. It follows the ordinary failure path, where pending recovery dead-letters it after `max_retries`.

## New blocker

**An intent or HyDE override can change inherited extraction prompts.**
- **Location:** `src/context_graph/worker/pack_extraction.py`, in the widened known-item search (hunk at line 305).
- The condition matches any revision step with the same pack. It does not require `step.step == "extraction"`, although the `_atomic` check does.
- A tenant with only an intent or HyDE override for a pack would therefore get source-endpoint candidates in its inherited extraction prompt. Because labels are sorted and capped by `known_limit`, these could also displace the original targets.
- This contradicts both the adjacent comment and the "no extraction overrides preserve legacy" rule.
- **Condition:** it applies if intent or HyDE steps can carry a pack name. I can't see `StepGuidance`; if validation forbids that, this is not a blocker.
- **Fix:** add `step.step == "extraction"` to the condition. Add a test that an intent-only or HyDE-only override leaves the extraction prompt and partial acceptance unchanged. The current parity test uses no revision, so it misses this case.

## Domain-only assumptions

- **Link-only packs:** source-endpoint search is enabled only by explicit guidance. Inherited link-only extraction still searches targets only, so it can miss sources as Procurement did.
- **Candidate ordering:** alphabetical label order under a shared cap may suit small packs but starve targets in packs with many source types.
- **Lookups and states:** strict mode still rejects any plan containing them. That suits PDLC, but a pack that depends on them would always fail once overridden.
- **Procurement evidence:** the non-empty path now reaches commit, but with a synthetic profile, intercepted model calls and memory storage. It does not establish stock Procurement support.

## Follow-ups (not blocking)

1. **Duplicate tenants:** `_configured` is keyed by tenant ID, so duplicates collapse before `TenantCatalog` sees them. Confirm they are rejected earlier, or pass the original binding list to the catalog.
2. **Archive compatibility:** the `intent` and `hyde` allowlists may change archive digests. Pinned files prepared at `b70c84bf` could then show as unavailable until prepared again. Also confirm the lists include every behavior-affecting field.
3. **`check` command:** it fails globally if any archive is unavailable. Do not use it as a shared startup gate, or add a per-tenant mode.
4. **Erased events:** if erasure is supported, a pending delivery for an erased event would stop that worker. Define an authenticated tombstone outcome.
5. **Projection delay:** retries are bounded but repeat paid model calls. Confirm the backoff gives projection time to catch up before dead-lettering.

Fixing or disproving the new blocker would clear this increment only. It would not establish hosted behavior or deployment readiness.
