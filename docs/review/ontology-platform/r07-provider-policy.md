# Search questions stay inside Engram

Engram classifies search questions locally, uses its configured local embedding cache and queries the tenant’s storage. The search API never sends a question to an external AI provider. Older tenant policies and request flags such as `use_hyde` remain readable for compatibility. They cannot enable external classification or query expansion. A missing local embedding model leaves the other search channels available.

This rule applies to retrieval. Ingestion and pack authoring have separate configuration.
