# W2: Truthful saved/imported proposal acceptance

Issue102 / ARCH-5B-001, authoring interface and server review boundary. Base integration9013a83, separate from W1; no prior ontology draft is assumed merged. Existing main dirty scope-quotation/author-diagnostic work is excluded and preserved.

## Grounded contract

Existing ModelAuthor calls verify_proposal and verify_relationship_grounding before publishing generated output. This requires exact current source quotations/operator references and a linked supporting fact for each declared relationship; identity/lifecycle-only or trust-only evidence is not relationship support. This is literal traceability, not entailment. The saved/imported review endpoint previously enforced acknowledgement IDs but skipped those same checks, even though the UI said missing relationship support must be resolved before acceptance.

Reuse that existing policy for pack acceptance: validate current fact/source/operator references and relationship support among the accepted facts. Unresolved drafts remain inspectable/editable and can save non-accepting reviews. Current policy also applies to run/approval readiness, so an old accepted flag cannot bypass it. A derived proposal_evidence response carries the canonical result to the UI; it is never persisted as a trusted certificate. No new semantic-reasoning claim or provider call is added. The UI keeps the blocking remedy visible and detailed validation text in a disclosure.

Original incident fixture/source/pack/expectations remain unchanged. Six new API/store-seam tests preserve that negative case and explicitly distinguish synthetic sourced or operator-adopted positive controls, unaccepted support, false quotations and legacy acceptance. The original fixture lacks any AFFECTS support; older unrelated workflow tests now explicitly adopt its existing relationship via an added synthetic operator instruction and linked fact metadata in local test setup. Their business pack/oracles are unchanged. This correction prevents weakening the new guard to keep obsolete fixture acceptance green.

## Evidence and remaining gates

Local output: output/implementation/workbench-reliability/w2*. W2 red evidence includes a real successful acceptance where409 is required; the final API controls pass. Full browser/static/affected verification and Fable independent acceptance are still in progress. No live model, real backend, human comprehension, production activation, migration or deployment claim. #104 approved-artifact consumption remains separate.


## Implementer verification on final candidate

All631 workbench/purity backend unit cases pass, with no external integration runs.77 focused acceptance/workflow/execution cases pass. Ruff, API mypy, diff-check and TypeScript/workbench production build pass. The existing frontend19-test suite passed for the shared baseline; the changed component's acceptance/banner behavior is exercised in a real browser.

Fresh service8183, operator codex-workbench102, local SQLite drafts/memory capability and fixture-only author. Headed Google Chrome via Python Playwright uses file-read credentials, no token printed. Three fresh copies distinguish the untouched unsupported incident artifact and explicitly synthetic operator-adopted incident/CRM controls. Their original source snapshot hashes, new fact/decision provenance, copy IDs and start/end revisions are recorded in w2/final-browser/. Original source/pack/oracles are not edited. The adopted copies clear inherited review/approval so the new statement must be reviewed; a previous test harness incorrectly retained an old CRM accepted flag, and was corrected before the final fresh run.

The unsupported copy has matching visible banner/remedy, disabled accept and direct API409 with unchanged proposal. The two positive copies accept through normal UI checks, survive polls, retain the exact original packs and have approval null. No page errors.430px has no document overflow; the details disclosure opens by keyboard. The narrow screenshot was visually inspected; the final banner was then aligned to the same supporting-statement remedy and re-exercised on a fresh build. Final bundle/engine/operator/copy identities are in final-browser/environment.json and copies-start/end.json. Static/API-only controls additionally exercise valid source quotes, unknown/mismatched input, accepted-fact subset bypass and legacy accepted records.

Independent acceptance remains pending. This is fixture wiring/storage/UI proof, not live reasoning, human comprehension or real backend proof.


## Round1 required finding and correction

Fable found no product bypass and passed the bounded functional/visual/AI-wiring/tested-accessibility surfaces, but required a test-provenance correction R1. The old positive helper linked the original source-basis account-ownership fact to AFFECTS, so its operator instruction was not the branch conferring support. That was a misleading positive-control setup. The original report is preserved unchanged in relationship-acceptance-fable-round1.md. Cost$3.0846634.

R1 correction: leave the original incident source fact exactly unchanged. Append a separate operator-basis relationship-adoption fact, with no citations, a literal current instruction_quote and the AFFECTS path. Explicitly accept its id in the positive workflow/story-parent controls. A new direct API test confirms accepting the original source fact alone is refused and including the separate adoption succeeds. This keeps the stated literal-traceability policy (not semantic entailment) and changes no original fixture/source/pack/business oracle.

Related clarity lows corrected in the same candidate: missing-support details/409 no longer copy the author-model prompt; legacy accepted records with invalid current support no longer show the current-acceptance button label; pack structure/sample checks are distinguished from support; the warning has status semantics and the disabled control references its reason. Bulk non-rejected-fact acceptance remains existing UI behavior, recorded as a low rather than claiming individual fact-by-fact clicks.

Corrected candidate:84 focused and632 full workbench/purity backend tests pass,19 frontend controls and TypeScript build pass, API mypy/Ruff/diff-check pass. Four fresh round2-browser copies include a legacy accepted unsupported record plus original unsupported and adopted incident/CRM positives. UI/API/refusal/acceptance/narrow cases pass with no page errors. Runtime/copy identities and source hashes are linked directly in round2-manifest.json. Final independent recheck is pending; only round2 remains authorized for this slice.


## Final independent disposition

Fable round2 independently accepted b064648c (fixture scope), closing R1 with seven API mutation controls,84 focused tests and headed Chrome on four reviewer-owned copies. All required findings are closed. The original report is preserved in relationship-acceptance-fable-round2.md. Final verified totals are632 backend and19 frontend tests. Source/runtime/copy identity is in round2-manifest.json. Cost$1.9883056 for round2; total$5.072969 across two calls. No third call.

Remaining lows: existing bulk fact acceptance; raw error detail after direct store tampering; load-time status announcement not screen-reader tested; favicon404. Functionality, clarity and tested keyboard/narrow behavior PASS; AI wiring only, not live reasoning. No real backend/human/deployment proof. Draft PR151 is ready for the batch verification; nothing merged or deployed.
