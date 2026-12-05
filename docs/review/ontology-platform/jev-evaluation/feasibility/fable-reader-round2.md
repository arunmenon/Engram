## Verdict: accepted for the hosted feasibility experiment, at type-level scope only; not production-ready

The acceptance covers pack isolation by node label, edge type and event type on Spanner with synthetic fixtures and constructed catalogues. It does not cover property-level protection, and it holds only if the two confirmations below come back clean. I reviewed only the pasted diff, first review and receipt; I ran nothing and saw no code outside the diff.

### Confirm before relying on the result
1. **Receipt-to-diff tie.** The receipt says `runtime_revision: 406ff8e7`; the hash you supplied is `1506f17b…`. Nothing shown links the two, so confirm the hosted run executed this diff. If it did not, the hosted evidence does not apply.
2. **Fixture properties and event payloads.** The diff filters which nodes and events are returned, never what is inside them. Check that `Approval:APR-42/43` and their procurement events carry no HR data, such as an approver's employee id or name. If they do, the `buyer` credential sees it.

### What the evidence supports
- **Routing:** the dispatcher test shows a restricted credential gets 403 on GET, trailing slash, subgraph and events batch, and reaches the artifact POST with `engram.principal` set. The child there is a stub, so it does not exercise the real route.
- **Label isolation over HTTP:** `buyer` gets only `Approval:APR-42`, `both` gets both nodes, and `both` is unchanged after the `buyer` calls (sequential only).
- **Limit:** with limit 1, the unrestricted read returns `Approval:APR-43` and the hr-only read returns `Employee:EMP-22`, so hidden rows do not consume the limit on Spanner.
- **Legacy compatibility:** the unrestricted path calls `neighbors` with the old signature, and `readable_packs=None` skips every new branch.

### What it does not show
- **Provenance and event types:** the receipt lists node ids only. The code filters both in the adapter and in `_valid_neighbor`, failing closed, but nothing shown tests it. The new adapter test passes no `readable_events` and no `DERIVED_FROM` edge.
- **The 403:** the receipt does not record the detail or the request, so it could be the seed check, the intent check or the dispatcher.
- **HR-only over HTTP:** `hr_only` appears only in the adapter-level read.
- **Neo4j:** the new Cypher clause is not executed by anything shown.
- **Other tests:** only the eight dispatcher tests are reported as passing; no result is given for the new catalogue and adapter tests.

### First-review items
| Item | Status |
|---|---|
| P0-1 permissive default | Partly fixed: the route returns 401 if `tenant_binding` is set and no principal (the setter is not in the diff). `None` still means tenant-wide. |
| P0-2 unscoped traversal | Fixed in code: edges are recomputed and the filter is pushed into both adapters before the limit. Word scan, seed hydration and citation assembly are not in the diff. |
| P0-3 shared state via shallow copy | Unverified; no isolation or concurrency test. |
| P1-4 open-pack semantics | Open: node types in open packs are denied, but their events and edges are allowed. The tests grant `{"core"}`, which may authorise no node types. |
| P1-5 ownership by type | Open; see confirmation 2. |
| P1-6 `node: None` | Fixed. |
| P1-7 `pending` intersection | Plausible, since `_configure_catalogue` re-adds unreadable packs; downstream use not shown. |
| P1-8 admin with grant | Fixed, with a test. |
| P1-9 bare seeds get 403 | Unchanged; fine for the experiment. |
| P2-10, 11, 12, 14 | Open. `for_reader` is now a per-request edges × types² computation. |
| P2-13 non-string grant members | Test added; not reported as run. |

### Production limitations
- No credential loader for `readable_packs`; an omitted field means full tenant access.
- No property or payload filtering.
- No route or retriever tests for restricted readers.
- `graph_ops.py` hydrates every candidate Event node before applying the limit, with no cap.
- `_reader_labels` and `_reader_events` exist only on copies made by `for_reader`, not in `__init__`.
- Any other `PackGraph` implementation or fake lacking the new keyword arguments returns a 500 for restricted readers.
- The Neo4j filter relies on `labels(x)[0]`, which is unreliable for multi-label nodes.
- A websocket denial is sent as an HTTP response.

Reviewed revision `1506f17b94433d43bb6e9365ceb548a1ff08c97d`. Reported cost USD 0.6563058.
