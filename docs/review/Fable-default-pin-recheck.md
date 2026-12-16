**Verdict: approved for the default pin checkpoint only.** I reviewed the diff and ran nothing; the 56 passing tests are your reported evidence.

**Prior blockers: all closed**
1. `tenancy.py:122-129`: preserves registry order and records pack versions and content hashes.
2. `tenancy.py:114-121`: sources template versions from their modules and includes extraction limits.
3. `tenancy.py:137-144`: unrepresentable values leave unpinned tenants loadable. Pinned tenants fail closed with a sanitized error.

**No new blockers**

**Fix next**
- `test_tenant_catalog.py:260-273`: the composed test asserts only rejections. Add a successful composed pin and a reordered-pack rejection.
- Template edits without a `PROMPT_VERSION` or `engine_revision` change still pass. Add golden template hashes, including renderer output.
- Legacy digest parity is reported, not asserted. Add golden digests.
- `pack_extraction.py:67-68`: `PROMPT_VERSION` separates the system-properties comment from its constant.

**Single-domain assumptions**
No domain-specific logic is visible. The overflow test uses only the default configuration, composition covers one order, and Finance is untested.

**Residual risks**
- `tenancy.py:130-133`: the LLM allowlist omits any provider or endpoint setting, and future fields would escape silently.
- `tenancy.py:134-135`: whole `intent` and `hyde` policies are hashed. Confirm they contain no credentials.
- Confirm non-finite floats are not converted to null before hashing.
- `settings.py:328`: an environment pin may apply to every tenant in the process.
- Confirm API and worker both construct `TenantBinding`, and one rejection leaves healthy tenants serving.
- Pinning changes `bundle_digest`, so backlog handling needs proof.

Overrides, rendered requests, revocation, commit fencing and live acceptance remain unproven.
