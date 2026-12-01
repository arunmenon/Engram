# W3: Restore requests without fabricated conflicts

Issue111 / ARCH-5B-002, operator request recovery and concurrent-edit UI. Base integration9013a83, isolated worktree; previous dirty authoring work and accepted/unmerged ontology slices excluded.

The reported flow is failed fixture send ->reload/sign-in ->navigation before restoring ->Restore ->Compare. Restore does not itself lose the request. Its obsolete navigation error remains, and Compare unconditionally opens a blocking conflict even when held/saved content agree. Correct the stale error and guard comparison by actual input differences, while keeping required request re-attestation, true concurrent edit choices, revision fences and late-cancel protection. An incoming convergent edit must also avoid a fabricated conflict. This is a small client recovery correction, not a backend job redesign.

Before/after browser, actual storage, preserved behavior, static and independent review evidence will be recorded under output/implementation/workbench-reliability/w3/. No live reasoning, real backend, human or deployment claim.


## Implementer verification

Baseline headed Chrome reproduced the obsolete Compare alert after restore and a blocking conflict whose myChanges/saved JSON were exactly equal; the typed request was retained. An initial evidence extractor tried reading hidden details with inner_text and was corrected to text_content before the red artifact. The fix clears the resolved recovery error, compares actual current versus saved input before opening conflict, fences stale Compare responses and accepts convergent local/remote edits. Existing genuine conflict choices still operate.

Fresh service8186/operator codex-workbench111, SQLite drafts/memory capability, refusal-only fixture author plus one explicit late-response-after-cancel control; no external inference. Fresh copies of original incident and CRM snapshots have hashes and start/end revisions under w3/final-browser/. Headed Chrome via Python Playwright reads credentials privately from file. Desktop1440x900/430x900 at default zoom. Bundle/engine identities are in environment.json. Original drafts/snapshots and main dirty files are untouched.

Six stored-outcome/browser checks pass: failed send/reload/sign-in/navigation/restore clears obsolete error and keeps text with explicit re-attestation; identical Compare after a one-shot local503 creates no conflict; convergent edits create no conflict; real conflicts preserve local scope plus remote environment through Keep/save and correctly load remote scope through Use saved; a fixture ignoring cancellation returns late without altering the cancelled revision or previous pack. The required review control is a button, not a checkbox; a mistaken initial automation selector was corrected, with no product gate change. Restored request focus remains in its textarea across polls, Send is disabled pending review.430px has no document overflow; screenshot visually inspected. No page errors.

19 frontend tests,71 affected backend tests, TypeScript/workbench build and diff-check pass. Backend runtime is unchanged, so no new backend typing/lint claim is needed. Independent acceptance is pending. This is fixture/simulated operator evidence, not live reasoning, human comprehension, screen-reader conformance, real backend, merge or deployment. The source base still has the separately owned101/102 defects; the cumulative candidate will combine their fixes rather than relabel them as W3 regressions.


## Round1 required R1 and correction

Fable reproduced a new concurrent-edit data-loss route on the first candidate: an existing revision4 conflict remained after a revision5 remote save converged to the operator's local text. Keep then used that superseded snapshot, replacing the operator's text with the old remote value. Original review is preserved in restore-conflicts-fable-round1.md; required R1 is not waived.

Correction: receive clears any conflict superseded by an accepted incoming revision. Keep reads current refs and refuses an older snapshot rather than rolling the draft back. The added browser regression first creates a real conflict, then saves the local text remotely, waits for polls, and checks the panel disappears and both textarea/server retain the agreed text. Existing genuine Keep/Use saved, simple convergence, exact restore/re-attestation and cancel/late controls are retained in the same fresh run. No backend code, business fixture or oracle changed. Second review is the final allowed call.


## Final independent acceptance

Fable call2 PASS on56a6415b, R1 closed, no required findings. Fresh reviewer-owned CRM copy, headedChrome two-tab sequence reproduces original R1 safely: conflict disappears after newer convergence, textarea and saved server keep operator text. Nine directed checks also cover newer divergent saves, genuine Keep/save, Use saved, simple convergence and430px keyboard Enter. Original report preserved in restore-conflicts-fable-round2.md. Earlier restore/Compare/cancel passes retained from call1; implementer reran all seven controls on finalruntime.19frontend/build pass, backend unchanged71 controls retained.

Costs: call1$3.2613776, call2$1.389484; total$4.6508616, two-call cap exhausted with acceptance. Remaining lows: broad generic-error clear, reload banner priority, alert focus; no full tab/screenreader/contrast/human/liveagent/realbackend proof. Draft PR152 ready for batchverification, not merged/deployed.
