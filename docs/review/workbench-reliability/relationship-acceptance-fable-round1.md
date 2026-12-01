# W2 issue 102 (ARCH-5B-001) independent review, call 1

The traceability fix holds on these fixtures: I found no way to accept unsupported, false, stale or unaccepted relationship support through the UI or the direct API. There is one required finding, and it is in the test setup, not the product.

**Report file not saved:** writing `report.md` into my evidence directory was denied, so this message is the original report. Everything else is in `/Users/arunmenon/projects/Engram/output/implementation/workbench-reliability/w2/fable-r1-issue102/` (screenshots `01`–`12`, `probes/` scripts and raw outputs, `copies-start.json`, `copies-end.json`, `environment.json`).

## Identity and environment (executed)
- **Source:** HEAD `39ba5b21190ce5a67f90c61a8186e5b963ed076b`, clean at start and end. I edited no source, tests, fixtures or oracles.
- **Service:** my own on port 8185, operator `fable-workbench102-r1`, a new private `/tmp` store, fixture-only author. It ran 17:45Z to 17:52Z on 2026-11-30 and is stopped (port confirmed free). I never touched 8183 or the implementer's copies.
- **Bundle:** `workbench-Bn58fYNz.js`, sha256 `a10c1232…28c9`, equal to the implementer's `final-browser/environment.json`. `manifest.json` does not contain the bundle name or hash, so I could not check it there.
- **Fixture:** `incident.json` hash `ee52ee26…` is unchanged.
- **Token:** read only inside scripts; a grep of my artifacts for the token string returns 0 hits.
- **Browser:** headed Chrome through system python3 Playwright.

## Simulated operator task (before reading the doc or code)
This is an AI simulation with prior familiarity and coaching from your brief, not a human comprehension result.

1. **Missing support:** the banner on every step said "Resolve the supporting statements". The evidence panel for AFFECTS said "No supporting statement is linked. Resolve this before accepting the pack." Accept was disabled with the remedy above it. I decided not to accept, without help.
2. **Confusion A:** "Supporting statement details" reads "Add a fact linked to its /types/edges element … or return pack=null … The syntax example is not evidence." That is an instruction to the authoring model; an operator cannot act on it.
3. **Confusion B:** "Engram's pack checks passed" sits directly above the warning, and I had to work out that these are two different checks.
4. **Confusion C:** the remedy is "request a revision". With the fixture author I could not see a successful one, and there is no way to attach a team decision to the relationship myself.
5. **Incident adopted:** the evidence showed an "Operator decision" with "Applies to: types → edges → AFFECTS" (the sentence is printed twice). Accept was enabled; I accepted with keyboard Enter. The banner moved to "Run the example events", the revision went 2 → 3, and the state held through 13 s of polling.
6. **CRM adopted:** both relationships showed source statements plus the adopted decision. Accept stayed disabled until I confirmed five change groups, then succeeded and survived polling. Approval stayed null.
7. **Comparison:** easy. The missing copy has an empty panel and a blocking banner; the adopted copies have a labelled decision tied to the edge. All three carry "A citation is a link to evidence, not proof that this relationship is correct."

## Verdicts (scoped to these fixtures)
- **Functionality: PASS.** No bypass found.
- **Visual clarity: PASS with lows** (L1–L3).
- **AI helpfulness: PASS with lows.** The remedy is plain and consistent across banner, panel and readiness, but the detail text is model-facing (L1). The live revision path was not exercised.
- **Tested accessibility: PASS for what was tested, with L4.** Details open with Enter and Space, the focus outline is 3px, accept works by keyboard, 430px has no overflow, and warning text contrast is about 5.3:1 at 12px. No screen reader was run.

## Required finding
**R1. The "operator adoption" setups in the older tests are satisfied by an unrelated source citation, not by the operator statement.**

