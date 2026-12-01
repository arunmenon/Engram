# W3 issue 111, call 2: R1 recheck

**Verdict: PASS for R1.** Source is `56a6415bb4b2baff9dfee803aa1d31f20e961131`, worktree clean before and after. No required findings remain. Acceptance is fixture-only: no live model, real backend, cloud or human evidence.

## R1 reproduction (executed, headed Chrome, my own fresh service and copies)

I reran the six steps from my original report on the CRM "Concurrent edits" copy, two tabs, step 1 scope field.

| Step | Result |
|---|---|
| A types ` AAA1` unsaved; B saves ` BBB1` (revision 3) | A shows "Saved revision 3 differs in: scope" by polling, with both choices |
| B saves exactly A's text (revision 4) | A's panel disappears, no alerts, textarea still ends `AAA1`, button reads "Saved · draft revision 4" |
| A continues | Not blocked, no write needed, no alert |
| Fresh sign-in in the second tab | Server holds `…AAA1`; `BBB1` is absent |

The old failure (Keep reverting to `…BBB1` and overwriting the agreed revision) can no longer be reached, because the Keep button is gone once the conflict is superseded.

## Other directed checks (all executed, all pass)

- **Newer divergent save while a conflict is open:** the panel moved from revision 5 to revision 6. Keep retained ` LOCAL2`, the save returned PUT 200 (revision 7), and the server held the local text with no remote text.
- **Simple convergence:** both tabs typed ` SAME3`. No conflict panel, no write from A, Continue not blocked, and the text was not duplicated on the server.
- **Genuine Keep then save:** the panel named "scope". Keep showed "Your changes are kept locally. Review them, then save against the latest revision." The save returned PUT 200 (revision 10) and the server held ` KEEP-A` without ` REM-B`.
- **Genuine Use saved:** A's textarea took ` WIN-B`, ` LOSE-A` was gone, A made no write, and the server stayed at revision 11.
- **430px conflict:** no document overflow; Keep worked with keyboard Enter and retained the local text.

Nine of nine checks passed, with no page errors.

## Area verdicts

| Area | Verdict | Basis |
|---|---|---|
| Functionality | Pass | R1 closed; Keep, Use saved and convergence reproduced. Restore, Compare and cancel paths were not rerun by me this call. |
| Visual clarity | Pass with the original lows | DOM text and overflow only this call; I captured four screenshots but did not view them. |
| AI wiring | Pass, fixture only | No author request was triggered in my run; nothing here assesses live reasoning. |
| Tested accessibility | Pass for what was tested | Only programmatic focus on Keep plus Enter at 430px, and `role="alert"` text present. No Tab-order walk, screen reader, contrast or zoom. |

## Inspected only

- The correction is the `setConflict` clear in `receive` (line 169) and the latest-ref guard in the Keep handler (lines 677 to 683) of `Workbench.tsx`.
- The Keep handler's refusal of an older snapshot is not reachable through the UI in my runs, because `receive` clears the panel first. It is covered by inspection only.
- The served bundle contains the correction and its hash matches the round 2 manifest.

## Retained from call 1, not rerun

- Lows L1, L3 and L4 stand as written. None is required.
- L2 (empty "differs in: ." text) has lost its main route with this fix; I did not try to reach it another way.
- Failed-send restore, identical Compare, cancel with late reply, and stale Compare across drafts were passes in call 1. This call relies on the implementer's round 2 run for those and I did not reproduce them.

## Exclusions

- The 19 frontend controls, the build and the 71 backend tests were not rerun by me.
- Unrelated 101/102 defects were not assessed.
- No screen reader, contrast, zoom or human usability testing.
- No source, test, fixture or oracle edits, and no agents.

## Evidence identity

- **Source:** HEAD `56a6415b…`, `Workbench.tsx` sha256 starts `e2fbc21f08513b9d`, matching the round 2 manifest.
- **Bundle:** `workbench-CvM14GJE.js`, sha256 starts `9ad074fad2f4`; the engine revision is unchanged from call 1.
- **Service:** my own on port 8187, operator `fable-workbench111-r2`, fresh private state directory, now stopped. Port 8186 was not touched and is still listening.
- **Copies:** fresh this call; "Concurrent edits" is `1f671877-98f3-424c-8d36-4cf9c89cb4e2`, start revision 2, ending above revision 11 from my tests. The other two copies were not used.
- **Token:** read only inside automation; a scan of my evidence folder and the service log found no copy.
- **Original report:** `fable-round1/report.md` was not edited by me; its sha256 starts `75d3a4a4434fa7e9`, the same hash the manifest records for the committed copy.
- **Evidence folder:** `/Users/arunmenon/projects/Engram/output/implementation/workbench-reliability/w3/fable-workbench111-r2/` holds `results.json`, `scripts/r2.py`, the screenshots, `copies-start.json` and `environment.json`.
