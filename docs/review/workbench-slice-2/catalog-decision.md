# Which packs can I reuse?

**Recommendation for #204.** Offer curated, versioned platform templates and, once tenant authorization exists, the active tenant’s own private versions. Keep selection optional. Approval, export and deployment do not grant sharing rights. Defer public and cross-tenant publishing. This decision proposal changes no permissions or packaged files.

| Option | First use and discovery | Privacy, maintenance and upgrades |
|---|---|---|
| Only my tenant | Empty start, no examples to discover | Fewest sharing rules, duplicated modeling and maintenance for every tenant |
| Curated library plus private work | A short common list and a separate section for reusable local work | Platform owns template updates. Tenants own pinned derivatives. Requires a real tenant boundary and upgrade review |
| Also allow sharing between tenants | More choices, harder to identify authoritative versions | Requires grant management, review, sanitization, transitive access checks and revocation policy. No current onboarding need justifies it |

## Where the existing boundary ends

The packaged catalog scans built-in and Workbench pack directories and loads each entry. A new file in either directory can change visibility for every operator. The current catalog contains CRM 1.0.0 and PDLC 2.1.0. Neither saving a draft nor approving it writes to those directories. In the current API a bearer credential maps to an operator. Store.list and Store.get use the owner and, for a single draft, the draft ID. There is no independent active tenant in those queries. A draft name or environment cannot establish tenant identity.

On local SQLite and the FastAPI app, the same synthetic Incident draft was paired separately with CRM and PDLC. For each, two logins mapped to one owner saw the same draft and dependency in its preview. A different owner saw the identical public catalog, an empty listing, and indistinguishable 404 responses for missing and inaccessible draft, evidence, guidance, export and handoff URLs. Trying to select the private name as a template returned 422. These are access probes with a synthetic dependency, not successful compilation of the private derivative. Reproduce with `PYTHONPATH=src:scripts python -m pytest -q tests/unit/test_workbench_{visibility,catalog}.py` in a shell with brace expansion. No private catalog, tenant switch, curator or sharing API exists today. Their enforcement remains an implementation gate.

## Proposed server policy

Assume a verified active tenant and operator membership with the named action. Otherwise deny. A new tenant must be provisioned before it can own private artifacts. The platform library is visible to authenticated eligible tenants only.

| Acting as | Resource | List and search | Direct read, preview and dependency names | Export | Reuse | Derive |
|---|---|---|---|---|---|---|
| New tenant editor | Active platform template | Yes | Yes | Public template only with export right | Yes | Into current tenant |
| Tenant A editor | A’s approved private version | Yes | Yes | With export right | Yes | Into A |
| Tenant A author | A’s unapproved draft | With draft right | With draft right | Draft preview only with export right | No | No |
| Tenant B | A’s version or draft | No | No | No | No | No |
| Operator for A and B acting as B | A’s work | No | No | No | No | No |
| Platform curator | Curated template | Yes | Yes | Reviewed template | In test workspace | New curated version after review |
| Platform curator alone | Any tenant work | No | No | No | No | No |

Resolve membership from authenticated server state for every action. Key records and caches by tenant, artifact, immutable version and permission scope. Filter before counts, suggestions, pagination and search. Validate the entire dependency closure before returning metadata or computing a preview. Hide even names, hashes and counts of inaccessible resources. Return the same missing response as for an unknown ID. Reject cycles and dependencies from a broader audience onto a narrower one. Recheck authorization on background work, export and download. Clear client caches, recovery and outstanding requests on tenant switch. Quarantine legacy unbound drafts until ownership is proven. Keep owner authorization on those drafts during migration.

**Release tests.** Exercise every row through list, search, direct ID, dependency preview, export, reuse and derive. Try tenant switching while a preview is pending, a stale bookmark, a revoked membership, a hidden transitive dependency and an export with a guessed version. Assert no private metadata in responses, cached views or errors. Check actions independently for read-only and export-disabled roles. These future tests must pass before enabling private discovery.

## Setup mockup

