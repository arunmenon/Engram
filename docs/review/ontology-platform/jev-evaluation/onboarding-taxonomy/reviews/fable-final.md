# Audit verdict: eight-domain onboarding taxonomy (final draft)

**Verdict: conditional handoff.** The draft is fit to hand off as a discovery and gap catalogue with frozen pack evidence and narrow route receipts. It is not fit to hand off as job-to-route bindings or as a list of usable tasks until blockers 1–6 below are fixed. I worked only from the pasted material, with no tools or file edits.

## What checks out

- **Counts:** 99 + 8 − 16 + 37 = 128. The trees, the owner-review table and `catalogue.json` each give 17/16/16/18/14/15/16/16 per domain.
- **Fingerprints:** every pack hash in `catalogue.json` and `declared-routes.json` matches the pack evidence. The seven cross-pack edge writers and their seed and target keys match, and the 12 intent IDs are correct.
- **Status honesty:** all 128 jobs carry `owner_validation: pending`, `whole_job_hosted_verification: unverified` and `runtime_default: discovery only`. No job is claimed as fully answerable.
- **Runtime claims:** the README and `hosted-findings.md` agree with `route-observations.json`, including the two wording failures.

## Blockers (most consequential first)

**1. Job↔route references are broken in both directions.** `declared-routes.json` still names five pre-split parents that are no longer leaves, and omits three bindings the catalogue asserts.

| Route | Stale in routes file | Catalogue binds instead |
|---|---|---|
| `procure:approval` | `PRC-PO-02`, `PRC-PO-11` | `PRC-PO-02b`, `PRC-PO-11a`, plus `PRC-PO-13` (missing) |
| `security:access_holder` | none | `SEC-ACC-12` missing |
| `support:escalation` | `SUP-TKT-06` | `SUP-TKT-06a` |
| `sales:commitment_delivery` | `SLS-DL-09` | `SLS-DL-09a` |
| `pdlc:trace` | none | `SWD-REL-05a` missing |
| `pdlc:completeness`, `pdlc:preflight` | `SWD-REL-05` | `SWD-REL-05b` |

The verifier evidently does not check that job IDs exist. Add a gate: every route job must be a catalogue leaf, and every `partial_routes` entry must appear in the route's job list.

**2. Eleven bindings attach a route, and its receipts, to a job the route cannot serve.** Several contradict the job's own `forbidden_evidence`.

- **`SWD-REL-04` → `pdlc:impact`:** `DEPENDS_ON`, `OWNED_BY` and `CONSTRAINS` have no writers, and the tested path (Incident → AFFECTS → Component) is irrelevant to blocked work. Rebind to `pdlc:completeness` (REVIEWS) for the unreviewed-PR slice only and downgrade from "declared subtask". The tested impact path then has no owning job, so record it as unused or bind it to an incident job.
- **`SWD-REL-10` → `pdlc:status`:** spec currency says nothing about production state on a date. Remove.
- **`SUP-TKT-04` → `support:escalation`:** the job is about engineering bugs and the route reaches incidents. Remove.
- **`SLS-DL-04` → `sales:commitment_delivery`:** the job asks what was promised and the route returns the fulfilling release. Replace with a direct `SalesCommitment(commitment_id)` lookup.
- **`SEC-ACC-01`, `-02`, `-12` → `security:access_holder`:** the jobs start from an employee, a resource or a time window, but the route seeds only on `grant_id` and no inbound traversal is declared. Relabel as a gap, with the route usable only once a grant ID is known.
- **`PRC-PO-02b` → `procure:approval`:** before approval there is no Approval record to seed from. The usable step is a direct `Employee.employment_status` lookup.
- **`INC-OPS-02`:** `starting_record` is `pdlc:Component`, but the bound route seeds on `R01Incident(scope, incident_key)`. List these as two variants, the Component one proposed and untested.
- **`INC-OPS-12`:** an association route is bound to a causation-share job. Relabel as a gap; `confirmed_root_cause` is the only causal field.
- **`SWD-REL-05a` → `pdlc:trace`:** the receipt tested Requirement → Spec, not Release → INCLUDES → Change. Releases exist only after `pdlc.release.published`, so candidate contents are a gap.

Receipts need to be recorded per variant (seed type, edge, wording) with pass or fail. The catalogue currently lists four receipt files for `procure:approval` and `finance:invoice_order` without showing that two of them failed.

**3. The coverage field does not follow the authoring contract and tracks authorship, not evidence.** The contract defines six outcomes; the catalogue uses eight different labels.

| Label | Jobs | Used by |
|---|---|---|
| unsupported | 62 | originals only |
| gap | 21 | splits only |
| handoff | 19 | originals and splits |
| whole-job gap | 8 | additions only |
| partial | 7 | splits only |
| declared subtask | 5 | originals only |
| clarify | 3 | originals only |
| partial record evidence | 3 | originals only |

