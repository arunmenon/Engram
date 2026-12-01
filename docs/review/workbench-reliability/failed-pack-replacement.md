# W4: preserve the last usable pack after rejected agent repair

Issue103 / ARCH-4-001. Operator flow: ask the agent to revise a proposed ontology, inspect the returned change, then review before testing. Base9013a83, isolated fix/103-preserve-pack-candidate. No earlier ontology PR or main dirty authoring diagnostics is incorporated.

## Defect and correction

ModelAuthor can return a terminal engine-invalid proposal after three bounded repair replies. The API previously published it over the prior good proposal even when engine checks failed. The red test executes the real ModelAuthor repair loop, actual API, SQLite draft store and engine validator; both repeated-failure cases replaced the old pack before the guard.

The API now stores the invalid replacement separately as failed_author_candidate and reports the author job failed using a safe fixed error. The existing proposal, review, validation and approval remain the prior candidate's state. A changed input still makes that retained candidate stale: preservation is not fresh validation or permission to run. Successful replacement publishes through the existing review-reset path and clears the rejected attempt. First invalid proposals without a prior pack retain existing behavior; this slice protects replacement, not a new authoring framework.

The main review screen labels the rejected attempt and says the previous pack is kept. Its problems and summary are inspectable, raw invalid pack is under an engineer disclosure, and it has no promote/accept action. Existing accept controls refer to the retained prior pack only. No invalid output is silently made runnable or accepted.

## Verification

Implementer Codex, isolated fixture services and headed Google Chrome through Python Playwright; file-read tokens, no credentials in evidence. Final service8188/operator codex-workbench103, isolated SQLite and memory capability. Engine/bundle/copy identity and snapshot hashes are in output/implementation/workbench-reliability/w4/acceptance-browser/environment.json and copies-start/end.json. Original incident/CRM sources and business expectations are unchanged. Copies add a separately labelled synthetic operator decision/fact adopting existing relationships for a valid recovery control.

Two real ModelAuthor/API tests execute three invalid replies per attempt, one or two failed attempts, retained proposal/check/review, process reload, export using prior pack, then a valid changed pack with normal review/approval reset.627 affected backend/purity tests,19 frontend tests, Ruff, API mypy, build and diff-check pass. Frontend/browser uses a direct fixture author; no external inference.

Browser on fresh incident and CRM copies: two engine-invalid replies each keep the prior pack; rejected errors are visible;11seconds of polls leave it intact; reload/sign-in keeps both candidates; successful third response removes the failure panel and resets review/approval. Details open using Enter; 430px has no document overflow; screenshot visually inspected; no page errors. Browser retry uses the existing bottom request path when no restored inline request exists; it does not claim to have reverified every prepared-request gate here (W3 owns restore/conflict continuity). Original screenshot/probe runs with incorrect text selectors and an initial wrong static-directory startup are retained as harness errors, not product verdicts; acceptance-browser is the final run.

Independent acceptance pending. These checks prove fixture wiring, saved outcomes and tested UI behavior. No live agent quality, real backend, human comprehension, screen-reader conformance, deployment, activation or migration claim. Other authoring/consent/job findings remain separate.


## Independent acceptance

Fable ACCEPT on65ad577d, one call$3.3771084; no required findings, six lows. Fresh reviewer-owned incident and CRM copies, real browser/API,627 full backend and2 real ModelAuthor controls pass. In a deliberately stale CRM case, invalid replacement retains stale state/empty validation and disabled acceptance with explicit remedy; it does not turn old data into fresh proof.11seconds polling, reload, successful retry and430px disclosure/keyboard checks pass. Original report preserved unchanged in failed-pack-replacement-fable-round1.md. No second call after acceptance.

Remaining lows: stale/previous-invalid controls lack dedicated automatic tests; export record includes separately labelled rejected candidate beside prior pack_yaml (consumers must use current proposal/pack_yaml); retry context does not include rejected errors; request entry/history discoverability and job-completion focus. These are recorded, not expanded into this slice. Real backend, live reasoning, human comprehension and full accessibility remain unverified. Draft PR153, not merged or deployed.
