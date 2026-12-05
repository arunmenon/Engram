# R07 final independent review

**Verdict: ACCEPT.** No blockers in 434d0501. I read the source and test but ran nothing, so the 251 passed / 223 skipped and the hosted Spanner results are yours, not re-verified by me.

## The corrective diff

- **Legacy tenants stay local-only.** `TenantBinding.settings()` (`tenancy.py:163-169`) now writes `provider_policy = {"operations": []}` into the snapshot before validation when the key is absent. Because the binding's own value now outranks the environment, `CG_QUERY_PROVIDER_POLICY` can no longer supply `operations`.
- **The legacy digest is preserved.** The digest is still computed from the raw JSON, and an empty-operations policy is dropped from it (`tenancy.py:108-109`), so a legacy binding and a current local-only binding hash the same.
- **An explicit permitted binding still works.** When `provider_policy` is present, `setdefault` does nothing and the binding's value is used. The test shows this indirectly: `enabled.bundle_digest != current.bundle_digest` can only hold if the resolved operations are non-empty.
- **The regression test exercises the failure.** It sets the environment variable to `{"operations":["intent"]}` against a snapshot with the key removed and asserts `operations == ()`.

## Resulting R07 contract

I re-read `engine.py:156-255` this pass; the embedding-load and retry items are carried from my 23ce5641 review and are untouched by this diff.

| Area | Contract |
|---|---|
| HyDE | Query text leaves only when `use_hyde` is set, a tenant is bound, `"hyde"` is in the tenant's operations, the query fits `max_query_chars`, and call and time budget remain. |
| Intent | Same gates with `"intent"`; otherwise, and on timeout or error, the local classifier is used. Packs still filter the resulting intents. |
| Embeddings | Local only, run after both provider calls, and do not consume the provider budget. |
| Fences | `TenantAuthorizationError` and `RuntimeFencedError` are re-raised on the pending-pack, HyDE and intent paths rather than degraded. |
| Bounded calls | At most `max_calls` (≤ 2) per request, a shared `timeout_ms` deadline (≤ 30s), each call also capped by the hot-path timeout, zero SDK retries. |

## Non-blocking follow-ups

- **Other missing fields still inherit the environment.** The pin covers only `provider_policy`. A legacy snapshot missing any later-added field in a nested section (for example `llm`, `hyde`, `intent`) still picks up `CG_*` values, and the digest does not reflect them. For a tenant with explicit operations, that could include provider model or endpoint settings. This predates the diff.
- **Partial explicit policies can inherit sub-keys.** A hand-written `{"operations": ["intent"]}` without the other three keys can take `max_query_chars`, `max_calls` or `timeout_ms` from the environment. Snapshots from `from_settings` always carry all four, so this only affects hand-edited bindings.
- **The test could be sharper.** Set the environment to `["hyde"]`, bind `["intent"]`, and assert `enabled.settings().query.provider_policy.operations == ("intent",)` directly.
- **Explicit intent still calls the external classifier.** `engine.py:211` is unchanged, so the query is sent and the result discarded at `engine.py:235`. The fix is still `query.intent is None and` in that condition.
- **Other open items from the last review.** I did not re-check the narrow startup catch, the missing `error_type` in `generate_text_failed`, or the `timeout_ms` doc wording. The `qturn-sa-027` cause is also still unrecorded as far as I can see, though the final comparison shows no changed turns.

Distinct tenant isolation remains unverified, as you said, and this review does not cover it.

Additional review cost USD 2.516652.
