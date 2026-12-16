## #199 recheck, e15ac33a..f93e0e1a (static, supplied text only)

**Verdict:** the legacy-pin blocker is resolved, and I found no new blockers. This is mergeable from my side once the normal CI gates pass at f93e0e1a.

### Previous findings

| Finding | Status |
|---|---|
| Ambient prompt pin | **Closed.** An explicit `None` is supplied before `BaseSettings` validation, so the environment can't fill the field. `setdefault` leaves real pins and explicit nulls untouched. The stored JSON isn't modified, so binding identity is unaffected. |
| `rfc8785` dependency | **Closed.** The supplied lines show a runtime-style constraint (`>=0.1.4,<1`) and matching lock entries. I'm relying on your note that they come from `pyproject.toml` and `uv.lock`. |

### Test quality
- **What catches the bug:** the `settings().llm.prompt_manifest_digest is None` assertion. The two digest assertions are useful invariants, but probably passed before the fix because the binding reads raw JSON.
- **Rebinding is untested:** the original failure included rebinding from the frozen settings. One optional assertion that `bind(settings=legacy.settings())` succeeds with the same `bundle_digest` would cover it.
- **Baseline isn't isolated:** `configuration()` runs before the variable is controlled. If CI already sets the pin, the baseline could be pinned. Call `monkeypatch.delenv(..., raising=False)` first.

### Non-blocking
- **Recurring pattern:** this is the second field-specific guard. Any later environment-backed field can leak into old snapshots in the same way. A versioned snapshot migration, or validation that ignores the environment, would fix the whole class.
- **Review note wording:** "Before remediation, verify that…" reads as an open task. State the result instead, and mark finding 1 as fixed in f93e0e1a.

### Domain assumptions
- **The fix is domain-neutral:** it doesn't depend on pack, ontology or extraction profile. It assumes only that a missing pin means "unpinned", never "use the deployment default".
- **PDLC:** it has an extraction profile, so a leaked pin matters most here, where prompt guidance is live.
- **Procurement:** the shipped pack has no extraction profile. Its pass shows that frozen settings and digests are stable, not that supplier extraction works.
- **Test scope:** both cases use current bindings with two keys removed, not real historical snapshots. Other fields missing from older snapshots aren't covered.

### Remaining gates
1. Full CI at f93e0e1a, including mypy and a clean locked install. The reported 107 tests cover four modules only.
2. Live storage fencing and revocation, including revocation during an API search.
3. Real provider behaviour for extraction and the sandbox.
4. Pack evaluation without `serve_unevaluated=True`.
5. Fresh live evidence at this revision.

Gates 2–5 are rollout gates, not code blockers for this fix. The before/after reproduction and test results are as you reported them; I ran nothing.
