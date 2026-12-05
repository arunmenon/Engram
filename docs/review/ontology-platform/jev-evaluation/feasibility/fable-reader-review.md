## Verdict: request changes

The enforcement is mostly fail-closed and legacy (`readable_packs=None`) behaviour looks preserved. It is not mergeable yet because the grant fails open at its edges, restricted-reader semantics for open packs are unclear, and almost none of the new enforcement is tested. This is from the diff alone; items marked "verify" depend on code I can't see.

### P0 — blockers

1. **The most permissive state is the default.** `readable_packs=None` means tenant-wide, and the route treats a missing `engram.principal` as unrestricted. Any loader that omits or misspells the field, any place that rebuilds a `Principal` without it, or any child app reached without the dispatcher silently grants full access.
   - Make the tenant child require a principal.
   - Make the credential loader require an explicit scope value rather than treating absence as tenant-wide.
   - Verify: the diff doesn't show the dispatcher setting `scope["engram.principal"]` or any loader parsing the field.

2. **The traversal is not scoped, only its output.** `copy(self)` keeps `_artifact_edges`, computed across all packs. A restricted query still fetches unreadable rows and relies on the single row filter to drop them.
   - Every other graph-read and hydration site (seed resolution, key or word scan, citation assembly, response stats) must be confirmed to pass through an equivalent check.
   - Unreadable rows consume `scan_limit` and `max_graph_calls`, so authorised results can be truncated, and truncation or timing leaks the presence of hidden data.
   - Recompute the edge set in `for_reader` and push label and edge constraints into the store query.

3. **Shared state through the shallow copy (verify).** Any result cache or per-request mutable state on the retriever or route is shared across scopes. A cache not keyed on the grant would serve unrestricted results to a restricted reader.

### P1 — correctness

4. **`OPEN_PACKS` semantics.** `_readable_type` denies open-pack types even when granted. A restricted reader granted every pack therefore sees less than a legacy reader: key patterns, `_parse_node_id` and any edge touching an open-pack endpoint are all denied. Event-type checks skip this exclusion, which is inconsistent. If `core` is an open pack, the unit test's `{"core"}` grant authorises nothing. Decide the rule, document it, and reject or warn on grants that are effectively empty.

5. **Ownership is by type, not by instance.**
   - Edge names are looked up without their endpoints, so a name declared in two packs is attributed to one.
   - A citation is authorised by the event type's pack only. An event of a readable type whose payload references unreadable records passes.
   - Readable nodes may carry properties holding identifiers of unreadable nodes.
   - Confirm each is impossible by registry invariant, or filter for it.

6. **`row.get("node", {}).get(...)` raises if `node` is present but `None`.** That turns a deny into a 500. Use `(row.get("node") or {})`.

7. **`pending.intersection(readable_packs)`** removes the unevaluated-pack guard for unreadable packs. That is safe only if every downstream use of `pending` is also covered by the reader filter (verify). Also check that the readiness response names no other packs.

8. **A restricted grant combined with the `admin` role is accepted.** Reject it in `Principal.__post_init__`. Also verify no earlier dispatcher branch routes a principal before the new path check.

9. **Seeds without a `Label:` prefix get a 403 for restricted readers.** Confirm legacy callers never send bare keys in `seed_node_ids`.

### P2 — maintainability

10. The route calls the private `retriever._readable_type` and duplicates `_parse_node_id` logic. Expose a public `authorize(intent, seeds)` on the scoped retriever.
11. The allow-list is a hard-coded `"/v1/query/artifacts"` string in the dispatcher. It fails closed under a mount prefix or rename, but it is brittle. Have routes declare scope support.
12. `for_reader` recompiles the catalogue on every request. Memoise by grant.
13. Non-string members of a grant can raise `TypeError` instead of `TenantConfigurationError`.
14. The docstring and signature reformatting in `tenants.py` is unrelated. Split it out of a security diff.

### Missing tests

The only new test covers catalogue validation. The hosted test covers one happy path and one seed denial. Still needed:

- **Dispatcher:** restricted credential denied on every other route, method, trailing slash and websocket; legacy credential unaffected.
- **Route:** 403 on unreadable intent, unknown intent and mixed readable/unreadable seeds; empty grant returns nothing; no principal in a tenant child.
- **Retriever:** cross-pack edge with one unreadable endpoint; edge owned by an unreadable pack between readable types; provenance to an unreadable or unknown event type; malformed rows; key-pattern and word resolution into unreadable types.
- **Open packs:** behaviour under an open-only grant and a full grant.
- **Limits:** truncation when unreadable rows dominate the scan.
- **Isolation:** the base retriever is not mutated by `for_reader`, and concurrent restricted and unrestricted requests don't interfere.
- **Loader:** round-trip of the grant, and rejection of list, string and invalid-identifier values.
- **Parity:** the legacy response is byte-identical before and after the change.
