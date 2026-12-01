# W4 issue103 / ARCH-4-001 acceptance review (Fable call 1): **ACCEPT**

No required findings; six lows, none blocking. This verdict covers fixture wiring, saved outcomes and tested UI behaviour only, with no inference about real backends, human comprehension or live agent reasoning.

The report exists only in this message: the write of `report.md` to my evidence folder was not permitted, so please save this as the original.

## Identity
- **Code:** worktree `/Users/arunmenon/projects/Engram-workbench103`, HEAD `65ad577daf12214520d33142685482db34caf626`, base `9013a83`, clean before and after.
- **Engine:** `sha256:9361afa56b9c678dd74e9e86acc0f419b8490ac0cacc822fbeebb4087fbb7a45`.
- **Bundle:** `workbench-DDgpWAAa.js`, sha256 `154c612d4185a79182660729322997bb7e3ddb1587e8abe12ecb48a4ced6dcf8`, same as the implementer manifest.
- **Run:** operator `fable-workbench103-r1`, port 8189, private state dir, isolated SQLite drafts, memory sandbox, provider "fixture only". Harness `service.py` sha256 `e2e39a74324cd8f19058ea4e2a89c97eece3867713261ede0bed213ecaeb1e79`.
- **Copies:** Incident repair `2e7b30b2-b4b9-4b76-8e04-d2d41c8e6094` (revision 2 to 9); CRM repair `f4f7e11e-368b-4301-b37d-4094b7bd3a65` (revision 2 to 10).
- **Original fixtures unchanged:** `incident.json` `ee52ee265dc2aab9fb3ddcc32f8ff4e628a2b1df0c608480df893c0e0b021e06` (identical in worktree and main); CRM `start.json` `ea99724c3c6d1a56c49b28608c6041136e7b7c976148713cf2dc1051cfd99d1f`.
- **Source hashes** (all match `manifest.json`):
  - `api.py` `6a14aec8fff3c6e07d66ad9a3b69ba3e3d54ae221b2360110e223056c2e79ddc`
  - `OperatorFlow.tsx` `8e8c6b4fb6d327023bd6b61d8c5da9171e06b8f8499a7170f5d904432297c1f5`
  - `types.ts` `5d25abb22bfce250925da3be8f1b1d56b40f542e2ebc96ebc68ff652aeceea0e`
  - `test_workbench_failed_candidate.py` `4c93abec29d2e59308e58c5ee93eda3db279aa1968640c28ec63b5ce1041d97a`
  - `failed-pack-replacement.md` `8553f77fd328477bfe73af262ff6b4a47bea63be0767533359e1dd96e4290c67`

## Operator task log (headed Chrome, before reading the diff or doc)
1. **Open the draft.** Signed in and opened Incident repair. Hesitation: the tenant card says "Continue at Tenant setup" although a usable pack already exists.
2. **Find the request.** Hesitation: nothing is named "replace"; the request sits under the collapsed "Ask the agent to change this pack" at the bottom of a long step 3.
3. **First failure.** Sent a change. A progress status with Cancel appeared, then at about 2.6s an alert said the replacement did not pass engine checks, the previous pack is kept, inspect the rejected attempt, with an error reference.
4. **Current versus rejected.** This was clear: a warning panel reads "A replacement did not pass checks. Your previous pack is kept below. The rejected attempt has not been accepted or applied", and Pack overview still showed the original summary.
5. **Second failure.** Previous pack still current; the panel moved to "saved at revision 7". This one was triggered by my own script re-import, not a deliberate step.
6. **Reopen.** In a new browser session after sign-in, both the panel and the previous pack were still there. Keyboard Enter opened the attempt: the rejected summary, the engine problem `Incident.rejected_probe: unknown property type 'number'`, and zero interactive controls.
7. **Retry.** Hesitation: after sign-in the request box is empty and my earlier wording is only under "Conversation history", so I retyped it. The send succeeded: panel gone, new summary shown, review and approval empty, readiness lists "Accept the proposed pack" as missing.
8. **Reload after success.** No rejected panel; new summary shown.

## Functionality: pass
- **Preservation:** an engine-invalid replacement leaves proposal, review, validation and approval as the prior pack's state, saves `failed_author_candidate` separately, and reports the job failed with fixed text. Executed in browser and API on both copies and in the two new tests.
- **Not acceptable or runnable:** accept, sandbox and export `pack_yaml` read only `record["proposal"]`; the candidate has no route or control. Inspected.
- **Staleness:** on the CRM copy I made the inputs stale, then triggered an engine-invalid replacement through the real API and store with the fixture author. Stale stayed true, validation stayed empty, readiness said "Regenerate the proposal after input changes", accept was disabled, there was no "checks passed" text, and the panel added "Your inputs changed, so the retained pack still needs updating and review before testing." No false ready claim.
- **Fresh-input case:** on Incident, the retained pack's "checks passed" comes from the existing revalidation when the request is saved (its `input_digest` equals the current content digest), not from the preservation code.
- **Valid replacement:** review and approval reset, rejection cleared, stale false, on both copies.
- **Polls and reload:** 11 seconds of polling and reload with sign-in keep both candidates.
- **CAS and cancel fences:** unchanged by inspection (same fenced final put); not exercised.

