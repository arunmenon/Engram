# Verdict: ACCEPT (W5 issue114, ARCH-5A-008 only, call 1 of 2)

No required findings. The retained-candidate and origin behaviour held in every case I drove on my own fresh copies. The other issue114 job-transition races stay open, and I saw one of them live (O1).

## Operator task (simulated operator, attempted before reading any code)

1. **Opening the story.** Signed in and opened Implementation story; the agent panel showed the previous outline, the variant (23 events, 111 checks) and the three inputs.
2. **Failed replacement.** Changed the goal to a failing brief, ticked consent and proposed. The previous outline and variant stayed, with the notice "The last replacement did not finish. Your previous outline and generated variant are kept below."
3. **Polls, navigation, reload.** State was unchanged after 11 s of polling (about one GET per 1.6 s), after All tenants and back, and after a full reload with sign-in. The failed inputs came back and consent was unchecked.
4. **Recovery.** One Shift+Tab from the goal reached "Show previous story inputs". Enter restored the original goal, rules and decisions, cleared the acknowledgements and put focus on the goal field.
5. **Confusion: cancel.** I could not find a cancel control in the agent panel. My two "cancel" attempts on Implementation therefore ran to success and legitimately replaced its outline and variant. The control is "Cancel run" in the "Run this story" section far above; I only found it by reading the source.
6. **Retry.** Successful outline, then successful variant, on both copies.
7. **My script errors, not product defects.** A Tab loop that wrapped to the page body, and a selector that opened the newly accepted "Previous Release story" workspace instead of the Release copy. Both were corrected and rerun.

## Functionality

| Case | Copy | Result |
|---|---|---|
| Outline failure keeps outline and variant | Implementation, Release | Pass in UI and stored record; `journey_request` holds the attempt, `journey_brief` stays original |
| Variant failure keeps previous variant | Release | Pass; decisions stay original, attempted decisions restored on reload |
| Variant failure after a new outline | Implementation | Pass; outline kept, no variant to keep |
| Variant cancel, late ignored response | Release | Pass; revision stayed at 6 after the 8 s window, candidate unchanged |
| Outline cancel, late ignored response | Release, Implementation | Pass; revisions stayed at 10 and 16, outline and variant unchanged |
| Server acceptance with failed new brief pending | Release | Pass; direct `journey-accept` returned 201 with origin brief, outline and decisions all original, and no `journey_request` on the new workspace |
| Successful outline | both | Pass; brief and outline published together, old variant and decisions cleared, request cleared |
| Successful variant | both | Pass; candidate changes, `expectations_reviewed` false, Save disabled until review |
| Baseline | both | Hash equal to the start snapshot at every checkpoint and at the end |

Late results cannot overwrite newer work by construction: the worker writes at its starting revision and drops the result on conflict, and the server refuses a new job while the old task is alive.

## Observations (non-blocking)

- **O1, out of scope, keep open.** After Cancel run the UI says "You can run again", but proposing immediately returned 409 "A job is already running for this draft" while the fixture ignored cancellation. The alert stayed on screen and a later retry succeeded. This is a job-transition race, not this slice.
- **O2, visual clarity, minor.** The failure alert and Cancel run sit in "Run this story", not beside the agent panel where the operator is working. The placement predates this change. Minimal fix: repeat the cancel control and failure text inside the panel.
- **O3, minor.** The "did not finish" notice and the failed inputs persist until the next successful job. "Show previous story inputs" resets only the local form, so a reload brings the failed text back. This matches the stated design, but there is no way to discard an attempt.
- **O4, nit.** "Show previous story inputs" has the same primary styling as "Propose journey outline", and the notice is plain grey text.
- **O5.** One console 404 per page load, resource not identified (probably the favicon). No page errors.

## Visual clarity

The notice wording is accurate in every state: running or failed, with or without a variant. "Your inputs have changed. Generate a new proposal before saving." appears whenever the form differs from the saved basis. At 430px there was no document overflow in the failed or success states, and the recovery button measured 211 by 44 px. I inspected one 430px screenshot.

## AI wiring

- The worker reads the attempt from `journey_request` and publishes candidate and input basis together after the await, then clears the request.
- Acceptance reads only the record's successful brief, outline and decisions, so client form state cannot change the origin.
- Fixture proposer only, so this says nothing about live agent quality.

## Tested accessibility

- Native button, adjacent to the goal in tab order, Enter activates it and focus lands on `#story-goal`.
- Notices use `role=status`, the failure uses `role=alert`.
- Not tested: screen reader, contrast, zoom.

## Identities

| Item | Value |
|---|---|
| Code | HEAD `ae63cd1be0842ab56a3bb408d37eaa4683f8f301`, base `9013a83`; tree clean before and after |
| Source hashes | `JourneyAuthor.tsx`, `api.py` and the new test file match the manifest |
| Bundle | `workbench-CwaEAGcc.js`, sha256 `cb438986…e12fe`, same as manifest; not rebuilt by me |
| Engine | `sha256:32806618…4358`, same as manifest |
| Service | Port 8191, operator `fable-workbench114-r1`, harness `service.py` sha256 `2b6de769…51e8`; stopped, port free, token file deleted |
| Implementation copy | `33f049c5-1508-42e4-9f96-d8b38f2167f9`, revision 2 to 16; ends with a cancelled outline attempt pending |
| Release copy | Revision 2 to 14; ends clean after successful outline and variant; id in `copies-start.json` |
| Extra workspace | "Previous Release story", created by my acceptance check in my own store |

## Proof

- **Executed by me:**
  - 4 new tests pass.
  - 629 workbench and purity tests pass.
  - Ruff and mypy on `api.py` pass.
  - `git diff --check` passes.
  - Four headed-Chrome journey scripts.
- **Inspected only:** the implementer's 29 focused, 19 frontend and build logs, their verified-browser PASS log, and the review doc. Its claims match what I saw, including the "Cancel run" correction.
- **Retained:** scripts, 11 screenshots, `copies-start.json`, `copies-end.json`, `environment.json`, `fixture-calls.jsonl` and `service.log` in `/Users/arunmenon/projects/Engram/output/review/workbench-reliability/w5/fable-workbench114-r1/`. The token was never printed or stored there.
- **Missing:**
  - Frontend tests and build not re-executed.
  - No UI-driven Save with all checks ticked; acceptance was exercised through the API.
  - No 11 s poll wait on the variant-failure phase; the 11 s wait was run once, on the Implementation outline failure.
  - No in-browser case of a newer job racing a late response, because the server refused it with 409.
  - No saved console transcript of the runs; the step logs exist only in this session.

## Limits

Fixture only. Two PDLC scenarios, not two domains. No human, screen reader, real backend, cloud or live agent evidence. No source, test, fixture or oracle was changed.
