# Fable review of 23ce5641

Reported cost USD 2.975802.

**Verdict: ACCEPT.** I found no correctness blocker in 23ce5641 by reading the source and tests. I had no shell, so I ran nothing; the hosted and focused results are yours, not re-verified by me.

## The nine dispositions

| # | Status | Evidence |
|---|---|---|
| 1 | Holds | `TenantAuthorizationError` and `RuntimeFencedError` are re-raised ahead of the generic handlers in `_embed_query`, both provider blocks, the classifier and `generate_text`. The test covers both a `PermissionError` and a tenant denial. |
| 2 | Holds | `app.py:72-84` loads once with `local_files_only=True` and sets the service to `None` on `ImportError`, `OSError` or `TypeError`. |
| 3 | Holds | Embedding now runs after both provider calls (`engine.py:232`), and the deadline starts after `_pending_packs()`. |
| 4 | Holds | `num_retries=0` is hardcoded in the classifier, and `max_retries=0` flows to `client.py:509`. The unit test asserts the kwargs against a stubbed `litellm` module rather than a transport. |
| 5 | Holds | The doc covers tenant-only support and migration; startup logs disabled operations and unbound configuration. |
| 6 | Holds | Only `get_subgraph` reaches `generate_text` or `classify`. |
| 7 | Holds | `get_retrieval` checks the `api` role before touching state; artifacts are covered by the router-level `require_api_key` (`app.py:218`). |
| 8 | Holds | `report_failure=True` surfaces timeout, error, empty and unparseable responses. `query_too_long` is distinct from `budget_exhausted`, and logs carry only lengths and error types. |
| 9 | Holds, one gap | Empty operations drop `provider_policy` from the digest and a missing `query` key is tolerated. The gap is the first item below. |

## Acceptance condition (not a code defect)

- **`qturn-sa-027` artifacts changed with no code cause in this diff.** Its status, forbidden evidence, seeds and nodes differ from 48a35307, yet the diff does not touch `ArtifactRetriever` or pack graph reads. Record a named cause (hosted data or ordering variance, or the turn's expected file) before treating the baseline as clean.

## Non-blocking, with minimal fixes

- **Legacy binding plus environment variable (unverified).** `TenantBinding.settings()` uses `Settings.model_validate_json`. If pydantic-settings consults the environment for keys missing from the JSON, a legacy binding without `query.provider_policy` would pick up `CG_QUERY_PROVIDER_POLICY` and enable egress while keeping the legacy digest. The existing test only covers a clean environment. Fix: in `__post_init__`, raise `TenantConfigurationError` when the raw JSON lacks `provider_policy` but resolved operations are non-empty; add a `monkeypatch.setenv` case.
- **Wasted egress on explicit intent.** When `query.intent` is set, the query is still sent to the external classifier and the result is discarded at `engine.py:235`. This ordering predates R07, but it is now policy-relevant. Fix: add `query.intent is None and` to the condition at `engine.py:211`.
- **Narrow startup catch.** A `ValueError` or `RuntimeError` from the model load would abort startup rather than degrade. Decide whether failing loudly is intended; if not, catch `Exception` there.
- **Lost error type.** `generate_text` now logs `generate_text_failed` with no `error_type`. Add `error_type=type(exc).__name__`, as the classifier does.
- **Doc wording.** `timeout_ms` is a shared deadline across both calls, and each call is also capped by `hyde_hot_path_timeout` (2s, not wired from settings). The doc says only that it "bounds each request".

Review cost so far is roughly USD 2.63 of the 5.00 budget, mostly from an unrelated tool-schema load mid-session.
