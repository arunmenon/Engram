# Reproduce the hosted ingestion comparison

Use a checkout of this experiment branch, the repository Python environment, an authorized Google Cloud identity, and dedicated empty experiment databases. The two database names and their expected owners are in `hosted-starting-state.json`. Tenant A uses the registered Workbench pool. Tenant B checks ownership and emptiness transactionally before changing its binding and checks both again when restoring it.

## Inputs and controls

1. From the experiment directory verify `shasum -a 256 -c fixture.sha256`. The input file contains ten synthetic events per tenant. The grading key is read only by the offline graders. Labels such as the event type supplied by the sender are retained. No ontology selection is supplied by the sender.
2. The original pack definitions are pinned by `pack-preflight.json`. The unmodified control runs the projection worker. The matched comparison enables extraction for Procurement and Finance in `experiment_registry.py`. Both arms use the same definitions, original events, local generator and validation code. Software Delivery retains its existing extraction definition. The model digest and generation options are pinned in the receipts and `local_extraction_model.py`.
3. Run Ollama on the loopback address in that file, using the recorded Qwen model and digest. Allow only the synthetic fixture to reach Jev. Set the credential in the environment as `TYPESAFE_API_KEY`. Keep it out of the fixture and published receipts. The Jev model is `jev-1.14.0`. Compare regenerated `jev-inputs.json` with the frozen file before incurring charges. Scores of 0.70 or greater select each eligible ontology independently. With none selected, a score of at least 0.30 leaves the trace unresolved.
4. Set `GCLOUD_BIN` to the authenticated CLI and `ENGRAM_POOL_CONFIG` to the existing registered Tenant A slot configuration. Set `ENGRAM_JEV_LEDGER` to a persistent private SQLite path. Reuse that path for restarts of the same experiment. A completed observation is reused only when the schedule, slot and request hash match. The twenty calls reserve at most USD 0.03 total at the pinned per-call bound.

## Commands

From the repository root, select the repository Python environment and set the experiment directory.

```sh
export PYTHONPATH=src:scripts
d=docs/review/ontology-platform/ingestion-177
for tenant in A B; do
    python "$d/run_projection_control.py" --tenant "$tenant"
    python "$d/run_projection_control.py" --as-is-extract --tenant "$tenant"
    python "$d/run_projection_control.py" --full --tenant "$tenant"
    python "$d/run_projection_control.py" --full --route --tenant "$tenant"
done
python "$d/run_projection_control.py" --recovery
python "$d/comparison.py"
python "$d/retrieval_evidence.py"
```

Capture each command's stdout and stderr to a private log. Use `capture_worker_log.py LOG OUTPUT.json` for the shareable worker decisions. Use a disposable checkout for reproductions because command outputs have fixed filenames. Wait for each tenant's lease release and verified cleanup before its next run.

## What the measurements mean

The normal batch endpoint stamps a synthetic authenticated principal and writes the trace to the tenant's hosted ledger. Both comparison arms run the projection subscription before invoking the real extraction worker handler in fixture order. The assisted arm filters eligible extraction profiles using scores for the accepted ledger document. Structured projection still uses the event rules. The main comparison uses direct worker handler calls to control timing. The focused recovery run separately uses a durable extraction subscription and withholds the employee until after worker restart.

The event key, fields, business links and source citations are graded separately. A record with the right identifier may still lack its date or signer. The isolation checks look for the other tenant's events, distinctive identifiers and conflicting values on shared identifiers. They exercise these two dedicated database bindings with synthetic principals. Public gateway authentication and broader production workloads are outside this fixture.

The generation and routing timings are per model call. They include local service queueing during concurrent runs. They cannot establish production capacity or end-to-end latency. The hosted reads are authoritative for this fixture at the captured snapshots. Records get cleaned up after capture; future retrieval experiments must re-ingest before querying.

The comparison inputs, runtime code fingerprint and raw main-arm receipts are committed at `05c6d42e2a376e0d91d80d7917032cc23eac5ce9`. The corrected comparison and grading scripts are pinned at `185d99d7f907f77dcc0625534aa37248be2a9b42`. Run `python "$d/verify_receipts.py"` after regenerating the grades.
