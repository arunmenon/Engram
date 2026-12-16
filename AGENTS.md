## Cross-pack verification

Apply this rule across all eight Engram review pillars: pack definition and composition, ingestion and projection, retrieval and evaluation, agent authoring, Workbench and tenant workflows, sandbox and storage isolation, shared architecture and maintainability, and onboarding and upgrades.

For each slice, name the affected product flow and the claim under review. For shared behavior, run the same focused scenario with at least two packs from different business domains. Choose a second pack whose identities, relationships, or event patterns could expose an assumption in the first. Two tenants using one pack verify tenant isolation and count as one domain.

Select from Software Delivery (PDLC), Procurement, Sales, and Incident Operations. Include Finance/Payments where a verified fixture exists for the scenario, and identify the backend used. Record why the chosen domains exercise different assumptions.

Write down the expected answer or state for each pack before running the check. Include a plausible wrong result the check must catch. For a pack-specific change, verify the changed behavior in its own pack and use a second pack as a regression control. When the change concerns relationships across packs, exercise that relationship in a composed tenant bundle as well.

Give every reviewer the pack names, why they differ, the exact scenario, expected and observed results, backend, and tested commit. Ask reviewers to identify any assumption that held for only one domain. Report the outcome per pack. When a change affects every pack, also run the broad regression suite across all available packs and list the packs exercised. If a second pack or a required backend is unavailable, record the missing evidence and leave cross-pack verification open.

For each slice whose product flow reads or writes Spanner, run the focused scenarios for both packs against hosted Spanner on the candidate application code. Use isolated test data and confirm cleanup. Record the entry point exercised so an adapter check, a retriever check, and an API or browser walkthrough can be distinguished. Until the relevant hosted checks pass, keep Spanner acceptance open.

For traversal performance claims, record graph sizes, links per starting record, direction, requested relationship types, result limits, competing traffic, storage calls and rows returned to the application. Measure latency distributions on representative workloads. A small correctness run supports claims about that fixture only.
