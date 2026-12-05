# Final R08 review

**Verdict: ACCEPT** at `acc3f789`. I found no correctness blockers. This is a source read only: I had no shell in this session, so I did not re-run the 259-test suite or mypy, and I did not open the route handler or the wider test files.

## What I checked in the source

- **Fence and denial precedence** (`engine.py:268-270`): `RuntimeFencedError`, `PermissionError` and `CancelledError` are re-raised before any outcome is built. `TenantAuthorizationError` subclasses `PermissionError` (`tenancy.py:31`), so tenant denials from any of the three channels now escape. Previously vector and BM25 swallowed them, and a graph-channel denial was swallowed by `gather`. This is a strict improvement and fails closed.
- **Cancellation**: outer-task cancellation still propagates out of `gather` directly; a child-raised `CancelledError` comes back as a result and is re-raised. Neither can become a `failed` outcome.
- **Timeout reason**: `StorageTimeoutError` inherits `TimeoutError` (`ports/errors.py:33`), so adapter-translated timeouts get `reason="timeout"`, not only raw `TimeoutError`.
- **State precedence** (`engine.py:295-305`): disabled (not configured) is tested before `embedding_unavailable`, which is tested before success/empty. A missing embedding service cannot be reported as a failure, and a failed embedding cannot be reported as empty.
- **No orphaned callers**: `_get_vector_seeds` and `_get_bm25_seeds` are only called from `get_subgraph`'s `gather`. Removing their internal `try/except` cannot turn a degraded response into a 500 on the context or lineage paths.
- **Compatibility**: `retrieval_channels` keeps the same keys and counts (0 on failure). `channel_outcomes` and `partial` are additive with defaults, so context and lineage `QueryMeta` are unchanged apart from two defaulted fields.
- **Leakage**: the failure log no longer includes `str(exc)`, and the public reason is a closed `Literal`. Driver text cannot reach the response or logs.
- **`partial`**: `bool(nodes) and any(failed)` matches the field description, including `partial=false` on a total outage with failures still visible in `channel_outcomes`.

## Non-blocking observations

1. **HTTP mapping of mid-retrieval denial**: a `PermissionError` raised inside a channel reaches the route with no dedicated handler (`query.py` maps only eligibility and intent errors; `tenants.py:52` registers only `RuntimeFencedError`). It most likely surfaces as a generic 500 rather than 403. It fails closed and matches how `_embed_query`'s re-raised `TenantAuthorizationError` already behaves, so it is not an R08 regression. A `PermissionError → 403` handler in `_create_bound_child` would make the denial typed at the HTTP edge.
2. **Diagnostics**: `seed_channel_failed` now logs only `channel` and `reason`. Adding `error_type=type(result).__name__` (as `intent_classification_failed` does) would restore operator triage without leaking messages.
3. **`embedding_unavailable` vs time-out**: `_embed_query` collapses every embedding exception to `None`, so an embedding timeout is reported as `embedding_unavailable`, never `timeout`. This is fine as a bounded reason, but worth knowing before the detector/reranker convention copies it.
4. **Typing**: `outcomes = {}` at `engine.py:284` is unannotated. You report mypy passes; `dict[str, RetrievalChannelOutcome]` would pin it.
5. **Test gap**: no test pins graph-channel failure with BM25 or vector still supplying nodes (`partial=true`, graph `failed`). The generic loop covers it, so this is a cheap follow-up, not a blocker.

Reported cost USD 2.371121.
