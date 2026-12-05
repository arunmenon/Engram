# R08 independent review, round one

Commit 06925fa4. Reported cost $2.532130.

**Verdict: ACCEPT** — no correctness blockers found in the R08 diff at `06925fa4`. This is a static read only: I did not run the tests or mypy, and I did not open `api/middleware.py`, `adapters/neo4j/retrieval.py` or the test fakes.

## What holds up

- **Channel states**: success, empty, disabled and failed are derived in one place (`engine.py:285-309`). Removing the inner `try/except` in `_get_vector_seeds` and `_get_bm25_seeds` is safe because `get_subgraph` is their only caller and the `gather` uses `return_exceptions=True`.
- **Typed errors**: `TenantAuthorizationError` subclasses `PermissionError` (`tenancy.py:31`), so the re-raise at `engine.py:269` now covers tenant denials from the vector and keyword channels. The old inner handlers swallowed those, so this is a fix. Fences and cancellation are re-raised before any outcome is built.
- **Backwards-compatible counts**: `retrieval_channels` keeps the same keys and values as before (0 on failure). The new `QueryMeta` fields have defaults, which the freeze rules allow.
- **No leakage**: reasons are a closed `Literal`, and the warning log no longer carries `str(exc)`.
- **Timeouts**: `StorageTimeoutError` subclasses `TimeoutError`, so adapter timeouts map to `reason="timeout"`.

## Check before merge

- **mypy on `engine.py:285-309`**: `status` and `reason` are inferred as plain `str` / `str | None` and then passed into `Literal` fields. Depending on the pydantic-plugin configuration this is an `arg-type` error. If it fires, the minimal fix is to annotate the two locals with the same `Literal` types as the model, and `outcomes: dict[str, RetrievalChannelOutcome] = {}`.

## Non-blocking follow-ups

1. **Total failure reads as a clean empty result.** If every channel fails, the response is 200 with `partial=false` and no nodes; the test pins this. A client that only checks `partial` cannot tell an outage from a legitimate empty. Either document that `channel_outcomes` is authoritative, or add a `degraded` flag that ignores `bool(nodes)`.
2. **`embedding_unavailable` over-triggers.** `_embed_query` also returns `None` for empty query text (`engine.py:742`), which would be reported as a vector failure and set `partial=true`. This only matters if `SubgraphQuery.query` can be empty, which I did not check.
3. **Failure logs lost all discrimination.** `seed_channel_failed` now logs only channel and reason, so a code bug (for example a `KeyError` in the vector path) looks the same as an outage. Adding `error_type=type(result).__name__` is bounded and safe.
4. **`unavailable` also covers `InvalidRequestError`.** A malformed keyword query would look like an outage. Consider an `invalid_request` reason before detector/reranker diagnostics adopt this convention.
5. **Bare `PermissionError` at the HTTP layer.** `routes/query.py` maps only eligibility (503) and unsupported-intent (422). The new fence test uses a bare app, so it shows the exception escapes but not what status the real app returns.
6. **Test gaps.** The new tests assert `status` only. Nothing covers `reason`, `limit`, a vector failure, `embedding_unavailable`, a graph-channel failure, or `CancelledError` propagation. One parametrised vector case plus `reason == "timeout"` and `limit == seed_limit` assertions would pin the contract.
