# Fable review of 86836a24

Reported cost USD 1.756088.

**Verdict: REVISE.** The gate itself is sound, but there are two real defects on the local embedding path, one budget defect that makes results nondeterministic, and the retry bound is not proven.

I reviewed the attached diff only; this session has no file or shell tools, so I could not open the surrounding code at 86836a24. Items I could not confirm from the diff are marked "verify".

## Findings

**1. HIGH: builtin `PermissionError` used as the typed fence in `_embed_query`**
- **Scenario:** the API runs in a container with a read-only or wrongly-owned Hugging Face cache. `SentenceTransformer(..., local_files_only=True)` raises builtin `PermissionError` (an `OSError`) on a lock or cache file. Before this change the query degraded to no embedding; now the whole query fails, and the response likely presents as an authorization failure.
- **Also:** litellm's provider 403 is `PermissionDeniedError`, not builtin `PermissionError`, so the clause in `generate_text` catches nothing it is meant to.
- **Smallest correction:** re-raise only `RuntimeFencedError` (or a dedicated denial type in `ports/errors.py`) in `_embed_query`, `generate_text`, `classify` and the HyDE block; drop builtin `PermissionError`.

**2. HIGH: `local_files_only=True` fails silently, lazily, and on every query**
- **Scenario:** an existing deployment that relied on first-use download is upgraded with no model in the image. Startup still logs `embedding_service_initialized`. Each query then attempts the load, fails, logs `query_embedding_failed`, and continues with no vector relevance; `_model` stays `None`, so the load cost repeats per request. An older sentence-transformers that rejects the kwarg gives the same silent result via `TypeError`.
- **Why the evidence misses it:** the hosted zero-diff run would not catch this if its image had the model cached.
- **Smallest correction:** call `_ensure_model()` once in lifespan; on failure set `embedding_service = None` with one explicit error log, or fail readiness. Add a note on pre-baking the model, and one test asserting the app wiring passes `local_files_only=True`.

**3. MEDIUM: the provider deadline includes local embedding time**
- **Scenario:** `deadline` is set before HyDE, and `_embed_query` runs between HyDE and intent. A cold model load or slow CPU embed uses up the 2000 ms, so intent returns `budget_exhausted` and falls back to rule-based intents. The same query then yields different intents, seeds and ordering depending on warm-up.
- **Smallest correction:** charge only provider time to the budget (accumulate elapsed time around each `wait_for`), or authorize and run intent classification before `_embed_query`.

**4. MEDIUM: zero retries is not proven for HyDE**
- **Scenario:** `max_retries=0` is passed to the client constructor, but `generate_text` calls litellm completion directly and the diff does not show that value reaching the call. If it does not, SDK-level retries still happen inside one `wait_for`, so `max_calls` undercounts wire calls. The spies replace the client wholesale, so no test would see this.
- **Smallest correction:** pass `num_retries=0` / `max_retries=0` explicitly in the `generate_text` completion call, as was done for intent. Add a test that patches `litellm.acompletion` and asserts those kwargs for both operations.

**5. MEDIUM: default-deny silently removes existing behaviour**
- **Scenario A:** a deployment with HyDE or the LLM intent classifier enabled today upgrades. `operations=()` turns both off with only an info-level `disabled` line. Your hosted zero-diff run shows local-only parity, not parity for these deployments.
- **Scenario B:** an unbound (no `tenant_binding`) deployment sets `operations=["hyde"]`. `provider_tenant` is `None`, so it is disabled forever with no signal.
- **Smallest correction:** at startup, log a warning when an LLM client or classifier is configured but its operation is not in the policy, and when operations are set without a tenant binding. Add a release note; if unbound use is meant to be unsupported, say so.

**6. MEDIUM (verify): only `get_subgraph` is shown as gated**
- **Scenario:** `get_context`, `ArtifactRetriever`, or any other use of `_llm_client` / `_intent_classifier` (rerank, summarise, the classifier's own callers) sends text with no `authorize` call. Likewise, any route that reads `app.state.retrieval` directly skips the new role check in `get_retrieval`.
- **Smallest correction:** grep both attributes and `app.state.retrieval`; move `authorize` into a single engine helper that every provider call goes through. Add a spy test on `/v1/context` and artifacts asserting zero calls when denied.

**7. MEDIUM (verify): the new `api` role check may break existing callers**
- **Scenario:** a principal with only an admin or read-style role that could call lineage or context before now gets 403.
- **Smallest correction:** confirm the role matrix for every route depending on `get_retrieval`; add one test per route for the roles that worked before.

**8. LOW: diagnostics are inaccurate or lossy**
- Intent never records `success`: it stays `allowed`, and it also stays `allowed` when `LLMIntentClassifier` fails or times out internally and falls back locally. Set `success` after the await, and have the classifier signal fallback.
- An over-length query is reported as `budget_exhausted`; give it its own status, e.g. `query_too_long`.
- `generate_text_failed` and `llm_intent_error` now drop all error information. Keep `error_type=type(exc).__name__`, which is safe.
- `retrieval_provider_decision` logs at info twice per query even when local-only; use debug for `disabled`.
- `provider_decisions: dict[str, str]` is untyped; a `Literal` value type would make the contract checkable.

**9. LOW: fingerprint edge**
- `policy["query"].pop(...)` raises `KeyError` if a legacy bundle has no `query` key. Use `policy.get("query", {}).pop("provider_policy", None)`.

## Do the tests prove the normal path?

Partly. They prove routing, exact outbound text, call counts, the 403 for the wrong tenant, cancellation and the deadline. They do not prove:
- that the HyDE expansion is actually used for the embedding, or that classifier intents reach `meta.inferred_intents` (the graph mock returns no seeds, and the classifier returns string keys);
- `provider_decisions` values on the success, disabled and over-length paths;
- the `provider_tenant=None` case with operations enabled;
- the lifespan wiring (policy, tenant, `local_files_only`, retries);
- the fence propagating end-to-end to a typed HTTP response;
- any entry point other than `/query/subgraph`.

Additive `QueryMeta.provider_decisions` with a default is within the freeze rules, and the binding-digest preservation for local-only is correct and tested.
