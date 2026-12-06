# Wave 1 second review: accept

**Verdict: accept.** B1–B4 are each closed on the supplied evidence, and no correction is essential before wave close. This covers the synthetic candidate scope only; it is not business-owner or runtime signoff.

## B1–B4

| # | Result | Evidence |
|---|---|---|
| B1 | Closed, with one weakness | `domain-boundaries.json` gives one reconciled owner, family list and seam per domain. Every L2 in `top-down.md` now renders included work, a role and source roster, and a boundary. The weakness is that the L2 boundary is the domain seam repeated verbatim, so no sub-domain has its own in/out line. |
| B2 | Closed | The ledger has a row for all 194 items, 61 source sub-domains and 132 legacy IDs. The script reads it and asserts that each ID appears exactly once, in both the ledger and the catalogue. I spot-checked that the 15 inventory merges and 8 legacy aliases match the catalogue, and that all 28 Neon sub-domain destinations match where their items landed. The earlier "compare separately" contradiction is gone, and N3.4.2 is no longer merged. |
| B3 | Closed | Every task carries `business_owner` inherited from its capability, rendered as "Candidate accountable role". I counted seven cross-domain legacy tasks in the catalogue, matching the seven named in `dispositions.md`. SEC-ACC-04b is explicitly kept under Security. |
| B4 | Closed | All seven dropped parts now have an add decision with source attribution: C03 tax filing, C11 and C12 workforce and QA, C13 recovery exercises, C10 supplier security, C07 legal holds, C08 endpoint, C06 equity. |

My round-one disclosure now has a recorded answer: reuse of the Fable sub-domain headings is marked provisional and open to owner revision.

## Carry forward (not blocking)

1. **Inherited source lines on new capabilities.** The 16 editorial capabilities copy the role and lifecycle of the Neon sub-domain they came from. Statutory tax filing therefore shows a budgeting lifecycle, workforce planning an article lifecycle, recovery exercises a postmortem lifecycle, and onboarding the Deal Desk. The three new L2 areas render these as their "accountable roles", which contradicts the capability-level owner.
2. **Performer roles as owners.** Owners parsed from role strings name performers or pairs ("requester and buyer", "support agent", "engineers", "Treasurer or tax lead" for audit evidence). They are acceptable as candidates, but each owner should name a single accountable role at signoff.
3. **Templated ledger reasons.** Every row uses one of four stock sentences. The disposition is recorded; the per-row reasoning is not.
4. **Remaining misfits.**
   - HR-EMP-08 (contractor engagement end) fits F3.2.4 better than C05.
   - C05 is becoming a catch-all, since it also holds HR-EMP-01 and HR-EMP-15.
   - N4.1.1's routine provisioning half still sits under emergency access.

## Limits

- I used no tools, so the eight view hashes are unverified.
- The domain views were excerpts truncated mid-task.
- I saw `reconciliation.json` and `catalogue.json` only as flattened dumps.
- I did not see `discovery-items.json`, `discovery-capability-decisions.json` or the legacy catalogue.
- `SHA256SUMS` covers only the discovery inputs, so the ledger has no recorded hash.