- **Repro (executed, probe Q1):** I took the untouched incident proposal and only added `/types/edges/AFFECTS` to `pack_paths` of the existing fact (basis `source`, citation "An Incident belongs to an account."). Acceptance returned 200.
- **Why it matters (inspected):** `reviewable_incident_fixture` in `tests/unit/test_workbench.py` and the setup in `test_workbench_draft_stories.py` do exactly that to the same fact, and also set `instruction_quote`. `verify_relationship_grounding` passes on the `basis == "source" and citations` branch, so the synthetic statement is not what confers support. The docstring and review doc say these setups explicitly adopt the relationship by operator instruction. In effect they link an account-ownership citation to AFFECTS, which is the "citation just to pass" pattern the policy forbids.
- **Not a product defect:** link-only traceability is the stated policy and the UI discloses it. The new test file's own positives (a separate source statement, an operator-basis fact) are sound.
- **Smallest correction:** leave `fact[0]` alone. Append a separate fact with basis `operator`, no citations, `instruction_quote` equal to the statement and `pack_paths` of `["/types/edges/AFFECTS"]`. Add its id wherever tests list `accepted_facts`.
- **Verification:** the suites stay green, and re-linking the edge to `fact[0]` alone must not be what makes them pass.

## Executed API results (own store)
Every refusal left the revision, proposal pack hash, review and `accepted_pack` unchanged.

| Case | Result |
|---|---|
| Original missing copy, `pack_accepted` true | 409 |
| Forged stored `proposal_evidence` ready:true, no support | 409, recomputed false |
| Adoption fact present but not in `accepted_facts` | 409 |
| Adoption fact rejected | 409 |
| Decision id absent from current content | 409 |
| Identity-only decision linked to the edge | 409 |
| Trust-only fact linked to the edge | 409 |
| Source fact linked, quote not in source | 409 |
| `instruction_quote` not in current instruction | 409 |
| Operator adoption accepted (control) | 200 |
| Non-accepting review on unsupported draft | 200; sandbox then 409 |
| Wrong revision / bad token / unknown fact | 409 / 401 / 422 |
| Legacy accepted flag, no support | evidence false; sandbox 409; approve 409 |
| Legacy accepted, adoption fact unreviewed or rejected | run not ready (existing fact-review gates); sandbox 409 |
| Legacy accepted including adoption (control) | run ready; sandbox 202 |
| Source text changed after acceptance | stale, review cleared, re-accept 409, sandbox 409 |
| Same record, stale flag cleared and accepted flag restored in store | evidence false; sandbox 409 |
| Decision text changed after acceptance | review cleared; re-accept 409 until answers applied |

- **UI and API agree:** the legacy record shows the same banner on steps 3, 5 and 6, with Run and Approve disabled. There were no page or console errors.
- **Tests (executed):** the three changed test files, 83 passed. I did not rerun the 631-case suite, Ruff, mypy or the TypeScript build.

## Lows
- **L1.** The details disclosure and the 409 detail show authoring-model prompt text ("return pack=null", "syntax example"). An operator-facing sentence would be clearer.
- **L2.** A legacy accepted record with missing support shows a disabled button labelled "Pack accepted for testing" under "Resolve … before accepting this pack". Run is correctly blocked, but the label contradicts the warning.
- **L3.** "Engram's pack checks passed" sits directly above the support warning, and the adopted evidence prints the same sentence twice.
- **L4.** The disabled accept button has no `aria-describedby` pointing to the reason, and the warning has no role.
- **L5.** `manifest.json` does not record the workbench bundle hash.
- **L6.** One UI accept click sends every non-rejected fact as accepted, so per-fact acceptance of relationship support is only meaningful for direct API callers.

## Not exercised
- The live model revision that would actually resolve missing support, the `local_only` banner variant, and the "Ask the agent to change this pack" flow.
- Removal and policy-confirmation gates combined with the new gate (code order inspected only), and cross-operator ownership (only a bad-token 401 was run).
- Journey and story-workspace records, #104 approved-artifact consumption and job-state work: out of scope.
- Screen readers, human comprehension and real backends.
- Keyboard tab order: my walk anchored on the wrong element and is inconclusive. Only details toggling and accept-by-Enter are confirmed.

## End state of my copies
- **Incident missing support:** revision 2, pack unchanged, unaccepted.
- **CRM adopted:** revision 3, accepted, approval null.
- **Incident adopted:** accepted at revision 3 with pack unchanged, then deliberately moved to revision 4 by my decision-change probe (review cleared).
- **Probe copies:** 16 extra "probe …" drafts exist in my private store only.
