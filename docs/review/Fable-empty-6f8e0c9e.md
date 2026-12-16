**Verdict: pass, no blockers.** This is a static read of the supplied diff only. I didn't run anything, so the 81 tests and the Chrome replay are your results, not mine.

**What holds up**
- **Telemetry:** Rejection takes precedence, then accepted nodes or links give `applied`, otherwise `no_proposals`. Link-only Procurement correctly stays `applied`.
    - In the atomic path, rejected results raise before reaching `pending`, so `generated` with `rejected_proposals` can't occur.
    - In both paths, the outcome is still emitted only after the write succeeds, and authority checks and write-failure handling are unchanged.
- **UI:** The message needs all three of extraction, `generated` and `no_proposals`, so `no_profile` stays a skip. It adds to the result and doesn't hide missing or unexpected facts.
- **Graph semantics:** An empty extraction is still a graph failure when facts were expected. The lower replay counts fit swapping in a candidate with no unexpected facts.
- **Accessibility:** The explanation is inline text in the existing paragraph, with no reliance on colour or icons. I see no regression.
- **Evidence:** The test comment and document both say the reason was injected, and that the earlier `applied` is ambiguous. The real trial therefore doesn't prove a live `no_proposals` result.

**Low-severity follow-ups**
1. **Silent drops:** `no_proposals` really means nothing was accepted or rejected. If the parser drops proposals without recording a rejection, such as duplicates or low-confidence items, the label is wrong. That code isn't in the diff, so confirm it.
2. **UI wording:** "Check whether the source states the expected facts" points only at the source, but guidance or the model could also be the cause. Suggested: "Check the source and the extraction guidance."
3. **Mixed packs:** The message doesn't name the pack. Unless `label` already does, it is ambiguous when one pack is empty and another applied.
4. **Replay assertion:** The visible test checks the missing facts, but not that the candidate's overall status is still failed. Add that if it isn't covered elsewhere.
5. **Existing consumers:** Check for dashboards or code that treat `applied` as the only successful extraction reason, since empty runs no longer match.
6. **Traceability:** Add runtime SHA `b364095b` beside the 81-test claim in `slice-3.md`, and Workbench SHA `6f8e0c9e` beside the Chrome result.

None of these needs another paid run. Staging and live-provider `no_proposals` behaviour remain unverified.
