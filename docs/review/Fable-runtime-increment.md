# Checkpoint review: Engram #199, `c1964024..b70c84bf`

**Verdict: changes requested.** The glossary, dispatch logging, revocation and transaction designs are sound in the supplied text. Two blockers are visible in the diff, and a third depends on consumer code I was not given. This was a static review: I ran nothing, and line numbers are derived from hunk headers.

## Blockers

**1. One tenant's missing archive stops every tenant.**
- **Location:** `src/context_graph/deployment.py:329-334`
- `Deployment.__init__` reads the archive for every pinned binding and raises on the first failure. A lost or badly permissioned file for tenant A therefore also stops healthy tenant B, including an unpinned B.
- This contradicts "healthy tenants continue" and "unpinned deployments stay independent of archive availability". The archive is not needed to serve, because the resolved file already holds the active revision.
- It also blocks recovery. `restore_candidate` needs a constructed `Deployment`, so losing the current archive prevents restoring an intact earlier one.
- **Fix:** record archive failure per tenant, deny only that tenant, and let the restore check run without the current archive. Add a test with one damaged pinned tenant and one healthy tenant.

**2. Default extraction behavior changes for bound tenants that have no overrides.**
- **Location:** `src/context_graph/worker/__main__.py:172-174`, `src/context_graph/worker/pack_extraction.py:155-159, 236-254`
- The strict path is gated on `tenant_binding`, not on a pin or override. Previously an unparseable answer was logged and skipped, and valid proposals survived alongside rejected ones. Now either case raises and discards the whole event.
- In a composed tenant, one bad Procurement link also discards a valid PDLC decision.
- All-or-nothing handling matches the atomic-write expectation, but it conflicts with "preserve current behavior for tenants without overrides".
- **Fix:** separate atomic commit from rejection policy, or explicitly accept and document the change for all bound tenants. Either way, define the terminal handling for a repeatedly rejected answer, so it cannot cause unbounded paid retries.

**3. A missing document is now a fence error (conditional on `consumer.py`).**
- **Location:** `src/context_graph/worker/pack_extraction.py:140-144`
- On the provenance path, `document is None` used to reach the log-and-return branch. It now raises `RuntimeFencedError`, the same class used for revocation.
- If `BaseConsumer` treats that class as fatal or leaves the message unacknowledged, one erased or missing event can stall the worker.
- **Fix:** keep `RuntimeFencedError` for identity mismatch and give missing records a distinct skip or quarantine outcome. Otherwise, show that the consumer already handles this safely.

## Areas reviewed without a blocker

- **Glossary:** normalization, cross-step conflicts, ownership, kind and proposable-target checks match the stated rules. Extraction terms stay local.
- **Digest binding and recovery:** restoration recomputes the full snapshot digest and checks tenant, binding and database. It has no activation path.
- **Dispatch and fallback:** dispatch is recorded immediately before the SDK call and separately from the outcome. Booleans, non-text and blank responses fall back.
- **Secrecy:** the changed log calls omit prompts, answers and tracebacks.
- **Revocation:** checks surround each model call, and intent outcomes are held until the final check. The commit rechecks the fence inside the transaction, including on retry.
- **Transaction safety:** endpoint and budget checks precede mutation. Create-only writes preserve reviewed state.

## Assumptions that may hold for only one pack

- **Fixed intents:** `intent_classifier.py:127-137` filters on `_VALID_INTENTS` and falls back to the fixed `classify_intent`. The engine's own fallback uses the registry-aware `_classify`. Pack-declared intents may be dropped when LLM intent is enabled. This predates the diff, but it matters for the "permitted intents" requirement.
- **No lookups or states:** `pack_extraction.py:246` rejects any plan containing them. PDLC passes, but a link-oriented pack that emits lookups would always fail, with the misleading reason `rejected_proposals`.
- **Procurement proposals:** the composed worker test always returns an empty Procurement answer. `FULFILLS_REQUEST` is hand-built in the adapter test, so no Procurement proposal has gone from model answer through `profile.plan` to commit.
- **Composed retrieval:** intent and HyDE dispatch are tested with each pack alone. The composed tenant is tested only for glossary validation.

## Follow-ups

1. Add a worker test where PDLC and the temporary Procurement profile both return non-empty proposals. Complete this before claiming the composed atomic criterion.
2. Bind each event to its admission digest. Workers currently log the process's digest, so the logs do not prove which digest admitted the event.
3. Distinguish `authority_unavailable` from `authority_denied`. `PromptAuthority.require` reports transient failures as denial.
4. Treat a dispatch with no outcome as unknown. Cancellation can drop deferred outcomes.
5. Expose dispatches to the evaluation capture. `capture_prompt_outcomes` collects outcomes only, so Workbench would have to parse logs.
6. Check for `AtomicExtraction` support at startup rather than on the first event.
7. Check endpoints before model calls where possible. A projection delay currently repeats paid calls on retry.
8. Allowlist the `intent` and `hyde` archive fields individually. Full `model_dump` would archive any secret field added later.
9. Log a safe error category with `generate_text_failed`, which now gives no diagnostic reason.

## External evidence gaps

- **Final revision:** the reported runs used working trees over intermediate commits. No consolidated run at `b70c84bf` was supplied.
- **Unseen code:** `BaseConsumer` retry, acknowledgement and dead-letter behavior, `TenantFence` contents, and the full override size validator.
- **Live behavior:** provider execution, SDK retries, real Spanner contention and ambiguous commits, and the latency of the added authority snapshots.
- **Deployment:** whether the target secret mounts satisfy the private-directory and no-symlink rules.
- **Lifecycle:** staged activation, API and worker acknowledgement, draining on retained versions, legacy backlog, and reconciliation of interrupted comparisons.
- **Domains:** there is no independent Sales, Finance or Incident Operations coverage. Stock Procurement extraction remains unsupported, and the augmented pack does not change that.

Resolving the blockers would clear this increment only, not runtime or deployment approval.
