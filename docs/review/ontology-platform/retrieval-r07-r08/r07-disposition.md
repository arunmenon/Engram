# R07 first review disposition

Fable reviewed 86836a24, returned REVISE, reported USD 1.756088. Correction 23ce5641 is under verification.

1. A local model cache permission error is operational. Re-raise Engram TenantAuthorizationError and RuntimeFencedError. Exercise both a denied local file and stale tenant authority.
2. At startup load the local model once without network downloads and mark it unavailable if its cache is absent. Document preloading and test provider wiring.
3. Classify before embedding so local CPU or cold model work cannot consume external provider time.
4. HyDE already forwarded its configured retry count. The API sets zero. Test the actual completion arguments for HyDE and intent with a mock transport.
5. Document tenant-only external support and migration from previously enabled classification. Log disabled operations and invalid unbound configuration.
6. Generic subgraph owns the two outbound model calls. Context and lineage only use local embeddings. Artifacts use graph reads. Simulation remains an open #121 item.
7. Existing production require_api_key already requires the bound api role. Keep the same check even in separately mounted generic retrieval.
8. Surface actual classifier success, timeout and unavailability to the engine. Distinguish oversized input. Keep diagnostics free of provider payloads.
9. Preserve fingerprints for pre-policy tenant bindings and tolerate missing legacy query configuration.

Final acceptance requires the reviewed correction's exact hosted and focused checks.
