# W3 issue111 / ARCH-5B-002 review, call 1: not acceptable yet (one required finding)

The reported red scenario is fixed, but the convergent-edit change introduces a data-loss path in the concurrent-edit flow. Everything else I ran passed.

## Verdicts

| Area | Verdict | Scope |
|---|---|---|
| Functionality | **Fail, one required finding (R1)** | Restore, Compare, cancel and re-attestation paths pass; concurrent edits fail in one sequence |
| Visual clarity | Pass with lows | Desktop 1280 and 430px, DOM text plus one 430px screenshot viewed |
| AI helpfulness | Pass (fixture only) | Recovery and conflict copy is accurate and labelled as not a fresh agent recommendation; no live reasoning assessed |
| Tested accessibility | Pass for what was tested | See the accessibility section; no screen-reader or conformance claim |

## Required finding R1: stale conflict panel makes "Keep my changes" discard the operator's text

**Repro** (executed, CRM "Concurrent edits" draft, two tabs, step 1 scope field):
1. Tab A types ` AAA1` and does not save.
2. Tab B types ` BBB1` and continues (revision 4). Tab A correctly shows "Saved revision 4 differs in: scope".
3. Tab B sets scope to exactly A's text and saves (revision 5).
4. After polling, A's save button reads "Saved · draft revision 5", but the panel still says "Saved revision 4 differs in: scope".
5. A clicks **Keep my changes**. The textarea becomes `…BBB1`, the superseded remote value.
6. A continues: PUT 200, revision 6. A second sign-in confirms the server now holds `…BBB1`.

The operator chose to keep their work and lost it, and the agreed revision 5 was overwritten.

**Cause** (inspected): the new third condition in `receive` (Workbench.tsx ~line 155) sends a convergent poll to the merge branch, which never clears an already open `conflict`. "Keep my changes" then merges against the old conflict content and sets `latest.current.draft` back to the older revision.

**Regression status**: by inspection, base would have refreshed the conflict to revision 5 (with the fabricated "job or review status" label) and Keep would have retained `AAA1`. I did not execute this on base.

**Smallest correction**:
- In the merge branch of `receive`, clear a conflict that the incoming revision supersedes, e.g. `setConflict(c => c && c.revision < next.revision ? null : c)`.
- In the Keep handler, do not assign `latest.current.draft = conflict` when `conflict.revision` is older than the current draft.

**Verification**: rerun the six steps above. The panel should disappear after step 3, A's textarea should stay `…AAA1`, Continue should not be blocked, and the server should hold `…AAA1`. Then rerun the Keep, Use saved and convergent checks below. My script is `scripts/c2.py`, section T4.

## Directed checks (all executed in headed Chrome unless marked)

| Check | Result |
|---|---|
| Exact fail → reload/sign-in → stepper click → Restore → Compare | Pass. Navigation error and Compare button are gone after Restore, no conflict panel, request words kept, no network writes. Run at 1280 and 430px. |
| Job failure stays visible | Pass. "The task did not finish… Error reference…" alert remains after Restore, separate from the cleared navigation error. |
| Re-attestation | Pass. Send is disabled after Restore; the control is a button ("I reviewed this request against the current draft"), no enabled checkboxes on the step. "Review my request" alone does not enable Send. |
| No auto-send or duplicate | Pass. Zero POSTs from Restore through attestation; one click on Send produced exactly one `POST author`. |
| Generic Compare on identical inputs | Pass. After a local 503 on `POST author`, Compare did a real GET and showed "Your input matches the saved version. Your revision request is kept." No conflict panel, no fabricated difference. |
| Real second-writer change | Pass. Names "scope"; Keep then save persisted the local text (confirmed from the second tab); Use saved loaded the remote text. Conflict appeared by polling with no local write. |
| Convergent edits | Pass in the simple case (no alert, Continue not blocked). Fails in the R1 sequence. |
| Polling and reload preserve work | Pass. Text and textarea focus were unchanged after 5s of polls; recovery was offered again after reload. |
| Cancel plus late ignored result | Pass. After "Cancel task", revision stayed 11 and the pack display was identical 25s later and after reload; `POST cancel 200`, no further writes. |
| Stale Compare across drafts | Pass. With the GET delayed 4s, I switched to the CRM draft; no conflict, notice or content from the other draft appeared. |
| Stale Compare across revisions | Inspected only: the `saved.revision < current.draft.revision` fence is present. |

## Lows

- **L1 (inspected):** Restore and "Keep the saved version" call `setError("")`, which clears any generic error, not only the navigation refusal. I found no way to reach a different generic error while the banner is up, because saves are refused, but the clear is broader than its purpose.
- **L2 (inspected):** the conflict text lost its fallback, so if local content comes to equal the conflict content while the panel is open it would read "differs in: ." R1's fix removes the main route to this.
- **L3 (observed):** after reload, before Restore, NEXT ACTION shows the generic "Review the agent's open questions"; the failure appears only in a lower alert until Restore is clicked.
- **L4 (observed):** when a conflict appears by polling, focus stays where it was; the panel relies on `role="alert"` alone.

## Uncoached first task

- **Recover the failed request:** completed without help. Sign-in to the draft took about 3s, send to visible failure under 2s, reload to restored request about 7s of scripted time.
- **Continue safely:** the path was clear from the copy ("Your words are retained… not a fresh agent recommendation").
- **Concurrent edit:** conflict and both choices were found immediately.
- **Confusion:** I had to guess that the typed request lives on step 3, since the draft opens on step 1. "Review my request" and the separate "I reviewed this request…" button read as the same action; my later automation stalled on that for one run.
- **Limits:** these are automation timings, not human ones. I drove the UI through Playwright by reading page text, and I had the task brief and the red scenario description beforehand, so this is simulated and not unfamiliar-operator evidence.

## Accessibility actually tested

- The recovery banner takes focus on reopen; Tab reaches "Restore my input"; Enter restores and focus lands in the request textarea and stays there through polling.
- No document overflow at 430px for the restored request and the conflict panel; the 430px restored view is legible with a visible focus ring.
- No page errors in any run.

Focus was placed programmatically on the banner and on "Review my request" before key presses, so this is not a full Tab-order walk. One Tab probe in the conflict panel was inconclusive.

## Exclusions

- No screen reader, contrast measurement, zoom or human usability testing.
- No live model, real backend or cloud call; fixture author only.
- Prior 101/102 defects were not assessed.
- Frontend and backend test suites were not rerun.
- Base behaviour was not executed.

## Identities

- **Before and end:** HEAD `a1fa49fbf9b62b3180bc9c48c3a47f97ce06b57e`, worktree clean, no source, fixture or oracle edits. `Workbench.tsx` sha256 starts `fee9d6759de3cd30`.
- **Bundle:** `workbench-BQaPtf1B.js`, sha256 starts `36d5644116f8`; engine revision is in `environment.json`.
- **Service:** my own on port 8187, operator `fable-workbench111-r1`, now stopped. Ports 8184 and 8186 were never touched.
- **Token:** read only by automation; a scan of the evidence folder, my scripts and the service log found no copy of it.
- **My copies:** the incident and CRM drafts ended at higher revisions from my tests. One aborted script run sent an extra uncancelled fixture request on the late-cancel copy.
- **Evidence:** scripts and screenshots are in `/Users/arunmenon/projects/Engram/output/implementation/workbench-reliability/w3/fable-workbench111-r1/`.

Call 2 should recheck R1 after the correction and rerun the Keep, Use saved and convergent checks.
