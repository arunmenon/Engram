# Wave Two — what the experiment packs can answer

Both tenants use the same eight ontology definitions and separate tenant data. This wave compares the 319 business tasks in their taxonomies with the records, relationships and event writers declared in the pinned files. The current working assessment is 2 structurally supported, 69 partial and 248 unavailable. These counts describe full business tasks. A pack can answer useful narrower questions within a partial task.

Start with the [two worked examples](worked-lookups.md). The Procurement example shows why knowing who signed an order is only part of the evidence for spending authority. The Finance example shows why a vendor invoice cannot answer a question about an incoming customer payment.

| To examine | Open |
| --- | --- |
| Eight taxonomies from top to bottom | [Ontology, business area, capability and task](hierarchy.json) |
| Individual lookups and gaps | [Task bindings](ontology-bindings-v2.json) |
| Improvements required before broadening the experiment | [Expansion backlog](ontology-expansion-backlog.json) |
| Exact fields, keys, direction and event writers | [Pack index](pack-index.json) and [reverse projection index](reverse-projection-index.json) |
| Tenant setup and historical Spanner evidence | [First tenant](wb-engram-workbench-manifest.json) and [second tenant](tenant-b-20261030-manifest.json) |
| Earlier evidence reused | [Legacy evidence index](prior-evidence-index.json) |

A supported structural lookup means the definitions can represent the necessary evidence. Successful retrieval still depends on source data, the authenticated caller's access and the actual running configuration. Both tenant manifests distinguish prior hosted receipts from current local checks. Proposed changes belong to a new version of the experiment if implemented.

## Reproduce the structural checks

Run from the repository root with Python and PyYAML installed.

```sh
python docs/review/ontology-platform/jev-evaluation/onboarding-taxonomy/verify_delivery.py
python docs/review/ontology-platform/taxonomy-v2-wave-two/verify_wave_two.py
```

Fable accepted revision b2207e7a with nonblocking limits after two rounds. Use the [scoring guide](scoring-guide.md) and [final review](reviews/fable-round-2.json) for downstream decisions. The separate ingestion comparison is tracked under [Pillar 2 issue 177](https://github.com/arunmenon/Engram/issues/177).

## Round-one corrections

A partial rating requires an answerable part of the business question with a written field or link and a complete record key. A related record alone is insufficient. The initial 95 partial ratings were reduced to 69. The two supported lookups still depend on populated fields and caller access. A missing optional root cause remains unknown.

The verifier reconstructs structural lookups against the pinned files. Deliberate corruptions of a field writer, composite key, edge direction and manifest digest each failed this check. Historical hosted experiments do not establish current access or server settings.
