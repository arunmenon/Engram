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
| #199 runtime | 2,3,6 | Contract | In progress | Default parity, tenant isolation across restart, rejection before serving, call traces |
| #198 operator experience | 5 | Resolver | Queued | Browser and API journeys, audit and stale approval denial |
| Sandbox and combined verification | 2,3,5,6 | #177 coordination | Queued | Separate graph states, actual worker and retrieval evidence, full regression |
| Staging verification | 2,3,6 | #197 authorized promotion | Pending external verification | Digest matching on both processes, mismatch refused |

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

[Fable recheck](Fable-recheck.md) approved the design for runtime work. The Slice 3 goal is active. Runtime checkpoint fe9ce07e covers dispatch auditing, composed extraction and typed glossary checks. #198 remains queued. Live provider, Spanner and staging evidence remain open.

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

### Integration refresh from 1bed7f28 to be250e49

Upstream e25bb50d makes API search local-only regardless of legacy provider settings. For PDLC and Procurement, expect zero external retrieval calls with pinned revisions and both flag states. Audit skipped steps. Only the isolated synthetic comparison harness may exercise optional retrieval prompts. Preserve prompt isolation, revocation and invalid response probes there. Retain both legacy digest exclusions, tenant fence propagation and unbound pin rejection. Rerun provider policy, prompt, tenant and pack checks against this base. Earlier live evidence is historical.

Refreshed #199 runs 133 passing tests in test_runtime_tenant_binding, test_retrieval_provider_policy, test_tenant_catalog, test_llm_intent_classifier and test_llm_client. Fixed a stale embedding mock that lacked prepare(). Both packs report local-only skips under the API and retain separate synthetic sandbox authority and fallback probes. Ruff check and format passed for src and tests. Mypy passed for 197 source files with rfc8785 supplied on PYTHONPATH (the initial MYPYPATH invocation incorrectly included the dependency source under project strict checks). No live storage or model calls.
