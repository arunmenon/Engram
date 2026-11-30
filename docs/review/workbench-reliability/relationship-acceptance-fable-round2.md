**Acceptance: PASS** for final source `b064648c989d6f5cb689b778b417f026c1e53eee`, scoped to these fixtures. R1 is closed and no required finding remains.

## R1 disposition: CLOSED
The operator-adoption fact is now what confers support in the positive controls; no unrelated citation does.

- **Fixture shape (executed):** `reviewable_incident_fixture()` leaves `facts[0]` and the pack equal to `incident.json` (sha `ee52ee26…`). `fact[0]` has basis `source` and no `pack_paths`; the only fact linking `/types/edges/AFFECTS` is `relationship-adoption` (basis `operator`, no citations).
- **Mutation results through the real API (executed):**

| Setup | Result |
|---|---|
| All facts accepted, including adoption | 200 |
| Only `incident` accepted | 409, "Relationship AFFECTS needs a linked, current source statement or explicit team decision" |
| Adoption fact removed | 409 |
| Adoption quote not in the instruction | 409 |
| Instruction reverted to the original (stale quote) | 409 |
| Adoption path pointed at a node instead | 409 |
| Adoption without a quote | 409 |

- **Story-parent setup (inspected, suite-executed):** `test_workbench_draft_stories.py` has the same shape and includes the adoption id in `accepted_facts`. I did not mutate it separately.
- **Tests (executed):** the three changed test files give 84 passed.
- **Policy unchanged:** this is still link-only traceability, not entailment. A citation is not claimed as semantic proof, and the UI still says so on the adopted copies.

## Scope verdicts
- **Functionality: PASS.** No bypass found.
  - Legacy accepted flag: evidence recomputed false; accept, sandbox and approve all 409; record unchanged; Run and Approve disabled in the UI.
  - Forged stored `proposal_evidence`, `review`, `accepted_pack` and `readiness` flags: recomputed false, all three endpoints 409.
  - Forged extra keys on a fact (`adopted`, `operator_adopted`): rejected, 409.
  - Operator-basis fact with no quote or decision: 409. Bad token: 401.
  - Untouched missing-support copy: 409, unchanged, no write traffic from the UI.
  - Incident adopted: accepted by keyboard Enter, revision 2 → 3, `accepted_pack` equals the proposal pack, which equals the fixture pack; approval null; held through polling.
  - CRM adopted: accept disabled until the confirmations were ticked, then 200, revision 3, pack preserved, approval null.
- **Clarity: PASS.**
  - Model-prompt text is gone from the details panel and the 409.
  - The heading reads "Pack structure and sample checks passed", separate from the support warning.
  - The legacy copy shows "I reviewed this pack — accept for testing" (disabled), never "Pack accepted for testing".
  - Banner, panel and API messages agree.
- **AI wiring: PASS as wiring only.** The remedy text is consistent and the fixture author made no model calls. The live revision path was not exercised.
- **Tested accessibility: PASS for what was tested.**
  - The warning has `role=status` and the disabled button's `aria-describedby` resolves to it; the attribute is absent when evidence is ready.
  - Details open with Enter, and accept works by keyboard.
  - At 430px there is no overflow on the legacy and missing-support copies (screenshot inspected for legacy).
  - No screen reader was run.

## Executed vs inspected
- **Executed by me:** the 84 focused tests, the R1 mutation probe, the live API probe, the headed-Chrome run over four fresh copies, and the end-state check.
- **Inspected only:** the diff `39ba5b21..b064648c`, the review doc, and the manifest.
- **Not rerun (implementer evidence):** the 632 full suite, 19 frontend tests, build, Ruff and mypy. I did not rebuild the bundle; the served bundle showed the new strings and ARIA from the source diff.
- **Retained from round 1, not rerun:** the other refusal cases, contrast, focus outline, and Space-key opening.

## Identities
- **Service:** my own on port 8185, operator `fable-workbench102-r2`, a new private `/tmp` store, fixture-only author. Stopped; port confirmed free. I did not touch 8183, round 1 copies or implementer copies.
- **Bundle and engine:** `workbench-vKje2-Rd.js` sha `f2373b7d…0818` and engine `sha256:78a61a3f…` both match `round2-manifest.json`.
- **Tree:** clean at the end; no edits to source, tests, fixtures or oracles; no fixture diff against base `9013a83f`.
- **Preserved report:** the in-repo `relationship-acceptance-fable-round1.md` is byte-identical to the original `report.md`.
- **Token:** read only inside scripts; 0 hits in my evidence.

## Remaining lows and limits (none required)
- **Bulk fact acceptance (L6):** the UI still accepts all non-rejected facts at once; this is disclosed, not individually reviewed.
- **Raw validator text:** a store record tampered with extra fact keys fails closed, but the 409 and details show raw Pydantic error text. Only reachable by direct store tampering.
- **Console 404:** `/favicon.ico` under the harness logs one console error; there were no page errors.
- **Status role:** `role=status` on content present at load is not announced by itself; the `aria-describedby` link covers the button.
- **Two adoption routes:** the harness copies adopt through a recorded decision, the test helper through an instruction quote. Both were exercised, in different places.
- **Not rechecked:** the citation disclaimer on the missing-support copies (it sits in a panel I did not open this round), and 430px on the adopted copies.
- **Nature of evidence:** directed recheck with prior knowledge on fixtures. It is not human comprehension, live reasoning or real-backend proof.

Evidence is in `/Users/arunmenon/projects/Engram/output/implementation/workbench-reliability/w2/fable-r2-issue102/` (screenshots, `probes/` scripts and outputs, `copies-start.json`, `copies-end.json`, `environment.json`). I did not write a `report.md` there; this message is the report.
