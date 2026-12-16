# Engram onboarding Slice 3 | Tenant prompt lifecycle

Current integration base be250e49. Results before the integration refresh refer to 1bed7f28. Search remains local. Provider-backed intent and HyDE trials are confined to synthetic sandbox comparisons.

[Runtime draft PR #234](https://github.com/arunmenon/Engram/pull/234) targets integration/engram-ontology-v2. [Integration review](Fable-v2-runtime.md) identified an ambient prompt pin on legacy snapshots. Fixed in f93e0e1a, 107 tests passed including PDLC and Procurement. [Focused recheck](Fable-v2-pin-recheck.md) cleared the finding. [Workbench draft PR #235](https://github.com/arunmenon/Engram/pull/235) stacks on #234. Both issues remain open pending combined and live evidence.

Implement and track Engram onboarding Slice 3, #199 runtime then #198 prompt lifecycle, in arunmenon/Engram. Use latest integration/engram-ontology-v2, preserve dirty checkout, isolated worktrees and focused draft PRs. Read both issues and comments. No merge, deployment or production access.
1. Design and test immutable validated tenant prompt manifests for pack extraction, optional intent and HyDE. Pin pack composition, template and guidance versions across API and workers via authenticated tenant binding. Preserve defaults, engine guardrails and disabled paths. Define multi-pack precedence, reject invalid pins, isolate caches across restart. Trace revision, actual calls, skips and fallbacks safely.
2. Workbench shows effective prompts, scope and enabled state. Support bounded drafts, preview, diff, reset, compare, stale-result invalidation, authorized approval, audit, version restoration and immutable handoff to #197. Explain replay needs. No live changes.
3. Compare identical versioned samples and settings in clean isolated states across two tenants. Show entities, links, ranked evidence and missing/unexpected results. Test denial, upgrade, failure, disabled and fallback paths. Coordinate #177/Slice 4 for real extraction, Spanner and retrieval. Track actual model calls and staging digest proof separately. Never claim mock or deferred evidence as live acceptance.
Write expected and counterexample results before tests, regression tests before changes, follow AGENTS cross-pack rules. Track per-criterion state, pillars, dependencies, SHAs, evidence, PRs, review verdicts, blockers and next steps. Independent Fable via Claude CLI model fable at design, runtime, Workbench and combined regression checkpoints. Supply sanitized actual diffs, criteria, reproducible per-domain evidence and tested SHA. Resolve blockers and rerun tests and focused review. Report residual live gates and keep issues open until proven.

## Checkpoints

| Work | Owner pillars | Dependency | State | Proof required |
|---|---|---|---|---|
| Contract and threat review | 2,3,5,6 | Open #199 and #198 | Approved for runtime work | [Design recheck](Fable-recheck.md) |
| #199 runtime | 2,3,6 | Contract | Draft #234. API retrieval local-only, live sandbox worker exercised | Default parity, tenant isolation across restart, rejection before serving, call traces |
| #198 operator experience | 5 | Resolver | Draft #235. Synthetic authorization and handoff verified, no activation | Browser and API journeys, audit and stale approval denial |
| Sandbox and combined verification | 2,3,5,6 | #177 coordination | Spanner delivery failed exact graph checks at 036e88c0 and d975e637. Procurement passed without extraction at 036e88c0 | Separate graph states, actual worker and retrieval evidence, full regression |
| Staging verification | 2,3,6 | #197 authorized promotion | Pending external verification | Digest matching on both processes, mismatch refused |

### Evidence by acceptance criterion

The drafts started from be250e49. A separate compatibility run tested integration 3b430975 before the startup and empty-result changes.

| Criterion | Verified | Remaining boundary |
|---|---|---|
| #199.1 tenant separation | Restart tests render distinct tenant guidance. Dedicated leases 212–215 checked distinct manifests and prior-worker denial on each pack. | Sequential sandbox leases, no simultaneous deployed tenants. |
| #199.2 actual execution | [Initial trial](slice-3-spanner-036e88c0.json), [atomic diagnostic](slice-3-atomic-1676754f.json) and [guidance trial](slice-3-guidance-d975e637.json) separate storage, dispatch, graph and ranking outcomes. | Delivery failed exact graph checks in both OpenAI runs. HyDE lacked an indexed embedding channel and cannot count as effective retrieval coverage. |
| #199.3 startup and restoration | [Sandbox records](slice-3-startup-fe4299e0.json) agree and negative tests refused both wrong pins. Restoration checks preserve replay warnings. | #197 needs authorized staging records for the approved artifact, matching build and negative startup proof. |
| #199.4 compatibility | Eight default prompt configurations matched. Disabled and fallback tests use synthetic workloads. | No production access or production behavior claim. |
| #198.1–2 library and drafts | Browser preview, scoped editor, inherited reset, diff, and recovery. See test_workbench_prompts.py and prompt-upgrade.cjs. | Screen reader behavior unverified. |
| #198.3 comparison | Three isolated arms, independent control, graph and ranking differences, failure traces and separate provider receipts. See prompt-diagnostics.cjs. | Simulated UI replay does not change the failed graph result. |
| #198.4 approval and handoff | test_prompt_approval.py covers admin separation, revocation, invalidation and verified download. | No real approval, promotion or activation. |
| #198.5 isolation and upgrades | Tenant grant, rebind and restoration tests plus keyboard recovery for both packs. | A restored prompt does not undo existing graph writes. |

## Proposed decisions for review

Use server-derived tenant identity. Resolve one manifest atomically per run. Pack guidance applies only to that pack. Shared retrieval uses a tenant-approved shared glossary or engine defaults. Surface conflicting terms for explicit resolution. Never choose a pack by list order. Cache by tenant, bundle and manifest digest. Bind approvals to immutable test inputs and outputs. Fail closed on invalid explicit pins. Restore through a new audited decision. Keep existing graph writes. Retain deterministic checks and distinguish real, simulated, failed, skipped and fallback steps.

## Expected outcomes before tests

- PDLC change review and Procurement invoice matching exercise different entities and links. Each must use its own guidance. Reject a result borrowing a synonym from the other domain.
- Two tenants share a pack with different approved examples. Alternating calls and restarts retain separate renderings. Direct cross-tenant revision access must fail.
- Baseline and candidate must start clean. Reject comparison reuse after edits, upgrades or changed model settings. Disabled features make zero calls. Artifact-only retrieval cannot prove HyDE ran.
- Track memory backend and real sandbox Spanner separately. Include other available packs in regression and Finance where fixtures support it.

### Startup evidence for #199

Before editing, expect the API child and pack worker to record the same bound manifest, bundle digest and epoch after successful initialization on both PDLC and Procurement. Reject a mismatched pin before startup without a success record. Limit the event to those values plus role and worker kind. Do not log tenant names, raw guidance, credentials or resources. Local composition is separate from the #197 staging gate.

At 4f87702d both composition probes failed before the change and passed afterwards. The broader runtime selection passed 143 tests across tenant binding, catalog, deployment, worker fencing and extraction. Ruff, formatting and mypy passed. [Independent startup review](Fable-startup-4f87702d.md) found no blocker. The combined branch carries the same change at fe4299e0.

For authorized #197 verification, first verify the approved package and explicit pin against the deployment configuration and build revision. Correlate the deployment and tenant using restricted release metadata. At INFO level find prompt_manifest_loaded for the API and the pack_extraction worker after composition and before request or event processing. Compare both manifest_digest values to the approved manifest, bundle_digest to the approved bundle and epoch to the target deployment epoch. Require a controlled wrong-pin rejection before serving. Record the approved package digest, build SHA, both matching records and the rejection separately. Do not include prompt text or credentials.

An unpinned default can also emit a digest. A record alone cannot prove a pin, readiness, dispatch, template source equality or deployment identity. Absent records are inconclusive. Preserve separate dispatch and outcome evidence. Local tests use memory stores and stop before consuming events. Staging remains unverified.

Before changing telemetry, verify a valid empty extraction reports generated with no_proposals. Test both ordinary and atomic paths. In a mixed batch, link-only Procurement must still report applied, empty PDLC must report no_proposals and rejected content must stay an error.

All three empty-result probes initially reported applied. The worker now distinguishes a generated empty proposal list from applied nodes or links, preserving rejection and commit checks. 81 tests passed across pack extraction, runtime tenant binding and worker fences. Ruff and mypy passed.

## Source acceptance criteria
### [#199](https://github.com/arunmenon/Engram/issues/199)

## Why this needs engine work

Workbench already uses Engram. At 9013a83f, src/context_graph/workbench/sandbox.py runs PackProjector and ArtifactRetriever with isolated storage, including configured Spanner. workbench/engine.py explicitly flags extraction worker sandbox support as missing. A passing projection and retrieval scenario cannot establish which LLM prompts ran or how they affected results.

Pack extraction combines fixed instructions with pack-defined guidance (domain/pack_extraction.py). Optional subgraph intent classification and HyDE query expansion use code-defined templates (adapters/llm/intent_classifier.py and domain/query_expansion.py). Both are off by default. Artifact retrieval is a separate path.

## Runtime contract

- Define versioned, validated artifacts for configurable guidance and examples. Reuse pack metadata and preserve current behavior for tenants without overrides. Keep authorization, schema validation, output constraints and guardrails in engine code.
- Resolve an immutable manifest through the authenticated tenant binding at startup or controlled activation. Pin pack composition, prompt revisions and template versions across API and workers. Specify precedence for shared retrieval settings versus per-pack extraction. Reject missing, incompatible or mismatched explicitly pinned artifacts. Prevent cache leakage across tenants.
- Wire the resolver into worker extraction and optional retrieval calls. Record effective revision identifiers, execution, fallback and skip reasons without logging sensitive prompt inputs.
- Add an isolated Workbench mode that uses the same resolver and runtime paths with sandbox credentials and storage. Preserve fast deterministic checks. A model-backed run must distinguish actual calls from mocks or fallbacks.

## Acceptance evidence

1. Two tenants using the same pack and different prompt versions produce the expected distinct rendered requests with no cross-tenant reuse, including after restart.
2. Trace a sample event through actual worker extraction, graph writes on sandbox Spanner and retrieval against expected evidence. Exercise intent classification and HyDE when enabled. Demonstrate disabled paths make no calls and fallback cannot count as prompt coverage.
3. Verify the tested manifest digest matches the one loaded in staging by both worker and API. Reject a mismatched version before serving. Reverting the prompt version does not undo graph writes.
4. Verify backward compatibility without overrides and isolation from production data.

This supplies the engine dependency for #198 (operator review and comparison) and #197 (promotion of the approved bundle including prompt artifacts). Keep UI and deployment orchestration in those issues.

### [#198](https://github.com/arunmenon/Engram/issues/198)

## Operator goal

During tenant onboarding, show the prompts that Engram will actually use. Let the operator review domain guidance, try a change against representative data, compare outcomes and pin an approved revision for that tenant. Connect the handoff to #197.

## Current behavior

- Pack extraction builds a profile per active pack declaring extraction. Shared instructions are combined with allowed types, descriptions, fields, synonyms and relationship guidance. See src/context_graph/domain/pack_extraction.py and worker/pack_extraction.py under the same package.
- Subgraph retrieval has two optional LLM steps. Intent classification uses a fixed template and validated intent set (adapters/llm/intent_classifier.py). HyDE generates a hypothetical passage for semantic search (domain/query_expansion.py). Both default off. Artifact retrieval uses registry classification. Editing a prompt should never silently enable an LLM path or imply it ran.
- See src/context_graph/api/app.py and retrieval/engine.py for runtime wiring. This is a proposed lifecycle across Workbench and runtime.

## Proposed onboarding workflow and acceptance criteria

1. Show a tenant prompt library grouped by extraction and retrieval. Identify scope (pack or shared retrieval step), enabled state, inherited defaults, active version and effective rendered preview using sample inputs. Explain which steps apply to the selected query path.
2. Create a tenant-scoped draft. Allow terminology, descriptions, examples and bounded guidance. Keep output contracts, allowed types, intent validation, trust rules and engine safeguards enforced. Show the diff and support reverting to inherited defaults.
3. Offer a quick isolated comparison using the same approved sample documents, events, questions, expected results and model settings for baseline and candidate. Run actual extraction, graph writes and retrieval in separate clean sandbox states. Show extracted entities and links, missing or unexpected facts, ranked evidence and expected-result checks side by side. Report skipped steps, fallbacks, errors and model calls so a bypass cannot appear as a successful prompt test.
4. Bind results to the tenant, pack bundle, prompt revisions, model configuration and test dataset version. Invalidate stale results after edits. Require authorized approval and pin immutable versions for API and workers through #197. Record who approved what and verify which versions ran. Leave live behavior unchanged during preview.
5. Demonstrate isolation with two tenants using the same pack, including unauthorized access rejection. Cover disabled retrieval features, failed comparisons, pack upgrades requiring revalidation and restoration of a previous prompt version. Explain that restoring a prompt does not reverse graph writes and flag any replay needs.

## Scope

Start with extraction and the two optional retrieval prompts. Keep the standard onboarding path usable without customization. Decide how to resolve conflicting terminology across multiple packs for shared retrieval prompts. Coordinate runtime dependencies with #197 without changing the current implementation sequence.

## Design review 1 and revised contract

[Initial Fable review](Fable-design.md) requested changes. The following proposed rules supersede earlier shorthand. Validate feasibility in the repository before implementing. No new authorization is granted.

1. Capture the active digest at API request admission and trusted event enqueue. Persist an immutable server-owned binding alongside event identity, including for retries. A comparison run binds all steps to one digest per arm. Independent later queries use their own admission digest. Record both when comparing historical writes. Switch new admissions only after API and workers acknowledge a staged digest and a single conditional activation succeeds. Check readiness against authoritative active generation before serving. Drain already admitted work on retained versions unless revoked. Quarantine missing or revoked bindings. Legacy backlog requires verified pre-pin history or explicit migration. Rollback follows the same procedure.
2. Workers authenticate to a tenant-scoped control store using service identity. Resolve tenant from authorized subscription and trusted event record. Verify immutable binding against both and its recorded digest before model or graph access. Reject forged, missing or mismatched identity. No authority from payload. Namespace caches by environment and tenant even for identical hashes. Never share rendered input across requests.
3. SHA-256 over RFC 8785 canonical JSON includes schema version, ordered pack IDs, versions and content hashes, prompt revisions and content hashes, template and renderer versions, resolved default hashes, glossary decisions, enablement and pinned non-secret model configuration including provider, model revision and sampling. Credentials stay outside. Reject unknown or ambiguous values. Bind dataset digest, expected results, manifest, run output hashes and actor separately to immutable comparison evidence.
4. Only an authoritative explicit absence of overrides selects existing defaults. A lookup failure never means absence. Reject invalid explicit pins before serving that tenant. Healthy tenants continue. If the authority itself cannot be verified deny affected admissions. Never silently downgrade.
5. The composition validator groups shared terms by Unicode NFKC, case folding and collapsed whitespace. Distinct canonical targets or incompatible definitions require an explicit tenant shared resolution, qualified alternatives or exclusion. No implicit export of pack guidance to retrieval. Block candidate approval until resolved. Keep prior valid active configuration. Verify shared terms by provenance, replacing the earlier synonym exclusion check. Include a composed PDLC and Procurement tenant with ambiguous approval terminology.
6. Proposed editable fields only include typed terminology, descriptions, examples and guidance. Enforce 8 KiB total UTF-8 overrides per step, maximum 10 examples, reject unknown fields and invalid schema references. Encode as untrusted structured data separate from instructions. Never evaluate templates from users. Validate every model result independently against active schema, permitted intents, trust and output constraints. No tools or authority from text. Log allowlisted identifiers and reason codes only.
7. Proposed separate authorized tenant prompt approver, distinct from author. Map to existing permissions or fail closed. At approval and #197 handoff recheck authority, revocation, tenant, author separation and current comparison bindings in conditional writes. Invalidate on concurrent edits, upgrades and stale results. No preview activation. Record actor, time and digests.

All counterexamples and acceptance evidence in Fable-design.md are mandatory checklist items. Repeat unchanged baseline controls and report variance. Record fixture inventory and missing domains explicitly. Track live gates separately from delivery readiness.

## Current status

[Fable recheck](Fable-recheck.md) approved the design for runtime work. The Slice 3 goal is active. Runtime checkpoint fe9ce07e covers dispatch auditing, composed extraction and typed glossary checks. #198 library and drafts are underway on the stacked Workbench branch. OpenAI memory evidence and failed PDLC checks are recorded below. Spanner and staging evidence remain open.

Before runtime review verify revocation immediately before every model call and graph commit. Fence commits by binding generation. Mark interrupted runs incomplete, quarantine partial results, report committed writes and require reconciliation before replay. Structured encoding applies only to overrides. Preserve byte-identical default requests. Retain pinned components through the longest applicable retry, replay and rollback window and while any active, pending or restorable binding references them. If a window is unknown, retain indefinitely pending policy. Reject activation or restore if any component is unavailable.

Before Workbench approval map an existing authorized tenant permission or keep approval disabled. Next action is to inspect the actual tenant authority, version storage and event admission paths against this proposal.

## #199 runtime in progress on feature/199-tenant-prompt-runtime

Base 1bed7f28. Pure tenant configuration boundary, no network. For PDLC change reviews and Procurement requests, a valid digest without the corresponding manifest must reject startup before any service opens. Silently selecting the default template is a failure. Unpinned bindings must continue to load. Full backend verification remains pending.

Red regression recorded against 1bed7f28 with the new test only. Run `python -m pytest -q tests/unit/test_tenant_catalog.py -k unresolved_prompt --tb=short`. Both unpinned controls loaded. PDLC and Procurement both admitted the proposed unresolved pin instead of raising TenantConfigurationError. This specifies new behavior for #199. No live Spanner or model used. Next implement validated resolution at TenantBinding construction, preserving pre-existing unpinned policy digests. Check worker runtime_configuration and API parity.

### Initial #199 default pin checkpoint

8be06ea4 on 1bed7f28. Pure tenant configuration, no backend calls. PDLC change review and Procurement invoice packs differ in declared types and event rules. Both previously accepted unresolved pins. Both now reject bad pins, accept a matching default digest across reconstructed bindings and reject HyDE enablement changes. Pre/post legacy bundle hashes match exactly (PDLC b4db5f42, Procurement 95349d45). Run python -m pytest -q tests/unit/test_tenant_catalog.py tests/unit/test_runtime_tenant_binding.py (36 passed), Ruff on changed Python files passed. No tenant-authored artifact rendering or live acceptance yet. Review for domain assumptions, compatibility, sensitive logging and incomplete binding. Next extend the digest to full typed overrides and prove rendered requests.

Fable default pin review requested changes. For a composed PDLC and Procurement tenant, follow registry composition order and record versions. Changing the extraction renderer version or limits must invalidate its pin. An unrepresentable RFC 8785 value must preserve legacy unpinned startup with no usable digest and fail closed when pinned. Never accept a stale digest or expose raw serialization errors.
Recheck c33ea8be. 56 tests passed across test_tenant_catalog.py, test_runtime_tenant_binding.py and intent classifier tests. PDLC and Procurement composed limits and renderer changes now rejected. Canonical number overflow preserved for legacy and rejected with a pin. Recheck the three default pin blockers only. Full integration remains pending.

[Fable default pin recheck](Fable-default-pin-recheck.md) approved c33ea8be for the default pin checkpoint only after [three initial blockers](Fable-default-pin.md). Repeated 56 tests and Ruff on c33ea8be successfully. Remaining follow-ups include composed success and order semantics, golden render and digest fixtures, isolated tenant config, backlog and API/worker checks. #199 remains in progress. #198 queued. Live and rollout gates open. No push or PR yet.

### Tenant overrides

PDLC memory worker must render tenant A's approved terminology only for A, preserve the output schema and render no guidance for defaults. B uses the same pack and revision label with distinct content. Reject wrong owner, altered text, absent pin and missing profile. Procurement has no extraction declaration in docs/examples/procurement/procurement_ops.pack.yaml. A synthetic extraction override for it must fail. Its shared retrieval guidance must remain usable. Test actual profiles and synthetic model transport only, without external calls.

Revision 48050bc0 on d322eb0f. 138 passed in 23.11s. Run python -m pytest -q tests/unit/test_{deployment,runtime_tenant_binding,tenant_catalog,pack_extraction,llm_intent_classifier,composed_reads,retrieval_timeout}.py --tb=short. Ruff passed. Unbound pins refused before opening storage. PDLC memory consumer scripted model recorded separate A/B/A and unchanged defaults. Procurement missing profile rejected. For both PDLC and Procurement, API lifespan with memory stores and mock transports invoked both optional steps once when enabled and zero when disabled even with an explicit HyDE request. Private file reload preserved digest and rejected tampering. No actual provider or Spanner proof. Trace events, fences, multi-pack conflict review, Workbench and live tests remain open.

[Fable guidance review](Fable-guidance.md) requested two changes. On cb09314e the same seven suites passed 140 tests in 24.58s. Added actual factory → stamped synthetic acceptance → consumer → scripted transport on A/B/A using memory storage, no cloud. Bound schema and renderer versions plus rendered wrapper to digest and enforce size after escaping. Explicit query HyDE now respects the disabled switch, including unpinned tenants. Default timeout remains 2 seconds.

[Fable guidance recheck](Fable-guidance-recheck.md) resolved both blockers for this increment only. Restart means reconstruction in-process and the accepted record reader is stubbed. Next prove A/B retrieval isolation and composed extraction routing, implement typed references, trace fallback and check revocation. Keep both tickets open.

### Retrieval and extraction observability
For PDLC (change approval) and Procurement (purchase approval) run alternating A/B/A bound API children with memory ports, intercepted intent and HyDE requests and shared revision labels. Only the current tenant's marker may reach each step. Disabled and fallback outcomes must never count as successful model coverage. Non-object response content and provider exception text must be absent from captured logs. Test extraction via stamped PDLC acceptance and scripted model. No tracked Finance or Payments pack YAML fixture found.

For both PDLC and Procurement, intercepted LiteLLM dispatches must record the step and bound digest independently of the result. A structured non-text passage and a boolean confidence must both fall back. Neither a mock model bypassing the adapter nor a disabled step should create a dispatch. A dispatch is an SDK attempt, never proof of live provider execution.

2026-12-16, working tree over c1964024. The new retrieval assertions initially failed for both packs because there were no dispatch records. After instrumenting the adapters, PDLC and Procurement each showed HyDE then intent with the current digest on A/B/A. Invalid text shape, boolean confidence and blank responses fell back. PDLC stamped worker extraction recorded one scoped dispatch per reconstructed binding. Memory stores, stubbed accepted records and intercepted LiteLLM, no provider or Spanner. 140 passed across test_runtime_tenant_binding, test_llm_intent_classifier, test_llm_client, test_pack_extraction and test_tenant_catalog. Ruff passed on changed Python files. Composed routing, broad regression and independent recheck remain open.

### Composed extraction
Stock Procurement declares no extraction profile and must reject overrides. For a positive shared-source check only, augment a temporary copy with FULFILLS_REQUEST for core observation.input. PDLC proposes Decision for the same event. Expect two distinct SDK requests, each with its own pack marker and no other marker, for tenants A/B/A. Reject references to the other pack's proposal or to a declared but unavailable type. Memory stores and intercepted SDK only.

Shared retrieval expects a single explicit meaning per normalized term across intent and HyDE. In the composed tenant, full-width APPROVAL for a PDLC Decision and whitespace-padded approval for a Procurement PurchaseRequest must conflict. Qualified change approval and purchase approval may coexist. Extraction terminology stays local even if retrieval omits it. Reject wrong pack owners, unknown targets and incompatible descriptions.

Working tree over c1964024. Override schema v2 replaces free-text terminology strings with typed pack, kind, target, term and description records. Existing overrides require review and repinning. No default digest format change. Both composed worker and PDLC-only controls passed on A/B/A. Retrieval rejected ambiguous normalized terms and accepted qualified terms. Wrong ownership, wrong kind and non-proposable extraction targets were denied. Eight focused suites passed 186 tests (previous seven plus test_llm_client). Broad pack regression expects unmodified packs to retain admission, projection and retrieval behavior without requiring prompt overrides. A new mandatory pin or altered default interpretation is a failure.

Broad regression tests/unit/test_*pack*.py passed 410, skipped 2 with 4 warnings. Covers core, PDLC, Procurement and synthetic test packs. PDLC incident cases are not independent Incident Operations coverage. No separate Sales, Incident Operations or Finance pack YAML verified here. No live acceptance claim.

### Revocation during model execution
For PDLC and Procurement memory retrieval, a failed authority check before HyDE must send zero requests. Revocation on HyDE return must prevent intent and successful coverage. For PDLC alone and composed with the temporary Procurement profile, denial before extraction must prevent dispatch. Denial after a model answer must prevent apply_plan and the second pack call. A simulated Spanner tenant row in draining state must still permit worker processing, deny API reads and deny both after epoch replacement. No live provider or Spanner operations.

2026-12-16 over fe9ce07e. Eight pre/post HyDE and extraction denial probes initially failed. Two further intent probes caught a validated result being logged before final authorization. Both PDLC and Procurement now deny retrieval before dispatch or discard results if the binding is revoked. Intent outcomes publish only after the final check. PDLC and composed extraction both stop before apply_plan on revocation, with no subsequent dispatch. Simulated TenantControl verified draining and epoch replacement. The worker uses processing authority and API reads require active state. Spanner graph mutations already use TenantFence.run in processing mode. The extra snapshots are not atomic with remote execution and cannot cancel an already dispatched request or individually check SDK retries. Historical retention, partial-write reconciliation and live verification remain open.

Ran tests/unit/test_{runtime_tenant_binding,tenant_store_binding,tenant_route_matrix,tenant_dispatch,tenant_responses,pack_extraction,llm_intent_classifier,retrieval_timeout,consumer,tenant_catalog,deployment}.py with 289 passes, 50 warnings. Ruff and diff checks passed. Mypy with --follow-imports=silent passed on the six modified source files.

### Private prompt history
For PDLC (change review) and Procurement (purchase request), prepare pinned defaults and two different shared intent revisions, reconstruct a prior revision from a fresh deployment and compare its exact manifest and bundle digests. No activation, credentials or mutable path input in the recovery interface. Expect denial on wrong tenant or database, model drift, altered archive, missing component and unsafe file modes. Ordinary unpinned deployments stay independent of archive availability. Restoring earlier extraction settings cannot undo graph writes.

2026-12-16 over 1070cb87. Local private-file recovery passed for both domains with pinned defaults and two revisions. PDLC extraction and intent changed, so the CLI flagged extraction replay review. Procurement intent alone changed and extraction stayed unchanged. Wrong tenant, database, model, missing file, symlink, changed contents and unsafe permissions were rejected. Fixed PDLC pack warnings corrupting the CLI JSON stream. 124 tests passed across deployment, deployment_verify, tenant_catalog, runtime_tenant_binding and tenant_store_binding. Ruff, focused mypy and diff checks passed.

Explicit pins now require a private .engram-prompts directory alongside the resolved file. Retain matching runtime packages separately. This is a local content-addressed store with no deletion workflow. Digest checks detect drift relative to the expected configuration. It does not grant authority to restore, sign a promotion, recover historical backlog across incompatible runtime versions or reverse graph effects. See [operator instructions](../deployment/customer-spanner.md#retain-and-check-pinned-prompts).

### Atomic extraction writes
A PDLC decision and DERIVED_FROM edge must commit together. For a composed event the temporary Procurement FULFILLS_REQUEST proposal must share the same transaction. A missing request, rejected response, later failed dispatch, or denied commit must leave no decision behind. Retry must preserve prior decisions and reviewed links. Exercise memory and a simulated Spanner transaction, including budget rejection before any mutation. This tests a single accepted event. Multi-event evaluation recovery remains separate.

2026-12-16 over 3a86fee5. The new atomic adapter checks failed initially on both missing methods. Commit-denial and mismatched-event tests also failed before the worker changes. The bound worker now verifies the delivery ID and stages all model results before a single event-level create-only commit. PDLC alone and composed with the temporary Procurement profile produced a Decision and DERIVED_FROM in memory. A rejected or unavailable second model response left no decision and no generated outcome. A separate combined adapter probe exercised FULFILLS_REQUEST alongside the PDLC result. Missing endpoints and budget refusal left zero mutations. The simulated Spanner callback tested a draining worker and rejected a new epoch on retry before accessing graph rows. Retry preserved a reviewed link and confirmed decision in memory.

Ran tests/unit/test_{atomic_extraction,runtime_tenant_binding,consumer,*pack*,*order*,tenant_store_binding,spanner_commits}.py with 585 passes and 12 skips. Additional tests/unit/test_{atomic_extraction,spanner_tenant_control,spanner_event_interpretation,authenticated_source_trust,pdlc_end_to_end}.py including the retry case passed 117 with 2 skips. Counts overlap. Ruff and focused mypy passed. No hosted operations. Event atomicity does not guarantee exactly-once model output after an ambiguous commit or quarantine prior events in a multi-event comparison. Keep interrupted comparisons ineligible and require reconciliation before replay.

[Fable static review](Fable-runtime-increment.md) requested changes at b70c84bf. Expect a damaged PDLC snapshot to disable only its tenant, permit checking a prior healthy snapshot, and preserve an unpinned Procurement tenant without accepting the denied credential. For no extraction overrides preserve legacy partial acceptance and skip invalid JSON. For overrides, reject the whole event. Missing authenticated ledger entries remain integrity failures per SpannerEventLog.get_accepted_records, which already fences before returning any record. A graph endpoint delayed by projection must use bounded retries.

Fable fixes on b70c84bf. Both new archive isolation and default rejection tests first failed. A damaged PDLC archive now denies only its tenant. Unpinned Procurement remained accessible and a credential collision was rejected. Check-only restore works from intact prior history. Strict atomic extraction now requires an extraction override and authority. Inherited extraction retains legacy answer handling. An event with an override uses one transaction for all matching packs. Missing graph endpoints raise a conflict, distinct from missing authenticated input. BaseConsumer pending recovery bounds ordinary failed deliveries by max_retries, then dead-letters them. SpannerEventLog already raises RuntimeFencedError on missing accepted input, so continuing without provenance would violate its contract.

The first non-empty Procurement response failed because target-only search omitted PurchaseOrder. Explicit pack guidance now searches both ends. A/B/A memory workers with intercepted LiteLLM now commit both the PDLC Decision with provenance and the Procurement FULFILLS_REQUEST after finding PurchaseOrder and PurchaseRequest. The supplemental profile remains synthetic. Ran tests/unit/test_{runtime_tenant_binding,atomic_extraction,deployment*,consumer,pack_extraction,spanner_event_interpretation,authenticated_source_trust}.py with 214 passes. Focused mypy and Ruff passed.

Fable recheck on 554b614d cleared the three original blockers. Its conditional concern about pack-qualified intent or HyDE is disallowed by StepGuidance.validate_scope. Verify both invalid constructions fail, and compare inherited PDLC prompts byte for byte for valid retrieval-only overrides. In every case malformed JSON is skipped and a valid Decision beside an invalid link survives.

The retrieval-only parity test passed before and after making the extraction-step predicate explicit. Both retrieval variants rejected a pack name, preserved identical inherited prompts and retained the valid Decision. 72 tests passed across test_atomic_extraction, test_pack_extraction and test_runtime_tenant_binding including composed Procurement routing. [Independent recheck](Fable-runtime-increment-recheck.md) was static and did not see this final assertion or predicate.

### #198 Workbench library and drafts
Stacked branch feature/198-prompt-workbench at 560963aa. Operator identity alone confers no tenant access. Exercise two same-pack bindings with distinct server grants, PDLC and Procurement independently. Expect the runtime renderer to show an extraction profile only for PDLC, shared retrieval for both, disabled state preserved, no SDK calls or live changes. Check stale edits after concurrent save or model drift, restoring history, resetting defaults, unauthorized access, malformed guidance and absence of credential values. SQLite local authoring only. A preview is not model coverage or permission to approve.

2026-12-16 local checkpoint over 560963aa. The new library tests initially failed for both packs. Ran tests/unit/test_{workbench_prompts,workbench,llm_intent_classifier,runtime_tenant_binding}.py with 117 passes. Targeted Ruff, mypy and npm run build:workbench passed. Workbench create_app requires explicit server prompt_grants. The dev launcher flag --fixture-prompts supplies synthetic demo-delivery and demo-purchasing metadata only. An operator token alone grants no prompt access. Version history is append-only in SQLite. The UI lists configuration, not verified runtime deployment. No approval or activation endpoint.

Directed UI check by implementer, Chrome via Playwright CLI on 127.0.0.1:5174 with fresh backend on port 8101. Default browser zoom. Synthetic local-operator working copies only, SQLite and preview renderers, no provider. Delivery 0 → 3 via save, reset and restore. Purchasing 0 → 2 via guidance and a PurchaseRequest term. Desktop 1280×720 and 1280×800, narrow 430×850. Evidence in temporary playwright-198 under /tmp/engram-s3-deps.obn8BH. The initial narrow confirmation was offscreen. Moved feedback next to the action and verified visibility. Incomplete terms retained input and now specify the field to complete. Verified keyboard Escape and Enter, tab-local recovery on reopen, preview focus, switching tenants and sign-out. Backend tests cover wrong operator, stale revision and model drift. Browser concurrency, screen readers and live model behavior untested.

Functionality and visual clarity passed for these library tasks. Keyboard and focus passed for the listed interactions only. AI helpfulness not exercised. No independent UI verdict yet. Next bind comparison evidence, quarantine interrupted runs and gate approval on explicit independent authority.

### #199 and #198 isolated comparisons
Use frozen synthetic samples with the same scripted provider answers for baseline, repeat baseline and candidate in separate stores. PDLC must create one Decision and its DERIVED_FROM edge from a design discussion. Procurement must project a Supplier and skip extraction because there is no profile. Both should retrieve the sample event, record the intent call, skip disabled HyDE, and render a different intent request only for the candidate. A missing expected entity, invalid intent answer or an enabled step without dispatch must be visible. Scripted results can never authorize approval. Failure or cancellation must make a run ineligible, retain evidence and prevent accidental replay.

Observed both expected graph and retrieval results in memory with scripted transport. 202 tests passed across prompt comparison, Workbench prompts, Workbench, runtime tenant binding, intent classifier, LLM client, pack extraction and atomic extraction, including stale evidence, failed checks and interrupted recovery. Frontend TypeScript and Vite passed (BSMbo98F). Directed local Chrome check on the same URLs as above, fresh synthetic SQLite state. Delivery and Purchasing draft 1 each changed intent alone. Each repeat agreed, both panels passed. Purchasing draft 2 invalidated its results, returning to Delivery retained its current report. Checked 430×850 stacked and 1280×800 side-by-side results, Tab from the focused report to ranked evidence. Functionality and clarity passed for these steps. Keyboard checks limited to that path. AI helpfulness untested. Temporary screenshots under playwright-comparison in the same evidence directory. No Spanner, hosted model, approval or promotion exercised.

### Binding generation checks
For both PDLC and Procurement, changing only the epoch should invalidate a previously loaded editor and any saved comparison. An unchanged configuration hash must not let an older tab save into a newer generation. A different tenant with the same pack must reject a replayed base even at revision zero.

At 4d8b763a broad pack, prompt and atomic extraction regression passed 424 with 2 skips and 4 warnings (core, PDLC, Procurement and synthetic packs). Both new epoch probes initially failed. Binding the editor base to tenant scope, epoch and configuration digest made both pass. All ten library and comparison tests passed including the PDLC stale comparison check. Older local draft bases now require revalidation. No runtime configuration digest format change.

### Independent review follow-up
Fable requested changes at 4d8b763a. In both domains a generated result with missing dispatch must explicitly identify the affected step. Browser probes should preserve unsaved edits across base change until an explicit recovery choice, and hide passing evidence during rerun and after failure while refreshing interrupted status.

53c8bbcd pack, prompt, Workbench prompt and atomic suite passed 426, skipped 2. Both missing-dispatch probes then failed before the fix. After the fix all seven comparison tests passed, including per-step failure codes and suppression of unverified call claims in PDLC and Procurement. Mypy and frontend build passed (Dmh_O2kO). Local Chrome against fresh SQLite fixture server on the above ports, node demo/frontend/tests/prompt-recovery.cjs with Playwright and local operator token. Real save and passing PDLC comparison, intercepted browser responses for drift, missing dispatch, delayed failure and subsequent interrupted state. All three recovery assertions passed. No model or Spanner. See Fable-workbench-4d8b763a.md for remaining usability and test limitations.

### Combined checkpoint f59d9cc0
Independent static recheck cleared B1–B3. See Fable-workbench-recheck-f59d9cc0.md for limits including sustained conflict and deterministic call order. At this SHA, 583 passed, 2 skipped and 4 warnings across tests/unit/test_*pack*.py, test_*prompt*.py, test_atomic_extraction.py, test_workbench_prompts.py, test_workbench.py, test_llm_client.py, test_llm_intent_classifier.py and test_runtime_tenant_binding.py. Local Spanner emulator unconfigured and Neo4j unreachable. Local Docker daemon unavailable. Core, PDLC, Procurement and synthetic packs only. Scripted comparison evidence remains ineligible for approval. Open work includes sandbox model execution, distinct approver and #197 handoff, live Spanner and staging API/worker digest verification. No activation or deployment.

### OpenAI-only sandbox checks
Use synthetic fixtures and separate memory graphs. The default remains scripted. With explicit OpenAI transport, PDLC expects extraction, HyDE and intent in each arm. Stock Procurement expects HyDE and intent only. Both must preserve tenant-specific request fingerprints and report real response metadata separately from simulated tests. Never grant approval from these runs. Reject an unexpected model before dispatch. Treat incomplete responses, wrong model, missing receipts, fallback or graph mismatches as failed checks. Record observed model differences even if expected facts fail.

### OpenAI memory evidence, 96ae93f7
Ran scripts/compare_openai_prompts.py --run-openai --output with fresh private output on the local machine. Real gpt-5.2-2025-12-11, engine sha256:bde53021e03e0ddd768feef6c70af471d2632bede1a9b0e2b993164fd65c5efd. All 15 calls had verified completions. The candidate changed only intent request fingerprints. All six retrieval checks matched. Stock Procurement skipped extraction and passed in all three arms. PDLC failed exact graph checks in all three arms. The model returned the decision statement with a final period (verified SHA-256 7deb27a7… vs 0c01d6f7…), changing its identity and DERIVED_FROM endpoint. It added APPLIES_TO to the projected design element. Keep the original expectations and failed exit. No approval. Focused suite 113 passed, 1 warning. No staging or Spanner.

The two controls per domain yielded identical graph and rank results but different HyDE response hashes. Report this variance separately from graph differences. Identical response content with distinct completion IDs must not count as variance. A missing or reordered receipt must fail. Preserve the original failure in evidence and add a separate candidate-only extraction guidance experiment, expecting exact statement and no inferred relationship. No grading rule changes.

### OpenAI extraction experiment, 581bd714
[First run](slice-3-openai-report.json) above is the original output. Its baseline_variance field excludes differences in raw model completions. [Second run](slice-3-openai-trial.json) with --extraction-trial on the same script adds output hash comparisons, receipt/request checks and a PDLC extraction-only candidate. Only the extraction request changed. Nine distinct OpenAI completions, three matching retrieval checks. The first control added punctuation and an extra APPLIES_TO, the second omitted the decision. The candidate preserved the exact statement and both DERIVED_FROM links but added APPLIES_TO. All three still failed the original graph expectations and the script exited 1. APPLIES_TO is a valid proposed edge per pdlc.pack.yaml, so this is a fixture mismatch, not proof of a schema violation. Raw extraction and HyDE outputs varied across controls. No causal improvement claim from one trial.

Seven transport tests passed before the second experiment. Added missing, mismatched and duplicated receipt probes. Combined 118 passed, one warning across test_*prompt*.py, test_workbench_prompts.py, test_llm_client.py, test_llm_intent_classifier.py, test_pack_extraction.py and test_atomic_extraction.py. Ruff and focused mypy passed. This is CLI-only opt-in OpenAI evidence on synthetic in-memory fixtures. The browser still uses scripted answers. No shared sandbox, approval, #197 handoff or staging proof.

### Workbench OpenAI opt-in
Before testing, expect scripted by default for every tenant. A second operator with the same draft access must be denied paid calls without an explicit server grant. Require the displayed call ceiling and dataset version. PDLC expects nine calls and Procurement six with HyDE enabled. Reject wrong ceilings before dispatch. If authority is revoked on the first response, stop before any further requests and quarantine the comparison. Simulated OpenAI results must never be presented as paid evidence. Confirm operator intent and show model, maximum calls, data sent and recovery actions.

PDLC and Procurement API grant probes failed before implementation. After implementation, 276 passed with one dependency warning (test_*prompt*.py and test_workbench*.py). Both paid routes denied an ungranted editor, stale ceiling and subsequent dispatch after revocation with simulated HTTP. Mypy passed on all five changed Workbench modules. TypeScript and Vite passed, DX4d6l8v. Local --fixture-prompts --openai-prompts, fresh SQLite database, 127.0.0.1 ports 8101 and 5174, Chrome via node demo/frontend/tests/prompt-openai.cjs --run-openai. Synthetic delivery showed nine-call maximum, Purchasing six. Cancellation sent no comparison. Confirmed Purchasing draft 1 with gpt-5.2-2025-12-11, six real calls matching the ceiling, two verified responses per arm, extraction skipped, all checks passed. Only intent requests changed. Repeated HyDE answers varied. No Graph Spanner or promotion. Screenshots oa-430.png and oa-1280.png under /tmp/engram-s3-deps.obn8BH. Functionality and clarity passed for tested path at 430×850 and 1280×850, status lacked punctuation after model. Native confirmation and named controls exercised via automated Chrome. Full keyboard and screen reader testing pending. Useful variance signal, insufficient evidence to infer guidance improved model quality.

### Paid replay
In both domains, retrying an identical confirmed POST after a completed comparison must not spend a second time. A caller deliberately rerunning on the latest comparison may start a fresh run. Invalidate stale operator confirmations inside the same SQLite write transaction as starting the run.

Replay probes initially failed, then passed for both domains. Build M8yXH6k3 passed. Independent review of b98de030 requested B1. Before fixes, simulate every response failing and only the first HyDE failing. Expect explicit unavailable comparison without output differences, accurate attempted and verified counts, and no claim of agreement. Separate graph differences from model response changes. No further paid calls needed.

B1 probes initially failed in both domains. Total PDLC provider failure interrupts at extraction, so the test checks the raised failure and one attempt. Total Procurement failure and partial HyDE failures in both return unavailable controls, no output difference labels and separate attempted and verified counts. 280 prompt and Workbench tests passed, Ruff and focused mypy passed. Build DbDHeRlh passed. Local Chrome prompt-openai.cjs without paid flag, synthetic Purchasing with intercepted partial response on local ports above. Cancellation sent zero requests, incomplete controls showed no agreement and correct counts. No further model spend. See Fable-workbench-openai-b98de030.md.

Focused independent recheck 88713ebe cleared B1. See Fable-workbench-openai-recheck-88713ebe.md. Positive comparability assertion added for both successful simulated runs.

### Dedicated Spanner prompt comparisons
Before tests, PDLC and Procurement controlled slot claims must pin the tested settings, guidance, tenant identity and epoch while retaining sandbox-only ownership, resource and service credentials. Logical tenant manifest and physical slot manifest are distinct for a tenant-scoped revision. Explicitly record both, bind logical identity to the lease run ID, and prove identical content. Reject stale engine revision or mismatched pack bundle before allocating. Cleanup must verify before returning evidence. These controlled tests are not live Spanner verification.

First three slot probes failed on the missing target argument. After binding the source fingerprint and slot guidance, 36 execution, OpenAI and comparison tests passed, one dependency warning. Before routing Workbench through configured execution, expect a previously loaded memory request to be rejected after switching to Spanner. Completed memory evidence must be stale. With explicit backend acknowledgement and no usable slot, quarantine the attempt, never fall back. Deny a slot that aliases the bound tenant database.

The backend-switch check initially failed. With explicit backend acknowledgement, all 38 controlled execution, prompt comparison and OpenAI tests passed, one dependency warning. The real Workbench API selected a simulated busy slot, interrupted the comparison and never returned memory results. Active resource alias rejected before claim. Workbench build BlUtVmmc, Ruff and focused mypy passed. No live Spanner pool used. Source settings used for extraction limits, model, intent and HyDE. Slot keeps sandbox storage, account and synthetic attribution. Source and slot revision ownership differ by design, with separate manifests and logical source fingerprint on the lease. Pending actual end-to-end Spanner evidence.

Static slot review cleared 48ced391 with coverage requests. For both domains, exercise compare through controlled SpannerExecution, memory store doubles and stamped sandbox acceptance, expect three unique verified leases and no report after failed cleanup. Exercise current-engine wrong bundle independent of stale engine. Control DDL and TenantControl both declare 128-character binding/run fields, sufficient for 104 characters. No live claims.

Controlled three-arm success and cleanup failure probes passed on both packs. Wrong-bundle rejection now uses the current engine. Only the five allowlisted LLM settings transfer to the dedicated binding. The UI displays sandbox manifest, bundle, epoch and cleanup. 48 focused execution, pool, comparison and OpenAI tests passed, one dependency warning. Ruff, focused mypy and Workbench build JijxUcrY passed. No live storage used.

### Approval and #197 handoff
Use an explicitly supplied current TenantCatalog for prompt approval. Require both Workbench access and the same bearer mapped to the operator's tenant admin principal. Default is no approvers. A different authorized principal must review the exact saved revision, base and sealed comparison. Only verified OpenAI runs on three clean Spanner slots with current bindings and passing graph checks can enter review. Recheck authority and current evidence at approval and handoff. Preserve immutable audit evidence without activation. Simulate positive evidence inside tests only. For PDLC and Procurement deny self, API-only credentials, missing/revoked admin, stale comparison, edits, repeated control graph disagreement, simulated or memory-only evidence, and handoff tampering. Preserve prior approval records after invalidation.

Browser probes with simulated reviewer responses must require explicit acknowledgment, disable actions on unsaved edits, reject failed verification without downloading, and download only the verified JSON. Recheck access after a comparison and on each action. Test rollback on mid-request revocation.
Reject a sealed comparison if any changed or removed scope lacks candidate dispatch evidence, even if arm totals match.

Both packs initially accepted synthetic evidence with the changed intent step missing. After comparing changed scopes against candidate dispatches, all 18 approval tests passed (one Starlette warning), including rollback after revocation. Chrome initially left review disabled on a reverted edit due to JSON key order. The retry passed after normalizing object keys, including acknowledgment, unsaved edit lockout, failed verification and exact JSON download. The browser used simulated reviewer responses and local fixture comparison only. Ruff and focused mypy passed. Workbench build WpALBjoO passed. Independent review and live Spanner evidence remain pending. The package digest provides consistency checking against the review service, not offline authentication.

Combined controlled probe for PDLC and Procurement runs the intercepted SDK with three leased store doubles. Expect simulated reports to remain ineligible. Use a detached synthetic copy to check the real report shape against the approval predicate without persisting or approving anything.

Four cases passed with `pytest tests/unit/test_workbench_execution.py -k three_prompt` (one dependency warning). Both packs exercised scripted and intercepted SDK paths, exact graph assertions, three lease identities and cleanup failure rejection. No live requests, leases or approvals.

Regression at 3b0b7d79 (before the two new intercepted SDK cases in ed05ef51) passed 814, skipped 2, with 4 warnings. Skips were the unconfigured Spanner emulator and unavailable localhost Neo4j in the toy pack tests. Reproduce with `pytest tests/unit/test_*pack*.py tests/unit/test_*prompt*.py tests/unit/test_workbench*.py tests/unit/test_atomic_extraction.py tests/unit/test_llm_{client,intent_classifier}.py tests/unit/test_runtime_tenant_binding.py -rs --tb=short` in zsh. This is selected regression coverage, with no staging proof.

[Independent static review](Fable-approval.md) cleared 3b0b7d79 for draft review with evidence gaps. Extend ed05ef51 through the actual HTTP comparison endpoint and sealed journal reload. Expect full attempt counts, matching candidate, denial without configured approvers, memory-only and failed cleanup rejection, and denial of handoff to a second admin.

37 passed in test_workbench_execution.py and test_prompt_approval.py (one dependency warning). Both domains reloaded the API-generated journal with expected SDK attempts. Only a detached synthetic copy passed the predicate. All denial checks above passed. Ruff clean. Cross-tenant admin and binding upgrade tests remain follow-ups.

At b15848b6, exercise both packs with the same reviewer token moved to a different tenant and a changed epoch first in the catalog alone, then in both the grant and catalog. Expect 403 on mismatched authority, 409 on superseded evidence, and preserved audit. A handoff containing a number outside the RFC 8785 safe integer range should return 422 without changing the saved package.

Browser follow-up must support keyboard submission, move focus to the approval status after refresh, and announce verified download initiation without claiming file save.

PDLC and Procurement rejected other-tenant admin and changed epoch as expected, preserving stored approval. Oversized integers raised IntegerDomainError on both packs before the fix. The API now canonicalizes incoming verification bodies before locking and responds 422. 28 tests passed across test_prompt_approval.py and test_workbench_prompts.py, one dependency warning. Ruff and focused mypy passed. Chrome initially lost focus after keyboard approval. With simulated responses Chrome now focuses the approval status, reports download initiation and checks verified contents. No screen reader or live approval used. Workbench build CkIRKyiU passed.

Delivery diagnostic only. The PDLC pack permits inferred APPLIES_TO links to DesignElement. Preserve v1, including its failures. Test a separate explicit-scope fixture requiring exact punctuation, decision provenance and the named APPLIES_TO edge. Omitted link or altered punctuation must fail even if retrieval succeeds. Keep Procurement unchanged and never select the probe for Workbench approval.

10 comparison tests passed including both domains and the three Delivery scripted probe cases. The unchanged v1 live mismatch remains open. [Static recheck](Fable-approval-recheck.md) approved 1715dd0b for draft only. Verify a catalog with both tenants present, a reviewer assigned only to B, and a Workbench grant for A. TenantCatalog.authenticate already rejects mismatched tenant_hint. Check failed verification focuses the error container after successful approval. The review handler clears notice and error before each request.

### Integration refresh from 1bed7f28 to be250e49

Upstream e25bb50d makes API search local-only regardless of legacy provider settings. For PDLC and Procurement, expect zero external retrieval calls with pinned revisions and both flag states. Audit skipped steps. Only the isolated synthetic comparison harness may exercise optional retrieval prompts. Preserve prompt isolation, revocation and invalid response probes there. Retain both legacy digest exclusions, tenant fence propagation and unbound pin rejection. Rerun provider policy, prompt, tenant and pack checks against this base. Earlier live evidence is historical.

Refreshed #199 runs 133 passing tests in test_runtime_tenant_binding, test_retrieval_provider_policy, test_tenant_catalog, test_llm_intent_classifier and test_llm_client. Fixed a stale embedding mock that lacked prepare(). Both packs report local-only skips under the API and retain separate synthetic sandbox authority and fallback probes. Ruff check and format passed for src and tests. Mypy passed for 197 source files with rfc8785 supplied on PYTHONPATH (the initial MYPYPATH invocation incorrectly included the dependency source under project strict checks). No live storage or model calls.

Pre-refresh 02c697ee selected regression passed 825, two unavailable backend skips (Neo4j and Spanner emulator), four warnings. Chrome verified failed verification error focus. On refreshed integration require the two server-defined synthetic datasets for provider calls. Reject a changed question before any attempt. Label intent and HyDE as sandbox-only. Retain zero retries and strict classifier failure handling.

### Refreshed Workbench verification

Base be250e49 with #199 e15ac33a. The Workbench uses SandboxRetrieval for synthetic queries. Only the built-in PDLC and Procurement suites may reach the paid comparison transport. Modified-question probes failed before that restriction on both packs. Chrome verified the sandbox-only labeling and simulated approval journey, including invalid transfer error focus. Build CdjDkDqN, Ruff and mypy (202 source files) passed. Run full tests/unit at this checkpoint, expecting default local search, non-regression across the built-ins and loaded examples, and explicit skips for missing backends. The historical OpenAI reports are not acceptance evidence for the refreshed revision.

### Combined verification at 036e88c0

Runtime draft #234 at eadced4a and stacked Workbench draft #235 at 036e88c0 include the legacy pin correction. The Workbench branch carries the same correction without rewriting the earlier branch. Run `pytest tests/unit -rs --tb=short` with the project environment, src and scripts on PYTHONPATH and external providers disabled. 3,700 passed, 15 skipped (13 Spanner emulator, 2 Neo4j), 239 warnings. The previous run at e5e931d3 passed 3,698 with the same skips. Coverage includes PDLC, procurement_ops, CRM, toy and composed pack scenarios. No dedicated Finance evidence. Hosted CI applies to #234 targeting integration, not the stacked #235 base.

[Spanner comparison evidence](slice-3-spanner-036e88c0.json) records synthetic inputs only, without credentials, database names or raw model completions. The registered single-slot Workbench sandbox reported ready before and after both sequences. No provisioning, recovery, tenant activation, promotion or staging access. The Spanner SDK separately reported a Cloud Monitoring metrics export error (HTTP 400, missing instance label). Do not infer monitoring delivery from storage success.

Reproduction requires the existing approved single-slot configuration, a sandbox principal and explicit paid-call authorization. Use configured_execution on that allowlist. For each fixture_prompts(openai=True) tenant, use fixture_suite(pack) and the synthetic-v1 intent edit from scripts/compare_openai_prompts.py. Pass execution to compare first with provider=None and then with OpenAISandbox, bounded to nine PDLC and six Procurement calls. The CLI alone runs in memory. Inspect each lease, completion ID digest, request digest, manifest, result and cleanup. Distinct epochs refer to successive leases of one resource.

| Domain and mode | Epochs | Evidence | Decision |
|---|---|---|---|
| PDLC scripted | 195–197 | Exact decision, design element, provenance and ranked event on all three arms | Control only |
| Procurement scripted | 198–200 | Exact supplier, provenance and ranked event on all three arms | Control only |
| PDLC OpenAI | 201–203 | Nine SDK completions. Expected event ranked first every time. Each arm missed the expected decision ID and its provenance, returning a different ID, its provenance and an extra APPLIES_TO edge. The two unchanged baseline graphs disagreed. | Fail. No causal inference about the intent edit |
| Procurement OpenAI | 204–206 | Six SDK completions for HyDE and intent. No extraction profile. HyDE text varied but the exact supplier, link and ranked event matched every time. | Passed comparison only. No approval issued |

The evidence audit checked 12 distinct run IDs and epochs, logical manifest equality for baseline and repeat and change for candidate, source fingerprint suffix, storage backend, verified cleanup, exact graph sets, ranked event, expected step order, model, 15 unique completion receipts and request hash matches. Every arm cleaned up. This direct comparison does not create an approval journal entry. Existing historical memory runs do not substitute for this evidence. Staging API and worker pin verification and #197 promotion remain external. Delivery needs a reviewed extraction fixture or model improvement and fresh evidence without relaxing the existing checks.
No override golden parity: compare UTF-8 digest of both retrieval renderers and each enabled extraction profile, including zero-profile cases, for all shipped built-ins and examples plus composed PDLC and Procurement.

[Golden digests](slice-3-default-parity.json) matched byte for byte across fresh git archives of be250e49 and 036e88c0 using the same settings. Configurations were core, user, memory, PDLC, procurement_ops, Workbench CRM, incident_ops syntax example and PDLC plus Procurement. Inputs were `What changed in résumé 42?` for intent and HyDE, and `Decision: Retry failed refunds.` with no known items for extraction. The original intent envelope came from the base classifier. Only PDLC in standalone and composed configurations had an extraction profile. This establishes unchanged default prompt rendering for these cases, not model determinism.

[Runtime CI run 49747315135](https://github.com/arunmenon/Engram/actions/runs/49747315135) passed lint, unit and integration jobs at eadced4a. The stacked branch did not trigger this workflow. No staging claim.

### Combined review remediation

[Combined review](Fable-combined-036e88c0.md) requests three Workbench fixes. Before editing, reproduce loss of recovery when a saved extraction scope disappears. Inject a removed profile into a stale snapshot in Chrome, remove it and save through the real API, preserving valid steps. For both packs verify that HyDE without an embedding service reports unapplied output, retains honest request counts and cannot qualify a changed HyDE step. For PDLC reject malformed output and disallowed links, retain baseline and candidate evidence and verify cleanup, without handling authority or storage errors as content failures. Procurement has no extraction profile and should still report a skip. Keep strict all-arm approval until a separate decision changes it.

On both packs the absent-embedder probe initially reported expanded. It now reports not_applied_no_embedding, and changed HyDE scopes cannot pass coverage from dispatch alone. A separate injected embedder saw distinct inputs for two hypothetical passages per domain. PDLC invalid JSON, rejected link and candidate provider failure originally interrupted all three comparisons. Candidate failure now retains both passing controls, outcome reason and attempt counts, with retrieval omitted. Authority, cleanup and storage failures still interrupt. The 52 focused cases and two additional embedding probes passed. Chrome initially lacked a way to remove the retired scope, then verified keyboard removal and preservation of the valid intent guidance through a real save and reload. Build x6YYj1p5 and mypy passed.

Before the next controlled probe use a new PDLC extraction edit and a separate release event to exercise atomic writes on the dedicated slot. Expect one successful candidate atomic call, unchanged decision and provenance, explicit release and provenance, separate leases and verified cleanup. Report any distractor retrieval as a difference, never change v1 scoring. No additional paid calls or activation.

At 1676754f the scripted PDLC trial committed one node and one edge atomically on Spanner. Epochs 207–209 verified cleanup and the slot returned ready. All arms preserved the decision and DERIVED_FROM link but added FOLLOWS and retrieved the unrelated release second. All three failed strict checks, as recorded in [the diagnostic](slice-3-atomic-1676754f.json). No approval.

Next test both PDLC and Procurement with the Spanner ledger double. Accept under r1, permit an epoch advance retaining r1 and reject interpretation under r2 even when ownership is current.

Both packs accepted the epoch-only restart and fenced the re-pinned read. All 30 interpretation tests passed on the ledger double.

Before worker composition, lease the registered ready sandbox sequentially for synthetic PDLC and Procurement. Expect matching pins, successful processing authority and a PDLC profile only. After release the prior check must fail. No subscriptions consumed or provider requests.

At 3eb5f4e8 the real _build_consumer("pack_extraction") used the leased binding and the registry processing check. PDLC epoch 210 had one profile and Procurement epoch 211 had zero. Both matched their slot revision and manifest, passed during ownership and raised RuntimeFencedError after cleanup. Final state ready. This covers construction and authority only. No subscription loop or model call ran.

[Independent recheck](Fable-combined-3eb5f4e8.md) cleared B1–B3. Remaining work includes accessibility and failure guidance, stacked CI coverage and live acceptance. Unit suite at 1676754f passed 3707 with 15 skipped. At 3eb5f4e8 Ruff, formatting, mypy (202 files), Workbench build and Chrome removal/save/reload passed. PR #234 still has three passing checks. Stacked #235 is outside the workflow base filter.

Before changing retired-step recovery, require Enter to return focus to the selected prompt step and announce the removed scope in a persistent status region. Check at narrow width and ensure the saved valid edit survives reload.

Chrome initially failed the selected-step focus assertion. After the change, focus, status text and retained guidance passed at 640 CSS pixels and the build produced CAxxiLCY. No screen reader was used.

Before the next dedicated slot check, construct two synthetic tenant bindings per pack with the same revision label and different guidance. Require distinct manifest digests, the correct guidance per worker, rejection of the prior worker during the next lease and rejection after release. This exercises rebinding on a shared sandbox, without production access or model calls.

At 7a911081 PDLC epochs 212–213 and Procurement 214–215 used two synthetic sources per pack on dedicated Spanner. Identical revision labels with different intent guidance produced distinct digests. Each pack extraction worker carried the correct marker, passed authority during its own lease and failed after release. During each second lease, the first worker remained open and was denied. Final state ready. This verifies the shared slot boundary, without proving concurrent deployments or model behavior. Expanded Chrome recovery to both tenants and verified both at 640 CSS pixels.

Before the next edit, inject a blank example in the retained intent step. After removal, saving must move focus to the example validation error. Correct the example and verify a successful save.

[Focus review](Fable-focus-7a911081.md) identified stale removal feedback taking priority over validation. Chrome reproduced this failure, then passed focus on removal and failed save, correction, save and reload in PDLC and Procurement at 640 CSS pixels. Build D8Ma7ECU passed.

[Focus recheck](Fable-focus-b56488f0.md) cleared the finding. Screen reader behavior remains unverified. Full unit suite at 3eb5f4e8 passed 3709 with 15 skipped and 239 warnings in 290.67s. Changes since then through b56488f0 affect only frontend and review records. Delivery exact graph failures and #197 staging remain open.

Before offline replay, preserve Delivery v1. Expect the original statement alone to pass, an added scope link alone to add one unexpected link, a final period alone to change the decision and provenance IDs, and the two wording variants with scope links to reproduce the exact recorded Spanner graph differences. Require successful event retrieval throughout. No paid calls, new fixture allowlisting or change to approval rules.

15 comparison tests passed. Both observed IDs reproduce exactly via SHA-256 of the synthetic statement. Baseline 405d42a5 corresponds to replacing “with” by “using” and appending a period. Repeat and candidate 7deb27a7 correspond to appending only a period. Identity changed the provenance endpoint. APPLIES_TO independently failed the exact check. All three extraction request digests were identical. These are matching synthetic reconstructions, not captured raw provider text.

Before UI changes replay the sanitized Spanner reports in Chrome as simulations. For Delivery expect a specific explanation of differing decision IDs, extra scope link and matched retrieval. For Procurement expect no such warning. Preserve every original difference and the failed gate.

Chrome initially failed on the missing explanation. Build Dqx-K4B1 and Chrome replay passed. All three Delivery arms displayed ID guidance, extra scope guidance, the unexpected raw link and successful retrieval. Procurement showed no decision warning. This is a simulated display check using saved results. The original failed provider trial remains failed.

Before diagnostic recheck, simulate an expected APPLIES_TO relationship under the old decision ID in the repeat arm. Retain the unexpected raw link while suppressing misleading scope guidance for that arm only. Check all graph differences and status labels in both packs.

[Diagnostic review](Fable-diagnostic-bc02ad68.md) identified misleading scope guidance for a changed decision ID. The extended Chrome test reproduced three warnings instead of two. It passed after checking for a missing relationship to the same target. Both packs passed simulated replay and build Dt9P4lVQ passed.

[Scope recheck](Fable-diagnostic-bb61294e.md) cleared the warning. A further fresh Chrome run scoped each missing and unexpected graph record to its own result card. Both domains passed.

### Integration compatibility with 3b430975

The integration branch added curated task retrieval via #192. Applied the binary diff be250e49..bc02ad68 to a detached 3b430975 checkout without merging, producing tree dde696120da1481aaaa21b8adf905b6e1b502189. Ruff and mypy (203 files) passed. Compared default intent, HyDE and applicable extraction prompt hashes against the clean 3b430975 archive using the eight pack configurations from the parity record. All matched. Later scope edits affect only frontend and review files. This local check leaves the PR bases unchanged.

The isolated combined unit suite on tree dde69612 passed 3,765 tests with 15 skipped and 252 warnings in 282.06 seconds. The tree hash was unchanged after execution. This does not establish GitHub CI on the stacked PR.

Before dedicated startup validation at fe4299e0, expect two matching startup records per lease for PDLC and Procurement, both wrong-pin attempts refused before emitting a record, API read and worker processing checks successful. Use real composition, intercept the consumer loop before subscription, disable provider keys, and leave the single registered sandbox ready. No staging claim.

[Dedicated startup evidence](slice-3-startup-fe4299e0.json) at fe4299e0 matched manifest, bundle and epoch for the API child and pack extraction worker on PDLC 216 and Procurement 217. Both entrypoints rejected wrong pins before emitting the event for each lease. The API child ran lifespan and tenant read authority. The worker ran run_worker through composition with the consumer loop replaced by a processing authority and digest check. The log observer forwarded to the normal logger. No listener, subscription, model request, activation or staging deployment. The slot returned ready after each lease.

[Runtime CI 49752540378](https://github.com/arunmenon/Engram/actions/runs/49752540378) passed lint, integration and unit jobs at 493cc152. The combined Workbench unit run at fe4299e0 passed 3,716 tests with 239 warnings and 15 skips (13 emulator, two local Neo4j). #235 remains outside the workflow base filter. This branch run excludes curated tasks added upstream, so its count differs from the integration compatibility run.

### Separate synthetic guidance experiment at d975e637

Before execution, preserve the failed unmodified Delivery comparison and the exact v1 suite. Test a distinct configured revision asking for verbatim decision wording and explicitly stated relationships, with a candidate adding a general direct-evidence instruction. No examples, expected identifiers, answers or fixture-specific terms in either revision. Expect two identical extraction requests followed by one changed request. Require strict graph, link and ranking checks for all three arms, verified cleanup on distinct leases, nine matching OpenAI receipts maximum and no retry. Record any failure without retuning. First run scripted Delivery and unchanged Procurement controls. This diagnostic cannot establish default behavior, authorize a handoff or prove staging.

[Guidance trial](slice-3-guidance-d975e637.json) epochs 218–223 passed all scripted controls. Epochs 224–226 each retrieved the expected event but missed Decision and DERIVED_FROM with no unexpected facts. All nine SDK receipts were unique and matched requests. Graphs agreed. HyDE varied without embedding coverage. Cleanup verified and slot ready. No approval. The earlier “applied” reason is ambiguous about empty results. Do not infer raw output from token counts. No further paid attempts.

For reproduction use the same model and suite as 036e88c0. Configure PDLC extraction verbatim-v1 with “Copy each decision statement verbatim from the source, preserving wording and punctuation. Do not add punctuation. Propose relationships only when explicitly stated in the source text. Document location alone does not establish a relationship.” Append “ Use a direct quotation from the source as evidence for each decision.” for verbatim-v2. Do not treat either as an approved configuration.

Before UI work simulate a generated no_proposals outcome in the candidate. Show an explicit empty result and preserve the graph failure. Procurement no_profile should stay a skip.

Chrome initially missed the no_proposals explanation. Build BTcD2WZ6 passed and Chrome verified the injected reason in the Delivery candidate and its absence on Procurement. Raw failed comparisons remain unchanged.

[Empty-result review](Fable-empty-6f8e0c9e.md) cleared b364095b runtime and 6f8e0c9e Workbench. The 81-test run covers the runtime changes and Chrome covers the Workbench change. The planner records rejection reasons for invalid proposals, duplicates and limit violations. No in-repository extraction consumer was found that requires the old applied reason. The historical OpenAI run preceded the telemetry change. The browser test injects the new reason and checks the failure count. No new live model claim.

[CI at b364095b](https://github.com/arunmenon/Engram/actions/runs/49754808441) passed lint, integration and unit jobs. Workbench 6f8e0c9e passed 3,718 local unit tests with 15 skips and 239 warnings in 289.01 seconds. The stacked PR still has no independent CI run.

### Paused checkpoint · #198 / PR #235 · 16 December 2026

Parts 1 and 2 are implemented. Scripted comparisons disclose their limits. Teach Engram
uses two built-in examples and saves through the tenant draft action. Check shows
illustrations only. Custom outcomes remain unknown. Advanced retains the detailed
editor. This checkpoint includes the previously local extraction guidance renderer
and preview changes.

Local evidence: 134 Python tests passed with one deprecation warning. Six Chrome
scenarios passed, including recovery and tenant switching. The Workbench build
passed. Provider confirmation was exercised with the provider blocked. No paid
calls, live comparison, promotion, deployment or merge occurred in this checkpoint.

Pending when work resumes:

- Fable independent UX review, unassisted first-time operator test and resulting fixes.
- Check CI for this checkpoint and complete combined sandbox and staging verification.
- Coordinate renderer v2 with #199, independently review the guidance change and
  revalidate custom revision pins. Investigate the earlier PDLC comparison missing
  Decision and DERIVED_FROM. The illustrative results do not resolve that failure.
- Part 3 (actual before/after extraction) is paused. Scoring is undecided. Agree on
  the synthetic examples, call count and spending limit before any paid run. Obtain
  explicit product owner approval first. Keep tenant messages out of scope.
- Approval and promotion through #197 remain pending. No merge without owner approval.

### PR #237 bug review — expectations before testing

- Delivery memory worker and Redis subscription double: a fresh failed delivery
  must retry without restart. A later valid answer must be acknowledged. Repeated
  failures must reach the dead-letter queue, never disappear or double-process
  successful siblings. Deferred batches and fenced consumers must stay protected.
- Delivery and Procurement use different identities (decisions versus suppliers).
  Both must reject review by a prior contributor after another author appends.
  A third administrator remains eligible with complete evidence. Test with synthetic
  SQLite evidence only. The Delivery approval-only preset must not be certified by
  the ambiguous v1 refund dataset. Procurement has no such decision rule.
- Guided Delivery must preserve a pending rule and a concurrent saved edit together.
  Existing instructions cannot inherit the preset illustration. Purchasing must
  never show Delivery text. Test the local fixture UI, including failed saves.
- No live model calls. Hosted two-pack Spanner checks and staged acceptance remain
  open. Ask reviewers to flag assumptions specific to one domain.

PR #237 local results — 144 focused tests passed (consumer, pack extraction,
approval, Workbench prompts, comparison and provider adapter). Seven browser
checks passed including concurrent recovery, guided editing, synthetic approval,
both pack replays, interruption, scope upgrade and cancellation with zero requests.
Workbench build, Ruff, mypy and offline lock validation passed. The v1 guard
covers the known preset wording only. Compatible reviewed examples are still
needed. The previous live Delivery Decision/DERIVED_FROM miss is unverified.
Independent re-review, first-time usability, hosted Spanner and staging remain open.

### #237 follow-up expectations

SQLite with synthetic receipts, Delivery and Procurement. After reset and an
unrelated new draft the former author may review. Restoring combined guidance
must still exclude its original contributors. Delivery v1 cannot distinguish
approved decisions from proposals, so block certification of custom extraction
regardless of wording. Intent-only and Procurement checks should remain available.
Memory worker, both packs. Fail the first document read and recover on the
same worker. Delivery must extract a Decision and Procurement must acknowledge
its supplier event with no extraction call (no profile). Neither may strand
a delivery, duplicate generation or dead-letter it.

Observed locally against 03076ef8 plus follow-up changes. The paraphrase and
both reset tests failed before the fix. All 152 focused tests and six browser
checks passed after changes. Repeated all 34 SQLite approval tests after retaining
identical candidate protection across rebindings. Both packs passed reset and
restore. Memory worker retried both reads, generating once for Delivery and
zero times for Procurement with empty pending and dead-letter queues.
Delivery v1 blocks live comparison and approval for custom extraction until
compatible examples are reviewed. Scripted diagnostics remain available.
Hosted acceptance and staging remain open.
