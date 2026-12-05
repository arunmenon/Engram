# Retrieval baseline for the next slices

Edition 1 freezes the 2026-12-01 Spanner run on d7278342. From the repository root run `shasum -a 256 -c docs/review/ontology-platform/r01-baseline.sha256` against the retained local evidence. The manifest pins original and normalized inputs, mappings, runner, questions, expected evidence and recorded outputs. The sandbox was released. Exact response timestamps and latency will vary on replay.

The 500 accepted events span 60 sessions. All 40 turns ran on the artifact route. The generic route requires a session and ran 28. The remaining 12 had no session and were skipped on the generic route. The five follow-ups are included in the 40. Each ran without history. Compare routes only on their 28 shared turns. The raw files live under output/review/retrieval-r01-samples-neon; another checkout needs those retained files and sandbox access to repeat the run. No embedding provider or LLM ran. The delivery evaluation retrieved changes 71–74 for PAY-341, where only 71 was expected. This kept the bundle evaluation pending. The two passing cross-pack evaluation questions supplied an explicit intent. The API questions used discovery. Distinguish these conditions in subsequent comparisons.

## Route decision for baseline comparisons

Preserve the observed generic route with a single blended plan. The artifact route likewise blends edge weights while one dominant intent determines direction and depth. Treat per-intent plans as a separately measured candidate for issue 94. Do not infer that either route decomposed a question from the presence of matching records. R09 is planned to detect the required domains and flag ambiguous, cross-domain or unmatched questions. R10 is planned to exercise single-domain containment. Cross-domain execution needs its own design decision.

## Two questions scored by part

The following readings use the saved artifact API responses. Neither question supplied a session for the generic endpoint. An evidence hit means the expected source event appears in returned node provenance. Readable values and generated answer quality are separate measurements.

| Turn | Requested fact | Expected evidence | Observed |
|---|---|---|---|
| sa-022 | Who owns the sales handoff? | HO-SAL-910, owner ae-west-ent-04, event 8dd8490d | Owner and handoff evidence absent |
| sa-022 | When is PO-910 approved for delivery? | Approval 63376ca9, date 2026-12-10 | Date and evidence returned |
| conv-01-t2 | Did the east checkout tests eventually pass? | Run 4202, success, event 055f63ef | Supporting event returned |
| conv-01-t2 | Was the change linked to an incident? | Handoff a92a6ef5 and incident opening 55bafd5d, INC-901 | The hotfix body explicitly references PR 42 and INC-901. Zero graph edges were returned and neither expected source event is in returned node provenance. Relationship proof remains unverified |

## Eight additional recognition checks for R09 and R10

The follow-up itself named east checkout but omitted PR 42. How the engine resolved that reference is unknown.

These eight prompts are non-independent development cases derived from known fixtures. Freeze labels before running them. Keep these outside the baseline 40 and outside the later blind ranking comparison. Each pair preserves a subject and adds a second domain. Grade the predicted domain set exactly. For single-domain execution also inspect traversed edge and record types. For cross-domain recognition expect a flag; answering both parts is a separate capability.

| Single-domain control | Cross-domain variant | Expected domain sets |
|---|---|---|
| Who owns the sales handoff for DEAL-910? | Who owns the sales handoff for DEAL-910 and what delivery date did procurement approve for PO-910? | Sales → sales + procurement |
| Which check eventually passed for east checkout PR 42? | Which check eventually passed for east checkout PR 42 and which incident followed the deployment? | Delivery → delivery + incident |
| Why did procurement approve PO-905? Use only the purchase approval note. | Why did procurement approve PO-905 according to its approval note, and what was the confirmed cause of INC-902? | Procurement → procurement + incident |
| Which account owns DEAL-915? | Which account owns DEAL-915 and what was the review verdict on its linked software change? | Sales → sales + delivery |

For R11–R16 reserve independently authored questions and relevance judgments before tuning. Keep a separate access-controlled set for blind comparison. Compare the same eligible candidate lists across rankers. Missing evidence at candidate generation belongs upstream of reranking.

## Reuse limits and review disposition

Both reviewers requested revisions to the initial freeze note. This edition incorporates the route coverage, paired wording, and separate limits for evidence scoring and replay. Independent re-acceptance remains open.

The artifact route included all required source event IDs for 12/30 answerable turns; 18 missed at least one. The generic route included all required IDs for 26/26 answerable turns with a session. Across all eligible turns, 7 artifact responses and 6 generic responses included an explicitly forbidden distractor. The five ambiguous and five unsupported turns have no adjudicated answer-quality verdict. PAY-341 is a failed precision check (one correct and three extra changes); rerun after the exact-ID fix. Preserve the observed pending gate.

For planned R09 also ask “Which team owns 42?” without a domain (ambiguous), and “What was yesterday’s rainfall?” (unmatched). For the procurement-only control R10 should allow the R01Order starting record and exclude R01Incident, R01Deal, Change, JUSTIFIED_BY and LINKED_CHANGE from business traversal. Trace provenance separately. For the sales-only account question allow R01Deal and its account field; exclude the same cross-pack edge types and purchase, incident and change nodes. The sales handoff is a generic event mapped under the sales test pack; record the supporting handoff type explicitly. For the delivery-only control allow Change, TestRun and TestCase and the PDLC relationships connecting them. Pin the concrete edge allowlist from the active PDLC schema before implementing R10.

Generic route coverage by turn (artifact ran every row):

- Both routes: sa-001, sa-002, sa-003, sa-004, sa-005, sa-006, sa-007, sa-009, sa-010, sa-011, sa-012, sa-013, sa-014, sa-015, sa-016, sa-017, sa-018, sa-019, sa-020, sa-021, sa-027, conv-02-t1, conv-02-t2, conv-03-t1, conv-03-t2, conv-04-t1, conv-05-t1, conv-05-t2.
- Artifact only, missing session: sa-008, sa-022, sa-023, sa-024, sa-025, sa-026, sa-028, sa-029, sa-030, conv-01-t1, conv-01-t2, conv-04-t2.
