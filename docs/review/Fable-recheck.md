## Verdict: design approved, #199 runtime work may start

The revised contract closes initial blockers 1-6. Blocker 7 is closed in principle, with one mapping outstanding.

## Residual blockers

**Before the #199 runtime checkpoint**
1. **Revocation timing:** rule 1 quarantines revoked bindings but doesn't say when revocation is checked. Require a recheck immediately before each model call and graph commit, and define the outcome for partially written runs.
2. **Parity versus encoding:** rule 6's structured encoding could change default requests. State that it applies only to overrides, so requests without overrides stay byte-identical.
3. **Version retention:** draining and rollback rely on retained manifests, templates and renderers. Define the minimum retention period, and refuse activation or restoration if any pinned component is unavailable.

**Before #198 approvals**

4. **Approver mapping:** name the existing permission that represents the tenant prompt approver. If none exists, approvals stay disabled until one is authorized.

## Not design blockers

Sandbox Spanner evidence and the staging digest match remain live gates. Both issues stay open until those are proven.
