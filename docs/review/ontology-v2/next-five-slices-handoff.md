# Five ontology safeguards: bounded implementation handoff

All five slices are implemented in separate draft PRs and have their bounded independent review gates recorded. Nothing in this handoff authorizes a merge, deployment, live backend run or migration.

| Outcome | Finding / issue | Draft PR | Runtime/test source reviewed or disclosed |
|---|---|---|---|
| Refuse unsafe removed-field updates until an explicit fresh build | ARCH-8-005 / #36 | #143 | c831f18 |
| Recover eligible links after their endpoints arrive | ARCH-8-012 / #36 | #146 | 6a081be6, Fable final PASS |
| Preserve newer ordered record/state/link values against old events | ARCH-2-001 / #36 | #149 | 21f4f731, Fable final PASS |
| Reject incomplete identity operands before invalid writes | ARCH-1-011 / #36 | #144 | cb302ee, PASS with disclosed locally verified low compatibility fixes |
| Charge pack-version impact to the changed contributor | ARCH-1-003 / #87 | #145 | 05b67a2, PASS |

Final recovery/ordering review: next-five-joint-fable-recheck-r3.md (unaltered Fable output). It closes R3, confirms R1/R2 still fixed, accepts S2 and S3, and reports no remaining required finding. Fable executed79 focused S2 tests,161 S3 tests and161 cumulative tests; reviewed stored graph outcome probes preserve person-reviewed values while allowing authorized changed-mapping replay under the stated contract. No source or business expectation was changed after that review. This publication adds documents only.

The isolated cumulative candidate9a2e3afd contains all five changes. Its recorded affected selection passes1,382 tests (2 external cases deselected),111 memory conformance checks (222 external cases deselected),24-runtime-module mypy, Ruff and formatting. Each manifest records commands, source hashes and before/after checks. The final reviewer executed focused cases and inspected regression/conformance tails; it did not rerun the broad suites or inspect every static-check log.

Dependency stacks remain explicit:143 targets integration/engram-ontology-v2;145 targets143's branch.144 targets integration;146 targets144's branch;149 targets146's branch. Five drafts are not five already-merged changes. Future authorized integration must preserve this order, update dependent bases as needed and verify the combined target. Superseded147/148 are closed, not additional slices.

Review history: original ten calls plus three separately user-authorized one-call exceptions, each capped at$5. All13 calls cost $36.8767508 provider-reported. Original REVISE reports and local dispositions remain preserved; they are not overwritten by the final PASS.

Limits remain explicit: local Python3.14 memory and actual Spanner adapter over transaction fake; no real Spanner/Neo4j or CI3.12 proof, no human usability or live reasoning acceptance. Neo4j was inspected in earlier reviews, not exercised. Required broad/latest lookup variants are unsupported; optional empty results retain prior meaning. Business ordering requires an explicit trusted producer; guarded reversed lifecycle sequences may remain incomplete pending explicit retry. No automatic migration, graph activation or cutover is supplied. Recorded lows remain open. Grouped issues36/87 remain open for residual work and real-backend gates.

The next proposed batch is operator/workbench continuity (starting with export preview/download persistence #101), followed by tenant safeguards, retrieval contracts/correctness, selectable reranking and separate rollout/cross-domain work. Those are outside this five-slice goal.
