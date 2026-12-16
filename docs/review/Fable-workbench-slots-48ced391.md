## Verdict: no concrete blockers in the supplied text

This clears the controlled checkpoint only, not live acceptance. I ran nothing. The SHA range and the 38-test result are as you reported them.

**Verified by reading**
- **Before claim:** stale engine revision, a different bundle object, a missing manifest, a wrong run-ID fingerprint and a bound-database alias are all rejected.
- **Identity:** only `tenant_id` changes in the slot guidance. Base manifests are compared with guidance removed, and the fingerprint covers tenant, binding, resource, epoch, bundle and manifest.
- **After claim:** a digest, tenant, resource, binding or pool mismatch quarantines the slot.
- **Evidence:** each arm is built only after the context exits with `cleanup == "verified"` and both manifests match.
- **Backend switch:** memory evidence becomes stale, unacknowledged requests get 409, and an unavailable slot interrupts the run without memory fallback.

## Non-blocking remediation
1. **Bundle test is masked.** `test_invalid_prompt_slot_never_claimed` uses a stale engine revision in both iterations, so deleting the bundle check would still pass. Set the current revision in the mismatched-bundle case.
2. **No supplied test completes `compare()` through `SpannerExecution`.** Add a controlled three-arm success asserting `sandbox` fields, plus a cleanup failure asserting that no report is published.
3. **`settings.llm = source.llm` copies the whole object**, while the manifest covers five LLM fields. Copy those explicitly so a future credential or endpoint field cannot cross into the slot.
4. **Sandbox evidence is not in the UI's `Arm` type.** Show slot manifest, epoch and cleanup state if operators must review them.

## Residual acceptance gates
- Complete a three-arm run on a real dedicated pool for both packs, with independently confirmed cleanup.
- Confirm that the control schema accepts the new 104-character run ID. The supplied tests use a fake slot.
- Confirm real ledger and worker checks accept the split identity: events are admitted under the slot binding, while extraction uses the source manifest.
- Confirm `read_new(1, 100)` tolerates real Spanner latency. An empty read aborts the comparison.
- Exercise cancellation, lease expiry, revocation and cleanup failure against real Spanner.
- Track actual model calls and the staging digest proof separately. Keep #198 and #199 open.

## Domain assumptions
- `LLMSettings`, `intent` and `hyde` currently contain no credentials.
- Pool provisioning guarantees that slots are dedicated. The alias check covers only the bound tenant's database, not other tenants' databases.
- Both sides use the same canonical form for database resource strings.
- Slot schemas support the source embedding dimensions. These come from source settings and are not part of the slot binding or prompt manifest.
- Fixture answers are synthetic. They show mechanics, not PDLC or Procurement extraction quality.

**Next step:** fix items 1 and 2, rerun the focused tests, then proceed to the combined regression checkpoint. Neither fix needs live access.
