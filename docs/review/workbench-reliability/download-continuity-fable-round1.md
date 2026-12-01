# W1 / issue 101 independent review, call 1: ACCEPT, no required findings

Preview continuity works as specified on my own fresh copies. The Download control survived 13 seconds of unchanged polling in both domains, and one ordinary click saved the correct package.

## Initial operator task (before reading diff or slice record)

I ran my own service on 8182 with a private store and operator `fable-workbench101-r1`, in headed Chrome at 1440x900 with polling active.

| Step | Result |
|---|---|
| Open draft, go to step 6, click "For engineers · preview pack and question files" | Preview and "Download review package" appeared within about 1.5 s |
| Leave open 13 s (8 polls of `GET /admin/tenants/<id>`) | Download control count stayed 1 at every 1 s sample, Incident and CRM |
| One click on Download | Saved `engram-<id>-r2.json`; about 15 s per domain including the 13 s wait |
| Preview or approved? | Unapproved preview: `record.approval` is null, `readiness.approve.ready` is false, and "Approve this package" is disabled |

Confusion and help needed:
- The harness serves the UI at `/workbench.html`; the root URL returns 404. This cost one exploratory pass.
- Nothing beside the Download button or in the filename says "not approved". I had to open the JSON and read the disabled Approve button to decide.
- It took three exploratory passes to find the route to the preview, without using the implementer's automation.

## Directed checks executed

| Check | Result |
|---|---|
| Keyboard: Tab to Download, wait 5 s of polls, Enter | Pass. Focus stayed on Download (3px solid ring, visually confirmed); Enter downloaded |
| Package correctness | Pass. Every download equalled the live export response; id, revision, pack and question YAML matched the draft; approval null, activation `not_requested` |
| Saved change from a second page, picked up by poll | Pass. Preview removed; re-preview gave r7 with the new scope text |
| Saved change in the same page (step navigation autosaves) | Pass. Preview removed |
| Unsaved edit, then reverted at the same revision | Pass. "Save changes" shown while dirty; preview did not come back after the revert (revision stayed 2) |
| Draft switch Incident → CRM → Incident | Pass. No preview in either; no Incident YAML under CRM |
| Sign out, sign in again | Pass. Password field empty, no preview, Approve still disabled |
| Late export response across a revision (held request, other page saved r8) | Pass. Error "The draft changed while the preview was loading…", no preview; retry gave r8 |
| Late export response across draft switch, unsaved edit, sign-out | Not reachable by normal clicks: "All tenants", step buttons and Sign out are disabled while the export is in flight. Those fence branches were inspected only |
| Genuine revision conflict (local unsaved edit plus remote save) | Pass. "Keep my changes" / "Use the saved version" shown; local text kept |
| Connection interruption (3 polls aborted) | Pass. "Connection interrupted…" notice shown, cleared on recovery, 3 polls resumed; preview, focus and download retained |
| Consent and approval boundary | Pass. No fixture author calls; history contains only `intake_updated`; approval null at end |
| 430x900 | Pass. No document overflow (430/430), Download inside the viewport (204x44 px), reachable by keyboard, Enter downloads; screenshot inspected |
| Page errors | None in the directed runs |

Three things in my own harness went wrong and were corrected; none is a product issue:
- My first directed run crashed on an ambiguous selector of mine, after it had already saved revisions 3 and 4 on Incident.
- My first "unsaved" check actually autosaved through step navigation, so I added the pure unsaved-then-revert check.
- My first two interruption attempts were invalid because a Python sleep blocked the route handler; the result above is from the corrected retest.

## Inspected only

- **Diff:** 15 insertions and 5 deletions in `Workbench.tsx`, plus the slice record. `receive()` now clears the preview only on an id or revision change, a dirty effect clears it on unsaved edits, the render is gated on matching id and revision, and the export handler is fenced.
- **Backend:** every store mutation goes through `put`, which bumps the revision, so "same revision" does mean "same record" for the retained preview.
- **Implementer logs:** the backend log tail reads "71 passed"; the frontend log tail shows 0 skipped.

Not executed by me: frontend unit tests, TypeScript/build, backend tests, and the baseline red reproduction.

## Identities

- **Source:** HEAD is `cfc25584…` and the worktree is clean at the end. The `Workbench.tsx` hash `62ba9873…` matches the manifest.
- **Bundle:** the served `workbench-B6DVoEzs.js` hashes to `750f1180…`, the same as on disk and in the implementer's `environment.json`, and it contains the new fence message.
- **Engine:** `sha256:a6d70666…`, matching the implementer's.
- **Copies:** Incident `38f008e3` went from revision 2 to 9; CRM `97f036fa` stayed at 2. The source snapshot hashes (`ee52ee26…`, `ea99724c…`) are unchanged at the end.
- **Services:** my 8182 service is stopped; 8180 and 8181 were left running.
- **Token:** never printed, and absent from the evidence folder (grep found 0 files).

## Verdicts (bounded to preview continuity on fixtures)

- **Functionality:** PASS.
- **Visual clarity:** PASS for the unchanged layout at desktop and 430px, with the status-labelling low below.
- **AI helpfulness:** not exercised. The fixture author refuses inference and the slice does not touch AI surfaces.
- **Tested accessibility:** PASS for keyboard reach, focus retention under polling, visible focus ring on desktop, and target size. Screen reader, zoom and contrast were not exercised.
- **Approved-package download:** not exercised. The fixtures cannot reach approval readiness, and this is issue 104 territory.

## Lows (none blocking)

1. The preview region and the filename carry no explicit "preview, not approved" label; status has to be inferred from the JSON or the disabled Approve button. Out of scope here (no redesign); a candidate for issue 104.
2. The late-response error appears in the generic banner alongside "Compare with saved version", which is a slightly odd pairing. The message itself is clear.
3. The selection and dirty fence branches in the export handler are defensive only today, because the UI disables navigation while busy. No unit test covers them.
4. `manifest.json` records the source hashes but not the bundle, engine or snapshot hashes; those are only in `implementation-final/environment.json`.
5. One console 404 for an unidentified resource appeared on first load in the operator run. It did not recur as a failed response in the directed runs.

## Exclusions

Live providers, real backends, activation, human usability, the main dirty worktree, and merge or deployment.

Evidence is in `/Users/arunmenon/projects/Engram/output/implementation/workbench-reliability/w1/fable-review-r1/` (results JSON, screenshots, downloads, scripts, `copies-start.json` / `copies-end.json`). Because of the crashed first run, some `directed-*` downloads were overwritten by the rerun, and the pre-existing `fable-round1/` folder was left untouched.
