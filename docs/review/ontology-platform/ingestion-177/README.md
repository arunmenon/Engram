# What entered the graph during ontology-aware ingestion

Twenty synthetic traces cover ten paired scenarios across two tenants. Each tenant has eight eligible ontologies. We sent the same ten traces twice per tenant through Engram’s batch endpoint on hosted Spanner. The comparison changes which extraction workers inspect a trace. The unassisted run considers every pack subscribed to that event type. In the assisted run Jev can select zero, one or multiple eligible ontologies. Engram keeps the original event.

| Tenant | Extraction run | Expected record IDs found (of 8) | Records with all required fields and citation (of 8) | Invented records | Missing signer links (of 5) | Foreign fixture items |
|---|---|---:|---:|---:|---:|---:|
| A | unassisted | 8 | 6 | 6 | 4 | 0 |
| A | assisted | 8 | 6 | 1 | 4 | 0 |
| B | unassisted | 8 | 5 | 5 | 4 | 0 |
| B | assisted | 8 | 5 | 1 | 4 | 0 |

## What this means for retrieval

Both assisted runs produced an approval from the question asking whether someone approved a purchase. A question can name the right ontology and still supply no evidence that an approval happened. The worker also rejected proposed signer links. Check the relationship rows and required fields before scoring questions about who signed or when. The structured approval is a positive control. The multi-ontology trace can be checked independently for the approval, invoice, their original source event, and the signer link.

Use [per-question evidence](retrieval-evidence.json) to identify retrievable facts, missing ingestion evidence and false premises. Keep failure cases visible in the denominator. A retrieval test that finds a false approval has exposed an ingestion failure. The experiment measured ingestion only.

## What we recommend

Keep Jev in experiment mode. Next, test an extraction change that requires the source to assert a fact before creating a business record. Start with paired statements and questions across more than one ontology, including vetoed, hypothetical and negated actions. Diagnose the missing signer link independently using a known employee and a second employee who arrives later.

## Reproduction and limits

The as-is projection controls in both tenants accepted nine of ten traces. The API rejected the application notification. The experimental configuration supplies a payload definition and extraction rules. All four matched runs used that same configuration. Where the original packs have no extraction rule, the projection-only control cannot demonstrate how a prose extraction model would behave. The local generator and fixture size limit generalization. Both tenants used the same eight ontologies. The assisted runs scored the trace only after the original event was saved. Tenant A reused ten frozen decisions from its separate hosted routing observation and incurred no repeat Jev charge for them.

The [run instructions](REPRODUCE.md) identify the code and pins. [Comparison metrics](comparison.json) give per-arm model latency and estimated charges. The original receipts include replay snapshots and cleanup. The [recovery check](recovery-result.json) deliberately times out one model call, reconstructs the extraction worker, delivers the employee later and replays the source. The observed final signer link outcome was **missing**. This is a worker restart on Tenant A. Each arm's initial and replay snapshots are graded separately from that recovery check.

[Issue 177](https://github.com/arunmenon/Engram/issues/177) · [Retrieval experiment](https://github.com/arunmenon/Engram/issues/96)

## Original pack behavior

We also enabled every extraction profile in the original packs, using the same local generator as the comparison. Only Software Delivery declared extraction. Each tenant accepted nine events, contained three of the eight expected business records, and acquired an unexpected Software Delivery lesson from the ambiguous observation. Each replay preserved the snapshot. These controls distinguish the effect of enabling Procurement and Finance extraction from the effect of Jev selecting among enabled profiles. [Tenant A](grade-A-as-is.json) · [Tenant B](grade-B-as-is.json)

## Reading the routing comparison

Jev selected exactly the expected ontologies for eight of ten Tenant A traces and nine of ten Tenant B traces. It also selected Sales for Tenant A’s approval question and for the late employee example in both tenants. Sales had no extraction profile in this setup, so those three extra selections produced no Sales records. The grading key correctly treats a question about approval as relevant to Procurement and expects zero approval records from it. Routing alone cannot distinguish an assertion from a question.

There was one generation run per arm. Each unassisted arm made sixteen local generator calls and each assisted arm made six. The eleven versus two unexpected records describe those runs. Fewer opportunities to generate a false record and the model’s generation variability limit attribution. Re-ingesting the same event IDs verified deduplication. The replay never requested independent generations.

Tenant B’s application notification produced an approval that lacked its purchase order number. This accounts for the additional incomplete record in Tenant B. The missing signer persisted after the employee arrived, but the worker also missed signers who were already present. This probe cannot isolate lateness as the cause.

The source ledger contains synthetic data. The published database aliases and database resource names correspond to the experiment environment already identified in the Wave Two baseline. Credentials, live tokens and cloud SDK logs are excluded. Per-run lease identifiers in the final handoff are represented by fingerprints. [Final direct database cleanup check](hosted-final-state.json)

Fable accepted the experiment handoff after two reviews. The second review found no outstanding blocker. Tenant A returned to the frozen state used by its Workbench sandbox pool; Tenant B returned to its original active binding. Both had zero experiment rows at close. [Review verdict](reviews/fable-round-2.json)
