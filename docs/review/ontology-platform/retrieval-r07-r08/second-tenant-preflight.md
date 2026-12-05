# Second tenant preflight

Read-only queries on the authorized hosted database `engram-tenant-b-20261030` found zero rows in Events, GraphNodes and GraphEdges. TenantControl already contained an active binding for tenant `tenant-b-20261030`, binding `binding-b-20261030`, epoch 1. Its stored digest is `sha256:105329f9dcc3aa3190881af672b1b99817cad046cea93df7ed1bb25de536cf3b`. The historical dispatcher verification used a PDLC bundle. Its script references temporary settings and pack paths that are no longer present.

The acceptance fixture uses Incident Operations and Procurement. The approved operation covers synthetic fixture data and its cleanup. Replacing the existing active tenant binding changes persistent configuration. The preflight stopped before ingest, ownership changes or sandbox registration. The two-tenant acceptance check remains open.