- **No direct lookups:** no job is marked "direct record lookup". `HR-EMP-01` is "unsupported" although the contract and the transfer check use its status question as the model direct lookup. Split it into status (direct) and worker type or manager (gap; the manager part duplicates `HR-EMP-02a`).
- **Inconsistent partials:** `SLS-DL-01`, `HR-EMP-06`, `PRC-PO-04`, `PRC-PO-05` and `PRC-PO-08` have a starting record and partial fields but are "unsupported". `INC-OPS-01`, `-07` and `-10` are in the same position and are labelled "partial record evidence".
- **Dead-end handoffs:** "handoff" often points at a source that does not exist or cannot answer. Examples are `HR-EMP-02b`, `PRC-PO-11b`, `INC-OPS-05b`, `INC-OPS-06a`, `SEC-ACC-04b`, `SLS-DL-09b`, and `SLS-DL-09c` (whose target `SUP-TKT-07` is itself unsupported). Require a named target and its ability to answer, otherwise mark as a gap.
- **Three record shapes:** `required_evidence` is a string in 120 entries and a list in 8, and it means "what exists" in originals but "what is needed" in splits. Splits have no `starting_record` or caller scope. Capability strings mix "C1." prefixes with bare names, which would duplicate groups.

**4. Cross-domain authorization is specified but not gated.** All seven tested edges cross packs, two of them into HR. Every route carries the same boilerplate `permission` string, and no entry has the per-field visibility statement the contract requires. Every hosted run used a principal with full access, so the denied-caller rule has no test. In the transfer exercise, 2 of 6 cards leaked a target key, and the amended contract was not re-run. Add a denied-principal test per cross-pack route and re-run the transfer check.

**5. Two routes fail on paraphrase and have no fallback.** `procure:approval` and `finance:invoice_order` failed both reworded runs. No explicit seed-and-intent control exists for them. `PRC-PO-02b`, `PRC-PO-11a`, `PRC-PO-13`, `FIN-AP-04` and `FIN-AP-05` depend on them, and the README walkthrough leads with these two without the caveat. `sales:dealchange`, `pdlc:trace` and `pdlc:status` have one wording each; impact, preflight and completeness have no natural-language test.

**6. `INC-OPS-04` was rewritten only at the title and question.** Its evidence, assessment, forbidden evidence and `starting_record` (`pdlc:Release`) still describe the old rollback-decision and break-glass job. Rebase it on `R01Incident(scope, incident_key)` free-text fields and state that no structured mitigation record exists.

## Coverage and ownership gaps

- **Historical PO approver authority has no leaf.** It is the README's flagship Procurement follow-up ("Were they allowed to?"), yet `PRC-PO-13` excludes it, `PRC-PO-02a` is the matrix and `02b` is current status. Add it as a gap job.
- **Single-incident root cause has no leaf.** `R01Incident.confirmed_root_cause` and `resolution_summary` support it directly. Raise it with the owner.
- **Customer contract and SLA terms still have no owning job.** `SUP-TKT-02`, `INC-OPS-06a` and `SLS-DL-02` all need them.
- **Cross-domain split children sit in the wrong tree.** `HR-EMP-02b`, `HR-EMP-09b`, `SEC-ACC-04b` and `SLS-DL-09b/c` remain under the original domain's tree and pack hash. Add owner and consumer domains and pin the bundle hash.
- **`SLS-DL-09c` duplicates `SUP-TKT-07`.** The merge recommendation is unresolved.
- **`SEC-ACC-05` still asks about deploying code,** which the seam ruling gave to `SWD-REL-06`.
- **`HR-EMP-06` still solicits "involuntary urgency",** which its own `restricted_evidence` excludes.
- **The review summary says 19 splits** but enumerates and implements 16. Confirm the count in the reconciliation.

## Agent guidance: grounded answers and honest gaps

The per-job `forbidden_evidence`, the abstain default and the association-versus-causation rules are sound. These gaps would produce wrong answers:

- **Identifiers only:** `hr:Employee` has no name field, so "who" answers are employee IDs.
- **Untyped dates:** every pack date outside pdlc is a string, and upserts overwrite. Answers should say "recorded status X effective D", not "currently".
- **No deployer field:** `SWD-REL-13` and the additions table say to "verify" the deployer, but `Deployment` has no actor field. State it as absent.
- **Review false positives:** `pdlc.change.committed` writes Review nodes, but only `pdlc.change.reviewed` writes `REVIEWS`. `missing_links` may flag git-reviewed changes as unreviewed (`SWD-REL-03`, `-05b`).
- **No time window on changes:** `Change` has no merge timestamp, so questions like "unreviewed merges last week" cannot be bounded.
- **Supersession unsupported:** `SUPERSEDES`, `AMENDS` and `CONTRADICTS` have no writers, yet the `pdlc:status` facet relies on "superseding records".
- **Proposed-only nodes:** `Lesson` and `Constraint` have no writers; the evidence shows only an extraction-proposal path for them.
- **Untested outcomes:** dangling cross-pack targets, no-match, partial composite keys and truncation have no hosted case. Dangling targets matter most for `ASSOCIATED_DEPLOYMENT`, whose key depends on an exact `started_at` match.
- **Facet mappings:** these are correctly labelled proposed, and have zero hosted cases.

## Limitations of this audit

- **Unverifiable schema claims:** the catalogue cites details absent from the supplied pack evidence, so I could not confirm them. These include key patterns, lifecycle states, payload-only events, `retain_days:30`, `extends_core_edges`, `text_fields` and `security.requires`.
- **Files not supplied:** `split-evidence.tsv`, `neon-amendments.json` (so no `DISP-nn` decision could be resolved), the original inventory, the receipt JSONs and the grading key.
- **Independence:** the earlier domain review was also produced by Fable, so this audit is independent in context only.
- **Scope:** the tenant is synthetic and owner sign-off is pending. Nothing here establishes that the 128 jobs cover a real working day.