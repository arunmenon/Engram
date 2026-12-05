# Retrieval delivery handoff

PR #164 already contains the R03–R06 changes. All seven changed files from #162 match the integration baseline. The tests and the four individual regression promises are recorded in [regression-gates.json](regression-gates.json).

* **R07, draft #171, 434d0501.** Server policy restricts external retrieval calls. The legacy binding fix prevents a deployment setting from enabling remote calls for a tenant that has no saved policy. The two Fable rounds reviewed earlier commits. Exact-commit independent sign-off is pending. Local suite: 251 passed, 223 skipped. [Hosted comparison](r07-final-hosted.json).
* **R08, draft #172, acc3f789.** The generic API explains whether each channel found results, found nothing, was disabled or failed. The hosted partial-response test returned 14 nodes and disclosed the keyword failure. The typed runtime fence propagated. Controlled adapter failures were injected on a real hosted graph. Fable accepted the combined revision. Local suite: 259 passed, 223 skipped. [Hosted scenarios](r08-hosted-fault-cases.json) and [review](r08-fable-round2.md).

On each final candidate, all 40 artifact and 28 generic answers matched the pinned integration revision on the checks, ordering and citations. Earlier differences between the historical frozen baseline and integration are listed by question in [the baseline delta](frozen-to-integration.json). Neither candidate fixes the existing citation defects.

**Next slice: #170.** When the newest source event lies outside the first neighbour page, Engram can cite an older event with no truncation warning. All 12 targeted examples reproduced across two packs and two leases. Historical citation loss occurs later during selection. Broad text discovery also required more database reads; its timeout rate varied between leases. [Hosted reports](README.md) and [R02 prerequisites](r02-readiness.md).

Four Fable calls cost USD 9.635142. Codex ran the tests, and Fable performed source review. Mid-request permission-to-HTTP mapping, operator diagnostic detail and reverse-channel failure coverage remain follow-ups from the final R08 review. The evidence branch has been pushed, both implementation PRs are drafts, and deployment is outside this delivery.

**Open acceptance items:** independent sign-off for the final R07 legacy correction, and an available second distinct hosted tenant with overlapping IDs. The two isolated lease runs used one physical tenant and each released it successfully.
