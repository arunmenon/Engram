# Customer-owned Spanner deployment: verification record (#86)

Reconciled onto `integration/engram-ontology-v2` at `48a35307` on 2026-12-09. The
operator was first written on `feature/engram-memory-episodes` (`e5238a75`,
2026-10-17) and is carried forward here without source changes to the two modules.

**Implemented and locally verified; customer deployment acceptance is pending.** No
non-Portiq target or credential method has been supplied. No cloud resources were
created, initialized, reset or modified. #86 stays open.

## Reconciliation with the original branch

| Item from `e5238a75` | On this branch |
|---|---|
| `context_graph/deployment.py`, `deployment_verify.py` | Reused unchanged; every runtime symbol they import exists here |
| `tests/unit/test_deployment.py`, `test_deployment_verify.py` | Reused; one formatting-only change |
| Operator guide and example manifest | Reused |
| `.gitignore` rule for `*.engram-resolved.json` | Reused; unrelated pilot-log rules from that branch not carried |
| Design brief `docs/pilot/spanner-deployment-portability.md` and the October run logs | Not carried; they describe the other branch. Results below were rerun here |
| Model-only successor binding (`predecessor`, `activate_model_successor`) | Absent from this branch and not used by the operator, which accepts epoch 1 only. Changing the model of a launched tenant is therefore unsupported here and belongs to #43 |

No file under the event API, projection worker, extraction worker or sandbox pool is
touched. The operator calls the existing `create_tenant_app` and `run_worker`.

## What changed and why

The runtime already selected Spanner through settings, but the practical setup
scripts depended on Portiq experiments. A customer operator now has packaged
`context_graph.deployment` commands to prepare private pinned settings, inspect
safe metadata, emit schema, initialize exact database ownership, inspect delivery
state and launch the existing tenant API/five workers. The experiment guards stay
unchanged. No new storage tables beyond the existing schema, service, queue,
provisioning API or migration framework was introduced.

[Operator instructions](../deployment/customer-spanner.md) and
[example manifest](../deployment/customer-spanner.example.json) state prerequisites,
permissions, APIs, supported boundaries and repeat commands.

## Verification performed

Run on 2026-12-09 with the repository virtual environment (Python 3.14), no network.

| Check | Actual result | Meaning / limit |
|---|---|---|
| Deployment and verifier tests | 42 passed | Configuration, delegation and failure checks using local doubles |
| Those plus tenant binding, catalog, dispatch, responses, control, schema handshake, tenant reads and purity suites | 701 passed | Affected ownership and schema contracts pass on this branch |
| Ruff check and format | Passed | Four Python files |
| Mypy | Passed | Both packaged modules |
| Example `prepare` and `inspect` | Executed | No cloud calls; placeholder target, not an existing customer resource |
| Independent review of this reconciliation | **Not done** | The October Astra review covered the same module source on the other branch |
| Python 3.12 CI on this branch | **Not run** | CI targets `main` |
| Authorized non-Portiq HTTP → workers → Spanner → HTTP | **Not run** | Required before #86 closes |

The tests prove ADC client selection uses the customer project/instance/database,
all five storage ports share its handle/fence, and API/worker startup rejects a
wrong owner and closes handles. They check source/settings drift, invalid schema
settings, duplicate mappings/groups, missing credentials, permissions, private
file handling and secret-safe failures. The smoke-runner regressions reject wrong
source, missing enrichment, receipt/replay/conflict/tenant-refusal failures,
missing storage readiness and a mismatched stored ledger position.

## Corrections from the October review (already in the carried source)

1. Consumer groups must be five distinct nonempty names. Otherwise workers could
   compete within one group and the verifier's dictionary could collapse checks.
2. Importance alone does not prove enrichment: projection copies the hint. The
   verifier now requires the known observation/input keywords written by enrichment.
3. Public provenance and replay must also match the inspected ledger position in
   the configured database, not merely agree with each other.

All three have targeted regressions, which pass here.

## Repeat and demonstrate the outstanding gate

Use the operator guide on an authorized non-Portiq target. Show the resolved
inspection and exact confirmed resource, then launch the ordinary API and workers.
Run `python -m context_graph.deployment_verify` with that config, service origin,
tenant, full resource confirmation and a fresh private evidence filename.

The runner submits a fresh event over HTTP, retrieves its typed Event with exact
Spanner evidence and enrichment, corroborates the accepted ledger input/position,
checks five registered delivery groups with zero lag/pending/dead letters, tests
replay/conflict/wrong-tenant refusal and retains actual outputs or failure. It
makes no direct artifact inserts/repairs and deletes no test data. This is a Core
smoke proof; optional pack/model quality, ANN load and concurrent two-tenant access
need their own journeys. Keep the database and failed attempts for review.

Then provide the stakeholder walkthrough, independent evidence review and issue
reconciliation. Until that run exists, report #86 as implemented locally with an
external verification prerequisite, never as completed or PayPal-ready.

## Issue reconciliation

- #86: implementation/local evidence checkpoint; remains open for live proof.
- #34: owning pack-platform umbrella; progress evidence only, no umbrella closure.
- #41/#43/#63: related compatibility, tenant and handoff scope; this checkpoint does
  not claim those complete or replace their verification.
