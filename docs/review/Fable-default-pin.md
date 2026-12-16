**Verdict: changes requested.** This was a diff-only review; I ran nothing.

**Blockers**
1. `tenancy.py:119`: sorting packs by name discards composition order, but the contract requires ordered pack IDs. Reordered packs would share a digest. Preserve order, or prove it cannot affect rendering. Add explicit pack versions.
2. `tenancy.py:113`: template versions are literals, disconnected from the templates. A template edit without a version or `engine_revision` change still passes the pin. Hash the template and renderer content, or source versions from the template modules.
3. `tenancy.py:125`: RFC 8785 serialization also runs for unpinned tenants. Non-finite floats or integers beyond ±(2^53−1) would raise there, potentially breaking previously loadable tenants. Handle this without blocking unpinned startup, and wrap pinned failures in `TenantConfigurationError`.

**Confirm before closing**
- `tenancy.py:121`: the whole `llm` policy is hashed. Exclude any credentials; otherwise rotation breaks pins.
- Both API and worker must construct `TenantBinding`; any bypass silently ignores the pin.
- One tenant's rejection must not stop healthy tenants.

**Single-domain assumptions**
No PDLC-only logic is visible. However, both domains are tested only as single packs, so composition is unproven. Finance is untested.

**Residual risks**
- Pinning changes `bundle_digest`, so check the effect on existing backlog and stored bindings.
- Including `engine_revision` means releases that change it require re-pinning.
- `settings.py:328`: the environment pin may apply process-wide.
- Legacy hash parity is reported but not asserted in the added tests. Add golden digests, plus pack, template, model and order mutations.

The error text exposes no sensitive values. Rendering, overrides, revocation and live acceptance remain unproven.
