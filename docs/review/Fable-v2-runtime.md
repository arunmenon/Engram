## #199 integration recheck, be250e49..e15ac33a (static, supplied text only)

**Verdict:** I found no regression in local-only retrieval, isolation or fencing. There is one concrete legacy-pin defect to fix before merge, and one dependency item to confirm because it would block if missing.

### Fix before merge

**1. Legacy bindings can pick up an ambient prompt pin** (`src/context_graph/tenancy.py`, `TenantBinding.settings()`)
- **Cause:** upstream's `setdefault` stops `BaseSettings` from filling a missing `provider_policy` from the environment. This change adds a second late field, `llm.prompt_manifest_digest`, without the same guard.
- **Trigger:** a snapshot predates the field and `CG_LLM_PROMPT_MANIFEST_DIGEST` is set.
- **Effect:** `settings()` returns the ambient pin, while `__post_init__` reads the raw JSON and treats the binding as unpinned. The frozen settings then disagree with the binding, and rebinding from them can fail with "Unresolved tenant prompt manifest".
- **Severity:** low. I see no provider call or cross-tenant exposure, and the engine uses the binding's digest rather than this setting. It does break the frozen-settings guarantee that upstream's guard protects.
- **Fix:** `snapshot.setdefault("llm", {}).setdefault("prompt_manifest_digest", None)`
- **Test:** extend `test_local_only_preserves_existing_tenant_binding` to remove the key, set the variable, and assert that the setting is `None` and `bundle_digest` is unchanged.

### Confirm before merge

**2. `rfc8785` must be a declared runtime dependency.** `tenancy.py` imports it unconditionally, but no `pyproject` or lockfile change appears in the supplied diff, and your mypy run needed it on `PYTHONPATH`. If it is undeclared, a clean install fails on import, which is a blocker.

### Conflict resolutions that hold

| Area | Finding |
|---|---|
| Local-only API | The base `_prepare_query` has no provider call path. Legacy flags only produce `disabled` statuses. |
| Legacy digests | Both exclusions remain and are independent: empty `provider_policy` and absent prompt pin. |
| Pins | Mismatched pins, and revisions without a pin, are rejected. The API rejects unbound pins before opening stores. |
| Isolation | Revisions are tenant-checked and included in the digest. The sandbox test runs a/b/a with no marker crossover. |
| Fencing | Fence and tenant errors propagate. Missing sandbox authority denies. Successful sandbox responses are rechecked before use. |
| Traces | API steps always report `skipped/local_only`, a reason the sandbox never uses. |

### Non-blocking

- **HyDE failures:** a timeout or other exception skips the second authority check, so a `fallback` outcome can be published after revocation. No response is used. The intent path does recheck after an outer timeout.
- **Strict classifier mode:** with `report_failure=True`, a bad response emits two outcomes. In the sandbox, a non-timeout failure drops the deferred outcomes altogether.
- **Trace origin:** sandbox and API rows are distinguished only by reason and outcome. An explicit `origin` field would prevent sandbox dispatches from being read as live API calls.

### Coverage gaps

- **Worker changes:** the worker, `prompt_revision` and `intent_prompt` sources are not in the supplied text. Worker pin rejection and commit fencing therefore rest on the tests, not my review.
- **API revocation:** the supplied revocation tests cover the sandbox and worker. None revokes a tenant during API search for either pack.
- **Combined flags:** the two-pack API test toggles `intent.use_llm` and `hyde.enabled`, but not `provider_policy.operations`. Those are tested separately without packs. The code makes a regression unlikely.

### Domain assumptions

- **PDLC:** decision extraction is the live use of prompt guidance. Its intent and HyDE guidance has no effect on API search.
- **Procurement:** the shipped pack has no extraction profile, so extraction guidance for it should be rejected. The composed worker test adds a synthetic profile and is not evidence of shipped supplier extraction.
- **Repinning:** engine revision and the now-inert intent and HyDE settings are part of the prompt manifest. Changing any of them requires a new pin, even when search behaviour is identical.
- **Synthetic questions:** `SandboxRetrieval` limits itself to synthetic input only by docstring. The harness must enforce that.

### External gates

These are not code blockers:
- Live storage fencing and revocation.
- Real provider behaviour, for extraction and the sandbox only.
- Pack evaluation, since the retrieval tests set `serve_unevaluated=True`.
- Fresh live evidence at this base, since earlier runs are historical.

The 133 passing tests are your reported result. I did not run them.

## Implementation follow-up

Before remediation, verify that tenant snapshots predating prompt pins ignore an ambient CG_LLM_PROMPT_MANIFEST_DIGEST and preserve both binding and prompt digests in PDLC and Procurement. The required rfc8785 dependency is declared in pyproject.toml and uv.lock at e15ac33a.

Both packs reproduced the inherited environment pin. With the missing pin explicitly defaulted to None, all 107 tests in test_retrieval_provider_policy, test_runtime_tenant_binding, test_tenant_catalog and test_deployment passed. Ruff check and format passed.