Always show this section below the goal. Keep optional roots in Advanced. Show at most three matches per section with a count and a keyboard-accessible “Show all” action. Search within authorized results only. On narrow displays stack version and ownership below the name. Keep selected items visible while filtering.

```text
Reuse existing ontology packs (optional)
Start from scratch by leaving these unchecked.
[ Search by name or business area                 ]

Platform templates
[ ] CRM      1.0.0   Accounts, contacts and deals
[ ] PDLC     2.1.0   Tickets, changes and incidents

Private to Tenant A
[ ] Regional sales   3   Based on CRM 1.0.0

Selected 0                         [ Continue ]
```

Until binding exists, omit the private section. For a newly bound tenant with no versions, show “No saved packs in this tenant yet.” Selecting CRM reveals “Use unchanged” by default and “Customize for this tenant” when available. Show dependencies and the exact inherited version before confirmation. Never preselect a pack.

## Two journeys and lifecycle

A chooses CRM 1.0.0 and adjusts a deal rule. Pin base name, version, content digest and resolved dependency digests. A owns its reviewed differences, effective definition and test evidence. Resolve one definition per type. B starts fresh and sees CRM 1.0.0 without A’s regional name, rule, documents or usage counts. The same administrator switching back to A can reopen its version. A group within that pack (#200) inherits pack privacy.

A later template release offers a comparison of the pinned base, local changes and candidate base. A conflict blocks adoption until reviewed and retested. Reset creates a new draft. Prior approvals stay immutable. Withdrawal hides a template from new selection and derivation. Keep existing pins available for authorized reproducibility unless a security revocation requires quarantining affected versions and blocking use pending remediation. Never silently repoint or delete a derivative.

If sharing becomes necessary, require tenant owner opt-in for an exact version and audience, independent curator approval, and a separately built sanitized copy. Exclude tenant events, examples, evidence, prompts, credentials, identifiers and internal rules. Review transitive dependencies and re-identification risk. Log grants and withdrawals. Do not assume already exported copies can be recalled.

## Finance feasibility

The local evaluation fixture referenced by #204 is outside this integration checkout. No fixture is copied into the catalog. Using load_registry with builtin_packs=[] and a temporary search directory, request finance after copying only finance.pack.yaml from the pinned directory. Expect missing procure. Add procure.pack.yaml and repeat. Expect missing hr. With hr.pack.yaml available, expect core 1.1.0 plus hr, procure and finance 1.0.0, with PurchaseOrder owned by procure. All three results were observed. Finance references procure:PurchaseOrder for an invoice link. A naive catalog addition could break the whole capabilities request because entries loads every advertised pack.

Prefer a new standalone, platform-maintained invoice starter with core only, finance-domain review and synthetic records. Start with invoice identity, currency and amounts. Test an invoice with a valid identifier, an invalid amount, repeated delivery and a missing key. Keep the purchase-order link in an optional integration pack, with disclosed versioned Procurement dependencies and checks for missing or ambiguous endpoints. An explicit full bundle is viable for a customer needing that workflow but adds HR ownership, upgrade and visibility obligations. Before listing either, validate contracts, identifiers, compatibility with CRM and PDLC, isolated projection, retrieval, export/reload and permission checks. Decide the business owner, currency semantics and support policy before packaging. No Finance release is proposed here.

## Delivery order

1. Keep curated templates only. #201 intake stays optional. Expose the compact template picker and stable pins in #202. #200 handles document grouping separately.
2. Establish verified tenant membership, scoped storage and isolation tests before exposing prior private work. #202 can validate draft-local changes without offering a tenant-wide library. Reuse #87 impact checks and keep #197 activation separate.
3. Evaluate a standalone Finance starter with an assigned owner. Revisit sharing only with a concrete use case and approved withdrawal rules.

### Follow-up checks for implementation

Use tenant-qualified internal identities and reserve platform names. Two tenants may choose the same private display name independently. Never report a conflict from another tenant. A system job can locate revoked base digests and notify affected tenants privately without giving curators a list of derivatives. Check a changed identity key and a PDLC state removal against existing records before allowing an upgrade.
