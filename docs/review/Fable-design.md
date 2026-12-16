# Verdict: changes required before #199 implementation

The direction is sound, but several contracts are undefined. This review covers the supplied text only. I inspected no code and ran no tests.

## Blockers

1. **Activation semantics.** "Atomically per run" doesn't define a run across queued events, retries, and API and worker restarts. Specify whether jobs carry the manifest digest at enqueue, and what happens to in-flight work during activation or rollback.
2. **Worker tenant identity.** Workers have no request authentication. Define how the binding reaches them, how it is verified, and what happens when an event's tenant and the binding disagree.
3. **Manifest schema.** Enumerate the digest inputs: canonical serialization, pack versions and order, template versions, guidance, enablement flags, and model settings. State whether model settings are pinned or only bound to results.
4. **Fail-closed scope.** Separate "no override" (defaults) from "pin unresolvable" (refuse). Define whether one tenant's invalid pin blocks the whole process or only that tenant.
5. **Shared retrieval precedence.** "Glossary or engine defaults" leaves open who detects conflicts, what counts as one, and what is served while one is unresolved.
6. **Guidance as an injection surface.** Tenant text could contradict output contracts. Define bounds, delimiting, and post-output validation that is independent of the prompt.
7. **Approval authority.** Name the approver role, whether self-approval is allowed, and how approval is rechecked at #197 handoff.

## Missing counterexamples

- Same pack and guidance text, different tenants: caches must remain isolated even if content digests match.
- Activation between extraction and retrieval, or during a retry.
- API on the new digest while the worker is on the old one.
- Pack upgrade removes a type that approved guidance references.
- An edit lands between comparison and approval.
- HyDE enabled but timing out, or returning empty output: must be recorded as fallback, not coverage.
- Guidance requests a disallowed type or a changed output format.
- Sample data or prompt text leaks into traces or error messages.
- Identical baseline and candidate still differ: without repeated runs, model variance looks like a prompt effect.

## Single-domain assumptions

- "Reject a result borrowing a synonym from the other domain" fails when packs legitimately share a term. "Change", "approval" or "order" may be valid in both PDLC and Procurement. Test provenance of the rendered guidance, not word presence.
- Per-pack isolation is clear for extraction, but a multi-pack tenant's retrieval query may span domains. Add a tenant with both packs active and an ambiguous term.
- Finance "where fixtures support it" is too loose. List the covered packs and record the gaps.

## Minimum acceptance evidence

- Golden parity: byte-identical rendered requests without overrides, for every available pack.
- Two tenants, alternating calls and restart, with captured requests and denied cross-tenant access.
- Rejection tests for missing, incompatible, and mismatched pins before serving.
- Call counts proving zero calls when disabled, with actual, mock, skipped, and fallback states distinct.
- Real worker extraction to sandbox Spanner to retrieval, for PDLC and Procurement separately, with intent and HyDE exercised.
- Clean-state proof and repeated baseline runs.
- Stale and unauthorized approval denial, plus audited restore with a replay warning.
- Staging digest match on API and worker, and mismatch refusal.

All evidence must cite the tested SHA. The last item depends on #197, so #199 and #198 stay open until it is proven.

**Next step:** resolve blockers 1–5 in a written contract and resubmit it before runtime work. Blockers 6 and 7 must close before Workbench drafts and approvals, respectively.
