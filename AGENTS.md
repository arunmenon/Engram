## Cross-pack verification

For every ontology or Workbench slice, name the affected product flow and the claim under review. For shared behavior, run the same focused scenario with at least two packs from different business domains. Choose a second pack whose identities, relationships, or event patterns could expose an assumption in the first. Two tenants using one pack verify tenant isolation and count as one domain.

Write down the expected answer or state for each pack before running the check. Include a plausible wrong result the check must catch. For a pack-specific change, verify the changed behavior in its own pack and use a second pack as a regression control. When the change concerns relationships across packs, exercise that relationship in a composed tenant bundle as well.

Give every reviewer the pack names, why they differ, the exact scenario, expected and observed results, backend, and tested commit. Ask reviewers to identify any assumption that held for only one domain. Report the outcome per pack. A broad multi-pack suite supplements the focused checks. If a second pack or a required backend is unavailable, record the missing evidence and leave cross-pack verification open.
