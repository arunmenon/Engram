# #202 · Reuse and customize inherited pack rules

In progress · pillars 1, 5, 8. Based on #204 ([PR 207](https://github.com/arunmenon/Engram/pull/207)) and the #200 decision to keep one compiled pack and separate review metadata. #87 handles broader compatibility analysis and #197 owns activation. Preserve guided intake and settled decisions from #201 and #203.

Choose explicit, version-pinned field changes. Compile a private copy in each isolated composition directory. Keep one owner for every type. Only allow tightening optional event fields. Identity, relationship, lifecycle and destructive rule edits require separate migration analysis. Preserve unchanged composition for legacy drafts. The existing owner authorization protects drafts. No cross-tenant catalog listing or new tenant authority is implied.

## Expected outcomes before running tests

- [ ] With CRM 1.0.0, requiring industry rejects an account with only account_id for A. B and a reset A accept the same input. Supplying industry succeeds for A. A missing account_id always fails.
- [ ] Preserve catalog bytes. Incident and PDLC both define Incident and AFFECTS. The first check correctly rejected this combination. Preserve that negative test. Compose Payments with CRM and PDLC and keep one Account definition. Reject unknown fields, identity rewrites, duplicates and base drift including same-version edits.
- [ ] Test owner separation, export, reload, exact reviewed changes and effective identity. A changed catalog must not silently revise the approved artifact.
- [ ] Verify browser review and reset, rerun regressions and obtain independent Fable review. Live and human verification pending.