## Clarity: pass with lows
The current versus rejected wording is unambiguous, including the stale variant. The lows are the hesitations above: entry point discoverability, request text not restored after sign-in, and no hint of the rejected attempt on the tenant card or other steps.

## AI wiring: pass with one low
The job error is fixed text with no generated content; the rejected summary and engine problems appear only in the labelled read-only panel. The low: a later retry is given the retained pack's context, not the rejected attempt's problems (inspected only).

## Tested accessibility: pass with lows
- **Keyboard:** the rejected summary is reachable by Tab (6 tabs from the top at 430px), opens with Enter, and shows a 3px solid focus outline.
- **430px:** no document overflow in the failed-stale state (also with the raw pack open) or the success state. The raw pack scrolls inside its own box. I looked at one 430px screenshot.
- **Announcement:** the failure is announced through the existing alert.
- **Low:** focus falls to the page body when a job ends, on success and failure. The diff does not touch this; I did not run base.
- **Not run:** screen reader.

## Lows (none blocking)

| # | Item | Consequence | Minimal fix | Verification |
|---|---|---|---|---|
| L1 | No automated test for changed inputs after a rejection | The stale behaviour I confirmed by hand could regress silently | Add a case to `test_workbench_failed_candidate.py`: change scope, fail a replacement, assert stale, empty validation, not ready, candidate kept | New test red then green |
| L2 | Prior pack itself engine-invalid, then another invalid replacement, is untested | "Previous pack is kept" wording is slightly off, and the newer invalid attempt no longer becomes current (a change from base for this case) | Add a test; optionally vary the copy | Test |
| L3 | Export `record` carries the rejected pack beside the prior `pack_yaml` | A consumer reading `record` sees an invalid pack, though under a distinct key | Document it or drop it from export | Code read only |
| L4 | A later retry does not receive the rejected attempt's problems | The agent may repeat the same mistake | Pass them in the authoring context, as a separate slice | Not executed |
| L5 | Request text not restored after sign-in; entry point hard to find; card shows no rejected state | Operator hesitation on retry | Belongs with the request-path slices (101/102/111), not W4 | n/a |
| L6 | Focus drops to body when a job ends | Keyboard users lose their place | Move focus to the result alert or panel heading | Not in this diff |

## Proof ledger
- **Executed by me:**
  - Operator task on the fresh Incident copy: two engine-invalid replies, then a valid one.
  - CRM copy at 430px: stale engine-invalid, 11s polls, reload, valid.
  - API state reads at each step.
  - `test_workbench_failed_candidate.py`: 2 passed.
  - `tests/unit/test_workbench*.py` plus `test_hex_purity.py`: 627 passed.
  - Ruff on the changed Python files and `git diff --check`: clean.
- **Labels:** the browser runs use the harness fixture author, which answers directly (one call per attempt, six calls in `fixture-calls.jsonl`). Only the unit tests run the real ModelAuthor three-invalid-reply loop, over a fake litellm transport with the real API, SQLite store and engine validator. No product provider call.
- **Inspected only:** the diff (5 files, +181/-1), the doc, the manifest, implementer browser claims, the CAS/cancel path, export, and authoring context.
- **Retained** in `output/implementation/workbench-reliability/w4/fable-round1/review-r1/`: scripts, `environment.json`, `copies-start.json`, `fixture-calls.jsonl`, `service.log`, and screenshots `t1-fail1`, `t2-rejected`, `t3-success`, `t4-430-rejected`, `t4-430-stale`. The token value was never printed, and a search of the folder for it found nothing.
- **Missing or not re-executed:**
  - The 19 frontend tests, API mypy and the frontend build: the frozen worktree has no `node_modules`.
  - Bundle-from-HEAD: the gitignored bundle was built at 23:28, before the 23:43 commit, so this rests on the matching hash and the new UI appearing.
  - Cancel during a replacement and a concurrent CAS conflict.
  - Initial invalid proposal without a prior pack: read only.
  - "Explain this" on the failure message.

## Limits and process notes
- My first CRM request used new wording, so the fixture's echoed proposal failed the existing provenance check before engine checks. No candidate was kept and the pack was marked stale; this is existing behaviour and a harness artefact, outside W4. I restored the original instruction through the API to reach the engine-invalid path while stale.
- One console 404 for a static resource on every load; no page errors.
- My service on 8189 is stopped. The implementer's 8188 and copies were not touched, and I made no product, fixture or oracle edits.
