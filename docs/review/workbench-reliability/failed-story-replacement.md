# W5: retain the previous story when replacement fails

Issue114 / ARCH-5A-008 only. Operator flow: propose an outline or generate a story variant, inspect/review its expectations, save as a separate workspace. Base9013a83; isolated fix/114-preserve-story-candidate. Other issue114 job-transition races remain open. Main dirty work and earlier ontology PRs are excluded.

The outline/generate endpoints deleted the existing candidate before replacement work. Four red API/storage cases demonstrate outline and variant loss under failure and cancellation. The record now holds a specific journey_request for attempted inputs; active successful brief/outline/decisions/proposal stay together. Success publishes candidate and input basis via the existing CAS write. A successful new outline clears the old generated variant (different outline); successful variant follows normal review. Baseline story never changes. Failure/cancel retain candidate and attempted inputs; existing cancellation revision fences late results. No queue/table/framework rewrite.

Origin is preserved: failed new brief must not become the previous story's reviewed specification. Accepting retained candidate records its original brief/outline/decisions. UI labels retained candidate and failed/running replacement; pending inputs survive reload. Show previous story inputs returns the previous basis to the local form, clears acknowledgements and focuses goal. Permission is not restored on reload. Existing same-brief/decisions checks block saving an old candidate under displayed new inputs.

Implementer verification: four red cases;29 focused journey/replacement green;629 full workbench/purity backend and19 frontend tests; Ruff/API mypy/build/diff-check pass. Real API/SQLite tests exercise repeated saved outcomes, reload, ignored late cancellation, accepted original origin, and successful replacement. No original fixture/event/expectation/pack/oracle changes.

Browser and independent verdicts follow below. Evidence: output/implementation/workbench-reliability/w5/. Fresh implementation and release story copies are distinct scenarios within PDLC, not two domains. This is fixture workflow proof, not live reasoning, real backend, human comprehension, screen-reader conformance, deployment or activation proof. Source/runtime/operator/copy identities in manifest.json and verified-browser/.

## Implementer browser verification

Fresh service8190/operator codex-workbench114 with two new implementation/release copies; headed Chrome and private file-read credentials. Both cases pass failed outline + failed variant,11seconds active polling, navigation, full reload/sign-in preserving attempted inputs, Enter on Show previous story inputs with focus on goal, cancellation with an ignored late reply, then successful outline and variant replacements. The saved baseline equals its starting snapshot throughout. New candidates remain unreviewed. No page errors or document overflow at430px; narrow release screenshot inspected. Runtime bundle/engine and copy IDs/start/end revisions are in verified-browser/environment.json and copies-start/end.json.

Earlier browser scripts had selectors that did not match existing filled-textarea labels and used Cancel task instead of the story's Cancel run; those scripts failed and their logs are retained. Fresh verified-browser copies are the final passing run; no product requirement was weakened to match a script. No independent acceptance yet.


## Independent acceptance

Fable ACCEPT onae63cd1b, call1$3.1161994; no required findings.629 backend and4 new cases independently pass. Fresh reviewer-owned implementation/release stories verify both failure phases, outline and variant cancellation with ignored late returns,11seconds polling, nav/reload, keyboard recovery/focus, server acceptance preserving original origin, successful replacements and unchanged baseline hashes. Original report is preserved in failed-story-replacement-fable-round1.md. No second call after acceptance.

Nonblocking observations: Cancel run and the failure alert are far above the agent panel; previous-input action is primary styled; pending attempt is retained after local previous-input recovery and has no persisted discard; favicon404. The existing post-cancel immediate-retry409 race is explicitly outside ARCH-5A-008 and remains open in issue114. No UI Save with all checks was independently run; API201 acceptance was. Two supplemental implementer API/store probes on combined source verify newer saved inputs also fence late outline/variant replies. No live/realbackend/human/fullaccessibility claim. Draft PR154, not merged/deployed.
