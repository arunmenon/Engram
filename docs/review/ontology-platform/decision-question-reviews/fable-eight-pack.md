**Verdict: request changes.** The fixture is a sound sketch, but it cannot be built or proven as written: ownership, identity and lifecycle are unspecified, and several pass criteria rest on capabilities the text does not demonstrate.

## Confirmed plan gaps

1. **Link ownership.** Six cross-pack links are declared, but no pack owns them and no dependency direction or versioning rule is given.
2. **Identity.** Supplier vs vendor, account vs customer, and employee vs principal vs approver have no canonical owner or key format. "Principal" names both a Security record and a test subject.
3. **Business realism.** The switches example needs a Procurement–Incident link that is not among the six. Finance and Security have one link each, HR is only a link target, and there is no ticket-to-account or invoice-to-supplier link.
4. **Isolation confound.** The second tenant changes both tenant and bundle, so a pass cannot be attributed. "Several tenants" is mentioned but only two are defined.
5. **Permission semantics.** The plan does not say what a restricted principal sees when traversing approval → employee: nothing, the link, or a redacted endpoint.
6. **Lifecycle.** The freeze order between packs, seeds and questions is undefined. Four new packs authored alongside questions leak vocabulary to or against the keyword matcher. There is no reset between the three repetitions and no event-time rule for dated statuses. The memory dependency may persist state across runs.
7. **Eligibility contradiction.** Setup requires all eight packs to pass, yet pending cases are graded separately, and no fallback is stated.
8. **80-case feasibility.** The 20/20 split leaves one holdout family per domain and one or two per link. Four domains have no real users, so the everyday group skews to the legacy packs or to reconstructions.
9. **Spanner proof.** No queries, count reconciliation, absence assertions or consistency wait are specified.

## Unverified capabilities

- Eight packs composing in one tenant (R01 showed the registry plus three).
- Cross-pack typed link declaration, and multi-hop traversal, which the plan itself hedges.
- Per-principal pack or record restriction.
- Eligibility completing (historically pending).
- Whether "adapting" PDLC forks the frozen registry.
- Reprovisioning the sandbox and direct Spanner access.
- Both external candidates accepting identical catalogues and tenant profiles.

## Prioritized changes and acceptance criteria

1. **Capability spike first, using two packs and one link.** Accept when compose, eligibility, ingest, link materialization, restricted-principal denial and a Spanner receipt all pass. If traversal fails, three-domain cases become routing-only before authoring.
2. **Ownership and identity manifest.** Accept when every link has one owning pack, an acyclic dependency graph and a tenant-scoped endpoint key scheme. Each shared entity needs one canonical owner, and the Procurement–Incident link is added or the example dropped.
3. **Split the isolation controls.** Use tenant B with the same bundle and colliding IDs, and tenant C with a reduced bundle. Accept when there are zero cross-tenant rows or citations and unavailable domains are absent from choices, for every candidate.
4. **Freeze order.** Freeze pack hashes, then independent question authoring, then seeds, then labels. Pack authors are distinct from question authors. Accept when timestamps in the manifest prove the order.
5. **Deterministic lifecycle.** Use idempotent ingest and reprovision or snapshot for each repetition. Accept when Spanner state hashes are identical before each run and events, records and links reconcile.
6. **Spanner proof pack.** Store the queries, read timestamp and result hash. Accept when each pack returns its seeded record, six links resolve both endpoints with source evidence, unlinked controls return zero edges, and every row carries the tenant key.
7. **Reporting limits.** Treat per-pack and per-link holdout results as descriptive only. Publish the legacy-versus-new-pack share of the everyday group.
8. **Eligibility gate.** Accept only when all eight pass, or relabel the run as a degraded profile and never mix the two.
