# Approved pack handoff

The workbench has two ways to get a pack out of a draft. They answer different questions.

| | Draft preview | Approved handoff |
|---|---|---|
| Endpoint | `GET /admin/tenants/{draft_id}/export` | `GET /admin/tenants/{draft_id}/handoff` |
| Available | Whenever the draft has a pack | Only while the draft is approved and unchanged |
| Marked as | `"kind": "draft-preview"`, `"approved_handoff": false` | `"kind": "engram.approved-pack-handoff"` |
| Use it for | Reading and reviewing | Passing an approved pack to whoever will run it |

A preview of an approved draft is still a preview. The preview's `record` shows the draft's
approval and validation fields, but nothing checks that they are current. Only the handoff
package attests the approval and can be verified: who approved the pack, at which revision, with
which evaluation questions, on which engine build.

## What the package holds

Version 2 of the package (`"version": 2`) seals these fields under `handoff_digest`:

- `draft_id`, `approved_revision`, `approved_by`, `approval_digest`: the approval;
- `pack_name`, `pack_version`, `pack_yaml` and `pack_sha256`: the authored pack;
- `eval_yaml` and `eval_sha256`: the evaluation questions the pack was approved against;
- `roots` and `existing_packs`: the packs it was composed with, by name;
- `trusted_ids`: the producers whose events were trusted during validation and the test run;
- `bundle_digest`: the identity of the composed bundle that passed validation;
- `input_digest`: the digest of the draft inputs the validation and test run used;
- `sandbox_backend`: where the examples ran (`isolated-memory` or `spanner`);
- `engine_revision`: the engine build;
- `activation`: always `not_requested`.

Composed packs are named, not embedded: the receiver needs the same versions of `roots` and
`existing_packs`, which the same `engine_revision` guarantees for built-in packs.

## What the handoff refuses

The handoff endpoint returns 409 with the reason when:

- the draft is not approved;
- anything the approval covers (inputs, pack, validation, test result) differs from what was approved;
- validation or the examples did not pass;
- validation or the test run came from a different engine build than the one serving the request,
  or from inputs other than the draft's current inputs.

## Checking a package you received

**Ask the workbench that issued it.** This is the authoritative check. It needs the operator
credential of the draft's owner on the issuing workbench. Drafts are private to the operator who
created them, so another operator's credential gets `404`, and no credential gets `401`.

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

This checks that the file has exactly the fields above with the right types, recomputes the
digests in the file and compares the engine build with the installed one.
It catches accidental edits and truncation. The digests are not signatures: someone who rewrites
the file and recomputes them passes this check and fails the workbench check. It also cannot know
that an approval was withdrawn later.

## Limits

- Nothing here activates, deploys or binds a tenant. `activation` in the package is always
  `not_requested`.
- The workbench check needs the draft owner's credential on the issuing workbench; the file check
  needs the same engine build installed. There is no signed package for a consumer with neither.
- The workbench screen still offers only the preview download.
