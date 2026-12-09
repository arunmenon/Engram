# Approved pack handoff

The workbench has two ways to get a pack out of a draft. They answer different questions.

| | Draft preview | Approved handoff |
|---|---|---|
| Endpoint | `GET /admin/tenants/{draft_id}/export` | `GET /admin/tenants/{draft_id}/handoff` |
| Available | Whenever the draft has a pack | Only while the draft is approved and unchanged |
| Marked as | `"kind": "draft-preview"`, `"approved_handoff": false` | `"kind": "engram.approved-pack-handoff"` |
| Use it for | Reading and reviewing | Passing an approved pack to whoever will run it |

A preview of an approved draft is still a preview. Only the handoff package says who approved
the pack, at which revision, with which evaluation questions, on which engine build.

## What the handoff refuses

The handoff endpoint returns 409 with the reason when:

- the draft is not approved;
- anything the approval covers (inputs, pack, validation, test result) differs from what was approved;
- the examples did not pass;
- validation or the test run came from a different engine build than the one serving the request.

## Checking a package you received

**Ask the workbench that issued it.** This is the authoritative check.

```
POST /admin/tenants/{draft_id}/handoff/verify      (body: the package)
-> {"verified": true, "problems": []}
```

It answers false, with reasons, if the package was edited, the draft changed or lost its approval
since the package was issued, or the engine build differs.

**Check the file on its own.**

```
python -m context_graph.workbench.handoff verify handoff.json
```

This recomputes the digests in the file and compares the engine build with the installed one.
It catches accidental edits and truncation. The digests are not signatures: someone who rewrites
the file and recomputes them passes this check and fails the workbench check. It also cannot know
that an approval was withdrawn later.

## Limits

- Nothing here activates, deploys or binds a tenant. `activation` in the package is always
  `not_requested`.
- Both checks need operator access to the issuing workbench or the same engine build. There is no
  signed package for a consumer with neither.
- The workbench screen still offers only the preview download.
