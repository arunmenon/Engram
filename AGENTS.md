## Cross-pack verification

Apply this rule across all eight Engram review pillars: pack definition and composition, ingestion and projection, retrieval and evaluation, agent authoring, Workbench and tenant workflows, sandbox and storage isolation, shared architecture and maintainability, and onboarding and upgrades.

For each slice, name the affected product flow and the claim under review. For shared behavior, run the same focused scenario with at least two packs from different business domains. Choose a second pack whose identities, relationships, or event patterns could expose an assumption in the first. Two tenants using one pack verify tenant isolation and count as one domain.

Select from Software Delivery (PDLC), Procurement, Sales, and Incident Operations. Include Finance/Payments where a verified fixture exists for the scenario, and identify the backend used. Record why the chosen domains exercise different assumptions.

Write down the expected answer or state for each pack before running the check. Include a plausible wrong result the check must catch. For a pack-specific change, verify the changed behavior in its own pack and use a second pack as a regression control. When the change concerns relationships across packs, exercise that relationship in a composed tenant bundle as well.

Give every reviewer the pack names, why they differ, the exact scenario, expected and observed results, backend, and tested commit. Ask reviewers to identify any assumption that held for only one domain. Report the outcome per pack. When a change affects every pack, also run the broad regression suite across all available packs and list the packs exercised. If a second pack or a required backend is unavailable, record the missing evidence and leave cross-pack verification open.

For each slice whose product flow reads or writes Spanner, run the focused scenarios for both packs against hosted Spanner on the candidate application code. Use isolated test data and confirm cleanup. Record the entry point exercised so an adapter check, a retriever check, and an API or browser walkthrough can be distinguished. Until the relevant hosted checks pass, keep Spanner acceptance open.

For traversal performance claims, record graph sizes, links per starting record, direction, requested relationship types, result limits, competing traffic, storage calls and rows returned to the application. Measure latency distributions on representative workloads. A small correctness run supports claims about that fixture only.

## Spanner cost

Passing `tests/conformance/` shows a backend returns the right results. It says nothing about the work done to get them. Apply these rules to every change that reads or writes storage; the full text is `docs/runbooks/spanner-cost-review.md`.

- The database filters, orders and limits. Never read a label or a table and then filter, sort or slice in Python.
- Name the access path of every read: primary key, a named index, or a scan. A limit bounds the output, not the rows examined; state how rows examined grow.
- Every storage operation is a bounded lookup, a paged listing, or an approved bulk operation (rebuild, migration). A new scan outside an approved bulk operation needs an issue number before merge.
- Pack record properties live in one JSON column with no index. A lookup by a pack field examines every record of that label (#167, #252); do not add one silently.
- State the write cost (rows and index entries per event, within `adapters/spanner/commits.py` budgets) and the contention (rows written concurrently, behaviour when the transaction is aborted).
- The memory backend and the emulator are not evidence of Spanner cost. Evidence is a hosted run of the `scripts/engram_*_probe.py` probes. When nothing was measured, write "not measured".
- Every pull request fills in its `## Spanner cost` section. CI checks it for changes under `adapters/`, `ports/`, `retrieval/`, `worker/`, `migration/` and `ontology/rebuild.py`.
