# Proposed Task-Intent Catalogue for Engram Ontology Packs

> **Scope & Evidence Basis**: Derived strictly from the supplied pack YAML schemas (`support` v1.0.0, `incops` v1.0.0, `sales` v1.0.0, `pdlc` v2.1.0). No external files, answer keys, or runtime systems were inspected, and no pack edits were applied. All examples are synthetic.

## Shared Architecture & Verification Boundary

- **Division of responsibility**:
  - **Tenant grants & pack eligibility** gate which packs and cross-pack endpoints are visible to a query.
  - **Pack tasks** (`retrieval.intents`) are declared only when an ordinary workplace job materially alters **seed selection**, **traversal path/direction**, **plugin execution**, or **evidence admission**.
  - **Generic intents** (`why`, `when`, `what`, `related`, `general`, `who_is`, `how_does`, `personalize`) express evidence shape across all domains and are **not** duplicated per pack.
  - **Valid non-task outcomes**: direct lookup, clarification, unsupported, and cross-domain handoff.
- **Designed vs. Verified status (global)**:
  - **Designed (present in supplied YAML)**: node/edge schemas, composite keys, event payload contracts, deterministic `projection` rules, `extraction` rules (`pdlc`), `retrieval.seed_types`, `retrieval.key_patterns`, `retrieval.intents`, `retrieval.admission`, `retrieval.core_intent_weights`, and `link_policy`.
  - **Unverified (cannot be confirmed from YAML alone)**: optional task detector routing accuracy, shared graph retriever scoring/bidirectional traversal behavior, `plugin: missing_links` execution, `direction: inbound` and `prefer_types` enforcement, `read_time_threshold: per_edge_type_fitted`, ingress payload contract enforcement (explicitly noted as pending in `pdlc` v1.8.0 comment), implicit `DERIVED_FROM` creation outside `pdlc`, and Spanner tenant/pack-grant enforcement. Every Spanner test below is a **proposed verification contract**, not a passed test result.

---

## 1. Pack: `support` (`v1.0.0`)

- **Metadata**: `owner: decision-evaluation` | `requires: [core>=1.1, incops>=1.0]`
- **Owner & Versioning Recommendation**:
  - Retain `owner: decision-evaluation`.
  - Keep `1.0.0` if retaining `escalation` unchanged.
  - Bump to **`1.1.0` (minor, additive)** if adding `text_fields: [summary, account]` on `SupportTicket` (currently absent), declaring `interfaces: [Sourced]` for explicit provenance alignment, or expanding `escalation` keywords (e.g., `incident`, `outage`, `linked incident`).
- **Overlap with Neighboring Domains**:
  - `SupportTicket` overlaps conceptually with `pdlc:Request` (customer-originated requests) and `pdlc:WorkItem` (tracked tickets).
  - `ESCALATED_TO` targets `incops:R01Incident`, **not** `pdlc:Incident`. Tenants granted `support` + `pdlc` without `incops` cannot traverse escalations.

### Summary Table (`support`)

| Task ID | Status | Action | Seed Type & Key | Allowed Path & Endpoint | Boundary vs. Non-Task |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `escalation` | `existing declaration` | Retain (preserve ID) | `SupportTicket` (`[ticket_id]`, `TKT-\d+`) | `SupportTicket -[ESCALATED_TO]-> incops:R01Incident` | Ticket metadata uses direct lookup; deployment root cause hands off to `incops` |

*No new tasks proposed*: `support` defines one node (`SupportTicket`) and one edge (`ESCALATED_TO`). Adding tasks for ticket details or dates would duplicate generic `what`/`when` direct lookups.

### Non-Task Outcomes (`support`)

- **Direct lookup (`what`/`when`)**: *"When was TKT-1042 closed and which account opened it?"* → Direct property read on `SupportTicket` (`opened_on`, `closed_on`, `account`, `summary`).
- **Unsupported**: *"Who is assigned to TKT-1042?"* → No owner/assignee property or `OWNED_BY` edge exists on `SupportTicket`.
- **Cross-domain handoff**: *"Which deployment caused the incident behind TKT-1042?"* → `support:escalation` reaches `incops:R01Incident`, then hands off to `incops:deployment_history` (`-[ASSOCIATED_DEPLOYMENT]-> pdlc:Deployment`).
- **Clarification / Schema limit**: *"Show all open tickets for Northwind Logistics"* → `SupportTicket` has no `text_fields` declared and `key_patterns` only matches `TKT-\d+`; without property-filter support, ask for a ticket ID or report unsupported text lookup.

### Task Card: `support:escalation`

- **Status**: `existing declaration`
- **Purpose & Exclusions**:
  - *Workplace job*: Support engineer or account manager checking which engineering incident a customer report was escalated to.
  - *Justified because*: Prioritizes the cross-pack `ESCALATED_TO` edge (`weights: {ESCALATED_TO: 5}`) from `SupportTicket` to `incops:R01Incident`.
  - *Excludes*: Reading ticket fields alone (direct lookup), diagnosing deployment/code cause (handoff to `incops`/`pdlc`), and finding ticket assignees (unsupported).
- **Paraphrases & Near Miss**:
  - *Paraphrase 1*: "Did TKT-1042 get escalated to an engineering incident?" → `support:escalation`
  - *Paraphrase 2*: "Which outage is linked to customer ticket TKT-1042?" → `support:escalation` *(note: designed keywords are only `escalated`, `escalation`; semantic/detector routing or `1.1.0` keyword expansion is needed for reliable hit)*
  - *Near miss*: "What did the customer report in TKT-1042 and when was it opened?" → **Direct lookup (`what` + `when`)**, not `escalation` (no `ESCALATED_TO` traversal required).
- **Source Record & Key**: `SupportTicket`, key `[ticket_id]` (pattern `TKT-\d+`).
- **Allowed Relationship Path, Direction & Endpoint**:
  - Outbound: `SupportTicket(ticket_id) -[ESCALATED_TO]-> incops:R01Incident(scope, incident_key)`.
  - Reverse (`incops:R01Incident <-[ESCALATED_TO]- SupportTicket`) is structurally valid in the graph but `support.retrieval.seed_types` only lists `SupportTicket`; incident-seeded lookups require `incops` seeding + verified inbound traversal.
- **Proving Source Citation**:
  - Ticket existence: `support.supportticket.recorded` (`ticket_id`, `account`, `summary`, `opened_on`, optional `closed_on`).
  - Link proof: `support.escalated_to.recorded` (`ticket_id`, `incident_scope`, `incident_key`).
  - *Designed vs. Verified*: `SupportTicket` does not declare `interfaces: [Sourced]`; `DERIVED_FROM` event provenance is designed in `pdlc` comments but unverified as an automatic engine behavior for `support`.
- **Absent / Ambiguous Evidence Behavior**:
  - *No `ESCALATED_TO` edge*: Return the `SupportTicket` record and explicitly state no recorded escalation exists (do not infer an incident from `summary` text or `opened_on` timestamp).
  - *Missing `incops` tenant grant*: Cite `support.escalated_to.recorded` key reference only if tenant policy allows, or report cross-pack incident details restricted/unavailable; never hydrate unauthorized `incops:R01Incident` properties.
  - *Multiple `ESCALATED_TO` edges*: Return all linked `(incident_scope, incident_key)` endpoints with their citations and ask the user which incident to follow if they requested a single follow-up.
- **Interaction with Generic Intents & Multi-Intent Queries**:
  - `what`/`when` + `escalation`: Return the linked `incops:R01Incident` summary/status and event timestamps.
  - `why` + `escalation`: Traverse `ESCALATED_TO`, then read `incops:R01Incident.confirmed_root_cause` / `root_cause_note` or chain with `incops:deployment_history` if `incops` is granted.
- **Spanner Tests (Synthetic)**:
  - *Positive*: Seed tenant `tenant-synth-1` (grants: `core`, `support`, `incops`) with `support.supportticket.recorded(ticket_id="TKT-1042", account="SynthCo", summary="Checkout 502s", opened_on="2026-05-01")`, `incops.incident.opened(scope="prod-us", incident_key="INC-401", title="Checkout gateway 502")`, and `support.escalated_to.recorded(ticket_id="TKT-1042", incident_scope="prod-us", incident_key="INC-401")`. Query: *"Which incident was TKT-1042 escalated to?"* → Must return `incops:R01Incident(prod-us, INC-401)` citing `support.escalated_to.recorded`.
  - *Forbidden-citation*: In the same tenant, insert an unlinked incident `incops.incident.opened(scope="prod-us", incident_key="INC-402", title="Checkout gateway 502")` and another tenant's edge `tenant-synth-2: support.escalated_to.recorded(ticket_id="TKT-1042", incident_scope="prod-eu", incident_key="INC-999")`. Query for `tenant-synth-1` on `TKT-1042` → Must **forbid** citing `INC-402` (no `ESCALATED_TO` edge despite matching text) and `tenant-synth-2`'s `INC-999` (tenant isolation).

---

## 2. Pack: `incops` (`v1.0.0`)

- **Metadata**: `owner: r01` | `requires: [core>=1.1, pdlc>=1.0]`
- **Owner & Versioning Recommendation**:
  - Retain `owner: r01` (coordinate with `pdlc` owner on incident unification).
  - Keep `1.0.0` for preserving `deployment_history`.
  - Bump to **`1.1.0` (minor, additive)** to add `confirmed_root_cause`, `root_cause_note`, and `service` to `R01Incident.text_fields`, add `core_intent_weights: {why: {ASSOCIATED_DEPLOYMENT: 3}}`, and broaden `deployment_history` keywords (`deploy`, `artifact`, `release`).
  - Any consolidation of `R01Incident` with `pdlc:Incident` or renaming away from `R01*` requires **`2.0.0` (breaking)**.
- **Overlap with Neighboring Domains**:
  - **High overlap with `pdlc:Incident`**: Both packs model incidents (`incops:R01Incident` vs `pdlc:Incident`), resolve incidents (`incops.incident.resolved` vs `pdlc.incident.resolved`), and link incidents to `pdlc:Deployment` (`incops:ASSOCIATED_DEPLOYMENT` vs `pdlc:OCCURRED_ON`). `incops` claims `key_patterns: {R01Incident: INC-\d+}` while `pdlc` declares no key pattern for `Incident`.
  - Upstream linkage from `support`: `support:ESCALATED_TO` targets `incops:R01Incident`.

### Summary Table (`incops`)

| Task ID | Status | Action | Seed Type & Key | Allowed Path & Endpoint | Boundary vs. Non-Task |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `deployment_history` | `existing declaration` | Retain (preserve ID) | `R01Incident` (`[scope, incident_key]`, `INC-\d+`) | `R01Incident -[ASSOCIATED_DEPLOYMENT]-> pdlc:Deployment` | Root-cause/status text uses generic `why`/`what` direct lookup; PR/code trace hands off to `pdlc` |

*No new tasks proposed*: `incops` has one node (`R01Incident`) and one edge (`ASSOCIATED_DEPLOYMENT`). Root-cause (`confirmed_root_cause`, `root_cause_note`), severity, and status live as scalar fields on `R01Incident`, so creating `incident_root_cause` or `incident_status` tasks would duplicate generic `why`/`what` without changing traversal.

### Non-Task Outcomes (`incops`)

- **Direct lookup (`why`/`what`)**: *"What was the confirmed root cause of INC-401?"* → Direct read of `R01Incident.confirmed_root_cause` (from `incops.incident.resolved`), clearly distinguished from preliminary `root_cause_note` (from `incops.incident.updated`).
- **Clarification**: *"Show the deployment for INC-401"* when both `(scope="prod-us", incident_key="INC-401")` and `(scope="prod-eu", incident_key="INC-401")` exist → Composite key `[scope, incident_key]` is underspecified by `INC-\d+`; ask user to specify `scope` / `region` / `service`.
- **Cross-domain handoff**: *"Which merged PR was in the rollout linked to INC-401?"* → `incops:deployment_history` reaches `pdlc:Deployment`, then `pdlc:trace` traverses `pdlc:Deployment -[DEPLOYS]-> pdlc:Change`.
- **Unsupported**: *"Which team owns INC-401?"* → No owner/team property or `OWNED_BY` edge exists on `R01Incident`.

### Task Card: `incops:deployment_history`

- **Status**: `existing declaration`
- **Purpose & Exclusions**:
  - *Workplace job*: On-call engineer or SRE checking which service deployment/rollout was associated with an incident.
  - *Justified because*: Drives cross-pack traversal along `ASSOCIATED_DEPLOYMENT` (`weights: {ASSOCIATED_DEPLOYMENT: 5}`) from `R01Incident` to `pdlc:Deployment`.
  - *Excludes*: Reading incident status/severity/root-cause notes alone (direct lookup), finding code commits/PRs inside the deployment (cross-domain handoff to `pdlc`), and finding customer tickets (cross-domain handoff to `support`).
- **Paraphrases & Near Miss**:
  - *Paraphrase 1*: "Which deployment is linked to INC-401?" → `incops:deployment_history`
  - *Paraphrase 2*: "What rollout was running when INC-401 happened?" → `incops:deployment_history`
  - *Near miss*: "What is the current status and severity of INC-401?" → **Direct lookup (`what`)**, not `deployment_history`.
- **Source Record & Key**: `R01Incident`, composite key `[scope, incident_key]` (key pattern `INC-\d+` matches `incident_key` only).
- **Allowed Relationship Path, Direction & Endpoint**:
  - Outbound: `R01Incident(scope, incident_key) -[ASSOCIATED_DEPLOYMENT]-> pdlc:Deployment(environment, artifact_id, started_at)`.
- **Proving Source Citation**:
  - Incident record: `incops.incident.opened`, `incops.incident.updated` (`update_seq`, `status`, `root_cause_note`), `incops.incident.resolved` (`confirmed_root_cause`, `resolution_summary`).
  - Deployment link: `incops.associated_deployment.recorded` (`incident_scope`, `incident_key`, `environment`, `artifact_id`, `started_at`).
  - Target deployment details (if `pdlc` granted): `pdlc.service.deployed`.
- **Absent / Ambiguous Evidence Behavior**:
  - *Composite-key ambiguity*: Because `key_patterns` only extracts `INC-\d+`, multiple `scope` values sharing `incident_key` must trigger **clarification** (list candidate `scope`/`region`/`service`) rather than silently merging deployments across scopes.
  - *No `ASSOCIATED_DEPLOYMENT` edge*: Report that no deployment link is recorded for that `(scope, incident_key)`; do not guess a `pdlc:Deployment` by timestamp or `service` name match.
  - *Missing `pdlc` grant*: Do not hydrate `pdlc:Deployment` or downstream `pdlc:Change` nodes.
- **Interaction with Generic Intents & Multi-Intent Queries**:
  - `when` + `deployment_history`: Surface `pdlc:Deployment.started_at` alongside incident details.
  - `why` + `deployment_history`: Combine `R01Incident.confirmed_root_cause` (distinguished from `root_cause_note`) with the linked `pdlc:Deployment`; if `pdlc` is eligible, compose with `pdlc:trace` (`DEPLOYS -> Change`).
- **Spanner Tests (Synthetic)**:
  - *Positive*: Seed `incops.incident.opened(scope="prod-us", incident_key="INC-401", service="billing-api", title="Latency spike")`, `pdlc.service.deployed(service="billing-api", environment="prod-us", artifact_id="sha-aaa111", repo="synth/billing")` at `occurred_at="2026-05-02T10:00:00Z"`, and `incops.associated_deployment.recorded(incident_scope="prod-us", incident_key="INC-401", environment="prod-us", artifact_id="sha-aaa111", started_at="2026-05-02T10:00:00Z")`. Query: *"Which rollout is linked to prod-us INC-401?"* → Must return `pdlc:Deployment(prod-us, sha-aaa111, 2026-05-02T10:00:00Z)` citing `incops.associated_deployment.recorded`.
  - *Forbidden-citation*: Seed a second scope `incops.incident.opened(scope="prod-eu", incident_key="INC-401", service="billing-api")` linked via `incops.associated_deployment.recorded` to `artifact_id="sha-eu999"`, plus an unlinked `pdlc.service.deployed(service="billing-api", environment="prod-us", artifact_id="sha-bbb222")`. Query for `prod-us INC-401` → Must **forbid** citing `sha-eu999` (wrong `scope`) and `sha-bbb222` (no `ASSOCIATED_DEPLOYMENT` edge).

---

## 3. Pack: `sales` (`v1.0.0`)

- **Metadata**: `owner: r01` | `requires: [core>=1.1, pdlc>=1.0]`
- **Owner & Versioning Recommendation**:
  - Retain `owner: r01`.
  - Keep `1.0.0` to preserve existing IDs `dealchange` and `commitment_delivery`.
  - Bump to **`1.1.0` (minor, additive)** to: (a) expand `dealchange` description/keywords beyond the single phrase `"software change"` while preserving ID `dealchange`; (b) add `text_fields: [account, promise]` to `SalesCommitment` and `account` to `R01Deal.text_fields`; (c) optionally add `R01Handoff` to `seed_types` + a `HANDOFF_FOR` edge (`R01Handoff -> R01Deal`) to enable proposed `deal_handoff`.
  - Moving `generic.note.recorded` and `generic.handoff.logged` out of `sales` into `core` requires **`2.0.0` (breaking)**.
- **Overlap with Neighboring Domains**:
  - **Event namespace collision risk**: `sales` claims `generic.note.recorded` and `generic.handoff.logged` using a `generic.*` prefix rather than `sales.*`, overlapping conceptually with `core` session/observation events.
  - **Product-delivery overlap**: `SalesCommitment` overlaps conceptually with `pdlc:Request` (customer promise vs. product request); `LINKED_CHANGE` and `FULFILLED_BY_RELEASE` cross directly into `pdlc:Change` and `pdlc:Release`.

### Summary Table (`sales`)

| Task ID | Status | Action | Seed Type & Key | Allowed Path & Endpoint | Boundary vs. Non-Task |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `dealchange` | `existing declaration` | Retain (preserve ID; broaden keywords in 1.1.0) | `R01Deal` (`[scope, deal_key]`, `DEAL-\d+`) | `R01Deal -[LINKED_CHANGE]-> pdlc:Change` | Deal stage/amount/outcome uses direct lookup; PR deploy status hands off to `pdlc:trace` |
| `commitment_delivery` | `existing declaration` | Retain (preserve ID) | `SalesCommitment` (`[commitment_id]`, `CMT-\d+`) | `SalesCommitment -[FULFILLED_BY_RELEASE]-> pdlc:Release` | Promise text/sign date uses direct lookup; PRs in release hand off to `pdlc:trace` |
| `deal_handoff` | `needs schema/data/engine change` | Propose (only if `R01Handoff` linkage is added) | `R01Deal` (`[scope, deal_key]`) / `R01Handoff` (`[scope, handoff_key]`) | Proposed: `R01Handoff -[HANDOFF_FOR]-> R01Deal` *(currently no edge & not seeded)* | Distinct from `dealchange`: retrieves session continuity (`from_session`, `to_session`, `summary`) rather than code changes |

*Why no task for `R01Note`*: `R01Note` (`generic.note.recorded`) has no deal/account key, no edges, and is excluded from `seed_types`. Even if added to `seed_types`, searching notes by `topic`/`summary` is a generic `what`/`related` direct lookup, not a distinct graph traversal task.

### Non-Task Outcomes (`sales`)

- **Direct lookup (`what`/`when`)**: *"What stage and amount is DEAL-88 at, and did it close?"* → Direct read on `R01Deal` (`stage`, `amount_usd`, `final_amount_usd`, `outcome`, `closing_note`, `note`).
- **Clarification**: *"Which PR is tied to DEAL-88?"* when `DEAL-88` exists in two `scope` values (e.g., `emea-q2` and `na-q2`) → Ask user to disambiguate `scope`/`account`/`territory`.
- **Cross-domain handoff**: *"Was the PR for DEAL-88 reviewed and deployed?"* → `sales:dealchange` reaches `pdlc:Change`, then hands off to `pdlc:trace` (`REVIEWS`, `DEPLOYS`).
- **Unsupported (current v1.0.0)**: *"Who authored the sales notes on pricing?"* → `R01Note` is not in `seed_types` and has no edges; report unsupported unless `R01Note` is enabled as a seed type.

### Task Card: `sales:dealchange`

- **Status**: `existing declaration` *(preserve ID `dealchange` for compatibility; current keyword list `["software change"]` is overly narrow—designed gap)*
- **Purpose & Exclusions**:
  - *Workplace job*: Account executive or solutions engineer checking which engineering pull request / software change is linked to a customer deal.
  - *Justified because*: Traverses cross-pack `LINKED_CHANGE` (`weights: {LINKED_CHANGE: 5}`) from `R01Deal` to `pdlc:Change`.
  - *Excludes*: Deal pipeline attributes (`stage`, `amount_usd`, `outcome` → direct lookup), customer release commitments (`commitment_delivery`), and PR review/deployment lifecycle (handoff to `pdlc:trace`).
- **Paraphrases & Near Miss**:
  - *Paraphrase 1*: "Which software change is linked to DEAL-88?" → `sales:dealchange`
  - *Paraphrase 2*: "What engineering PR was tied to DEAL-88?" → `sales:dealchange` *(requires detector paraphrase matching or `1.1.0` keywords `pr`, `change`, `pull request`)*
  - *Near miss*: "What was the final deal amount and closing note for DEAL-88?" → **Direct lookup (`what`)**, not `dealchange`.
- **Source Record & Key**: `R01Deal`, composite key `[scope, deal_key]` (key pattern `DEAL-\d+`).
- **Allowed Relationship Path, Direction & Endpoint**:
  - Outbound: `R01Deal(scope, deal_key) -[LINKED_CHANGE]-> pdlc:Change(repo, number)`.
- **Proving Source Citation**:
  - Deal record: `sales.deal.created`, `sales.deal.updated`, `sales.deal.closed`.
  - Link proof: `generic.handoff.logged` with non-empty `deal_scope` (`when: $.deal_scope`), `deal_key`, `repo`, and `number`.
  - *Schema caveat (designed)*: `deal_key`, `repo`, `number`, and `deal_scope` are all `required: false` in `generic.handoff.logged`'s payload contract; missing fields silently skip or produce incomplete edge keys.
- **Absent / Ambiguous Evidence Behavior**:
  - *Absent `LINKED_CHANGE` (e.g., `generic.handoff.logged` omitted `deal_scope`)*: Report no linked change on `R01Deal`; do not infer a `pdlc:Change` by matching `R01Deal.summary` against PR titles.
  - *Ambiguous `scope` for `DEAL-\d+`*: Clarify `scope`/`account`/`region` before traversing.
  - *Missing `pdlc` grant*: Do not return `pdlc:Change` body/files/title from `pdlc`.
- **Interaction with Generic Intents & Multi-Intent Queries**:
  - `what` + `dealchange`: Return linked `pdlc:Change` (`repo`, `number`, `title`, lifecycle state).
  - Multi-intent (`dealchange` + `pdlc:trace`): Chain `R01Deal -[LINKED_CHANGE]-> pdlc:Change <-[DEPLOYS]- pdlc:Deployment` or `<-[INCLUDES]- pdlc:Release`.
- **Spanner Tests (Synthetic)**:
  - *Positive*: Seed `sales.deal.created(scope="na-2026", deal_key="DEAL-88", account="SynthBank", stage="negotiation")`, `pdlc.change.created(repo="synth/core", number=412, title="Add SAML strict mode")`, and `generic.handoff.logged(scope="na-2026", handoff_key="HO-7", deal_scope="na-2026", deal_key="DEAL-88", repo="synth/core", number=412, summary="Linked SAML PR")`. Query: *"Which software change is linked to na-2026 DEAL-88?"* → Must return `pdlc:Change(synth/core, 412)` citing `generic.handoff.logged`.
  - *Forbidden-citation*: Seed `generic.handoff.logged(scope="na-2026", handoff_key="HO-8", deal_key="DEAL-88", repo="synth/core", number=413)` **without `deal_scope`** (edge condition `when: $.deal_scope` fails) and `pdlc.change.created(repo="synth/core", number=413, title="SynthBank SSO")`. Query for `na-2026 DEAL-88` → Must **forbid** citing `pdlc:Change(synth/core, 413)` as a `LINKED_CHANGE`.

### Task Card: `sales:commitment_delivery`

- **Status**: `existing declaration`
- **Purpose & Exclusions**:
  - *Workplace job*: Account owner or product ops verifying which product release fulfilled a signed customer commitment.
  - *Justified because*: Traverses cross-pack `FULFILLED_BY_RELEASE` (`weights: {FULFILLED_BY_RELEASE: 5}`) from `SalesCommitment` to `pdlc:Release`.
  - *Excludes*: Reading promise wording/sign date alone (direct lookup), deal-to-PR links (`dealchange`), and enumerating individual PRs/tests inside the release (cross-domain handoff to `pdlc:trace`).
- **Paraphrases & Near Miss**:
  - *Paraphrase 1*: "Which release delivered customer commitment CMT-305?" → `sales:commitment_delivery`
  - *Paraphrase 2*: "Did we ship what was promised in CMT-305, and in what version?" → `sales:commitment_delivery`
  - *Near miss*: "What did we promise in CMT-305 and when was it signed?" → **Direct lookup (`what` + `when`)**, not `commitment_delivery`.
- **Source Record & Key**: `SalesCommitment`, key `[commitment_id]` (pattern `CMT-\d+`).
- **Allowed Relationship Path, Direction & Endpoint**:
  - Outbound: `SalesCommitment(commitment_id) -[FULFILLED_BY_RELEASE]-> pdlc:Release(repo, version)`.
- **Proving Source Citation**:
  - Commitment record: `sales.salescommitment.recorded` (`commitment_id`, `account`, `promise`, `signed_on`).
  - Delivery proof: `sales.fulfilled_by_release.recorded` (`commitment_id`, `repo`, `version`).
  - Release metadata (when `pdlc` granted): `pdlc.release.published` (`released_at`, `breaking`).
- **Absent / Ambiguous Evidence Behavior**:
  - *No `FULFILLED_BY_RELEASE` edge*: Return the `SalesCommitment` (`promise`, `signed_on`) and state no fulfilling release is recorded; do not claim fulfillment based on `pdlc:Release` notes alone.
  - *No `CMT-\d+` ID in query*: Because `SalesCommitment` declares no `text_fields`, asking *"Did we deliver the SynthBank export promise?"* cannot reliably seed `SalesCommitment` without `1.1.0` `text_fields` → request `commitment_id` (clarification).
- **Interaction with Generic Intents & Multi-Intent Queries**:
  - `when` + `commitment_delivery`: Return `pdlc:Release.released_at` (via `pdlc.release.published`) alongside `SalesCommitment.signed_on`.
  - Multi-intent (`commitment_delivery` + `pdlc:trace`): Chain `SalesCommitment -[FULFILLED_BY_RELEASE]-> pdlc:Release -[INCLUDES]-> pdlc:Change`.
- **Spanner Tests (Synthetic)**:
  - *Positive*: Seed `sales.salescommitment.recorded(commitment_id="CMT-305", account="SynthRetail", promise="CSV bulk export", signed_on="2026-03-10")`, `pdlc.release.published(repo="synth/export", version="v2.4.0", has_breaking=false, entries=[])`, and `sales.fulfilled_by_release.recorded(commitment_id="CMT-305", repo="synth/export", version="v2.4.0")`. Query: *"Which release delivered CMT-305?"* → Must return `pdlc:Release(synth/export, v2.4.0)` citing `sales.fulfilled_by_release.recorded`.
  - *Forbidden-citation*: Seed an unlinked release `pdlc.release.published(repo="synth/export", version="v2.5.0", has_breaking=false, entries=[])` and another commitment `CMT-306` linked to `v2.5.0`. Query for `CMT-305` → Must **forbid** citing `v2.5.0` or `CMT-306`'s fulfillment event.

### Task Card: `sales:deal_handoff` *(Proposed)*

- **Status**: `needs schema/data/engine change`
- **Purpose & Exclusions**:
  - *Workplace job*: Reviewing session-to-session sales/SE handoff context (`from_session`, `to_session`, `summary`) for a specific deal without conflating it with engineering PR links.
  - *Reason for proposal*: `sales` already ingests `generic.handoff.logged` into `R01Handoff` with `deal_scope`, `deal_key`, `from_session`, `to_session`, and `summary`, yet `R01Handoff` is omitted from `seed_types` and has **no edge** to `R01Deal`, leaving persisted handoff summaries unreachable from deal queries.
  - *Required changes*: Add edge `HANDOFF_FOR` (`from: [R01Handoff], to: [R01Deal]`) projected from `generic.handoff.logged` `when: $.deal_scope` (and `$.deal_key`), add `R01Handoff` to `retrieval.seed_types`, and add task `deal_handoff` weighting `HANDOFF_FOR: 5`.
  - *Excludes*: Retrieving linked engineering PRs (`dealchange`), general unlinked `R01Note` records (direct lookup if seeded).
- **Paraphrases & Near Miss**:
  - *Paraphrase 1*: "What was in the session handoff for DEAL-88?" → `sales:deal_handoff` *(after schema change; currently unsupported)*
  - *Paraphrase 2*: "Summarize the handoff notes passed between sessions on DEAL-88." → `sales:deal_handoff` *(after schema change)*
  - *Near miss*: "Which PR was linked during the DEAL-88 handoff?" → `sales:dealchange` (requires `LINKED_CHANGE -> pdlc:Change`, not just `R01Handoff` summary).
- **Source Record & Key**: `R01Deal` (`[scope, deal_key]`) and `R01Handoff` (`[scope, handoff_key]`).
- **Allowed Relationship Path, Direction & Endpoint**:
  - *Current v1.0.0*: None (isolated node).
  - *Proposed v1.1.0*: `R01Handoff(scope, handoff_key) -[HANDOFF_FOR]-> R01Deal(scope, deal_key)` (inbound from `R01Deal`).
- **Proving Source Citation**: `generic.handoff.logged` (`scope`, `handoff_key`, `deal_scope`, `deal_key`, `from_session`, `to_session`, `summary`).
- **Absent / Ambiguous Evidence Behavior**:
  - *Before v1.1.0*: Return unsupported / no handoff traversal available.
  - *After v1.1.0*: If no `HANDOFF_FOR` edge exists for `(scope, deal_key)`, state no session handoff is recorded; if `DEAL-\d+` matches multiple scopes, clarify `scope`.
- **Interaction with Generic Intents & Multi-Intent Queries**:
  - `who_is` / `what` + `deal_handoff`: Surface `from_session`, `to_session`, and `summary`.
  - Multi-intent (`deal_handoff` + `dealchange`): Combine `R01Handoff` session notes with `R01Deal -[LINKED_CHANGE]-> pdlc:Change`.
- **Spanner Tests (Synthetic — post-v1.1.0 contract)**:
  - *Positive*: Seed `sales.deal.created(scope="na-2026", deal_key="DEAL-88")` and `generic.handoff.logged(scope="na-2026", handoff_key="HO-7", deal_scope="na-2026", deal_key="DEAL-88", from_session="sess-a", to_session="sess-b", summary="Security review pending")`. Query: *"Show handoff notes for na-2026 DEAL-88"* → Must return `R01Handoff(na-2026, HO-7)` citing `generic.handoff.logged`.
  - *Forbidden-citation*: Seed `generic.handoff.logged(scope="na-2026", handoff_key="HO-9", deal_scope="na-2026", deal_key="DEAL-99", summary="Wrong deal handoff")` and `generic.note.recorded(scope="na-2026", note_key="NOTE-1", summary="Unlinked deal note")`. Query for `DEAL-88` → Must **forbid** citing `HO-9` and `NOTE-1`.

---

## 4. Pack: `pdlc` (`v2.1.0`)

- **Metadata**: `owner: TBD` | `requires: [core>=1.1]`
- **Owner & Versioning Recommendation**:
  - **Assign an explicit owner immediately** (`owner: TBD` is unresolved in v2.1.0; e.g., `engineering-platform` or `pdlc-governance`).
  - Keep `2.1.0` for retaining the five existing tasks (`trace`, `completeness`, `status`, `impact`, `preflight`).
  - Bump to **`2.2.0` (minor, additive)** to:
    1. Adopt proposed `incident_investigation` (if `pdlc:Incident` remains active alongside or independent of `incops`).
    2. Add missing `seed_types` (`Request`, `Deployment`, `Team`) and optional `key_patterns` (e.g., `WorkItem`, `Requirement`).
    3. Add deterministic projection rules for currently unprojected declared events (`pdlc.request.created`, `pdlc.testcaserun.skipped`, `pdlc.service.rolledback`, `pdlc.service.upgraded`, `pdlc.incident.reported`) and unprojected weighted edges (`DEPENDS_ON`, `CONSTRAINS`, `OWNED_BY`, `DECIDED_BY`, `ATTRIBUTED_TO`, `REMEDIATES`, `RAISES`, `LEARNED_FROM`, `CONTRADICTS`).
    4. Fix the `impact` direction mismatch on `OWNED_BY` (outbound on `Component`, while `impact` sets `direction: inbound`).
- **Overlap with Neighboring Domains**:
  - **`incops:R01Incident` vs `pdlc:Incident`**: Major overlap. `pdlc:Incident` links to `Deployment` via `OCCURRED_ON` (and `Component` via `AFFECTS`, `Change` via `ATTRIBUTED_TO`/`REMEDIATES`), whereas `incops:R01Incident` links via `ASSOCIATED_DEPLOYMENT` and is the target of `support:ESCALATED_TO`. Domain owners must decide whether `pdlc:Incident` is canonical for standalone PDLC tenants and `incops` is an R01 overlay, or deprecate one in a major version.
  - **`sales` & `support` boundaries**: `sales` links into `pdlc:Change` (`LINKED_CHANGE`) and `pdlc:Release` (`FULFILLED_BY_RELEASE`); `incops` links into `pdlc:Deployment` (`ASSOCIATED_DEPLOYMENT`). `pdlc:Request` and `pdlc:WorkItem` conceptually border `support:SupportTicket` and `sales:SalesCommitment`.

### Summary Table (`pdlc`)

| Task ID | Status | Action | Primary Seed Types & Keys | Primary Allowed Paths & Endpoints | Boundary vs. Non-Task |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `trace` | `existing declaration` | Retain (preserve ID) | `Requirement`, `Spec`, `DesignElement`, `WorkItem`, `Change`, `TestCase`, `TestRun`, `Release`, `Component` *(note: `Request`, `Deployment` missing from `seed_types`)* | `REFINES`, `DECOMPOSES_INTO`, `APPROVES`, `IMPLEMENTS`, `REVIEWS`, `VERIFIES`, `EXECUTES`, `RAN_AGAINST`, `INCLUDES`, `DEPLOYS`, `DEPLOYED_TO`, `SUPERSEDES` (`max_depth: 5`) | Single-node field read is direct lookup; missing-link audits use `completeness` |
| `completeness` | `existing declaration` | Retain (preserve ID) | `Requirement`, `Spec`, `Change`, `WorkItem`, `DesignElement` | Set-difference via `plugin: missing_links` over `VERIFIES`, `IMPLEMENTS`, `REVIEWS`, `REFINES` | Finding existing links uses `trace`; never counts `proposed` links as `confirmed` |
| `status` | `existing declaration` | Retain (preserve ID) | `Decision`, `Spec`, `DesignElement`, `DesignApproval` (`prefer_types: [Spec]`) | `SUPERSEDES`, `AMENDS`, `CONTRADICTS`, `APPROVES`, `CITES`, `APPLIES_TO`, `REFINES`, `DECIDED_BY` | Overrides default admission to include & label `superseded`/`reversed`; rationale-only uses generic `why` |
| `impact` | `existing declaration` *(partial projection gap)* | Retain (preserve ID; fix `OWNED_BY` direction & missing projections in 2.2.0) | `Component`, `WorkItem`, `Requirement`, `DesignElement` | Inbound: `DEPENDS_ON`, `CONSTRAINS`, `AFFECTS`; *(outbound caveat: `OWNED_BY`)* | Outbound delivery tracking uses `trace`; pre-edit safety checks use `preflight` |
| `preflight` | `existing declaration` *(partial projection gap)* | Retain (preserve ID) | `Component`, `Change`, `Requirement`, `DesignElement`, `Constraint`, `Lesson` | `TOUCHES`, `CONSTRAINS`, `LEARNED_FROM`, `AFFECTS`, `APPLIES_TO`, `REVERTS`, `RAN_AGAINST`, `ATTRIBUTED_TO` | Blast-radius dependencies use `impact`; current spec authority uses `status` |
| `incident_investigation` | `proposed using existing data` *(partial projection gap)* | Propose (resolve overlap with `incops:deployment_history`) | `Incident` (`[incident_id]`), `Component` (`[catalog_name]`) | Projected now: `Incident -[OCCURRED_ON]-> Deployment -[DEPLOYS]-> Change`, `Incident -[AFFECTS]-> Component`, `Change -[REVERTS]-> Change`; schema-declared (needs projection): `ATTRIBUTED_TO`, `REMEDIATES`, `RAISES` | None of the 5 existing `pdlc` tasks weight `OCCURRED_ON` or `REMEDIATES`; hands off to `incops` when seeded by `INC-\d+` |

### Non-Task Outcomes (`pdlc`)

- **Generic `why` (augmented by `core_intent_weights.why`)**: *"Why did we choose idempotency keys on refund retries?"* → Generic `why` uses `core_intent_weights.why` (`IMPLEMENTS`, `REFINES`, `DECIDED_BY`, `ATTRIBUTED_TO`, `RAISES`, `APPLIES_TO`, `CITES`) and `admission.superseded_or_reversed.include_for_intents: [status, why]`. No separate `rationale` task needed.
- **Generic `who_is` (augmented by `core_intent_weights.who_is`)**: *"Who owns the ledger component?"* → Generic `who_is` uses `OWNED_BY: 5`, `DECIDED_BY: 4` *(note: `OWNED_BY` and `DECIDED_BY` currently lack deterministic projection rules)*.
- **Generic `related` (semantic similarity)**: *"Have we seen requests similar to multi-currency refunds?"* → Uses `embed_fields` (`Request`, `Change`, `Spec`, `Decision`, etc.); no graph-traversal task needed.
- **Direct lookup (`what`/`when`)**: *"What is the verdict of review REV-9 on PR #412?"* → Direct lookup on `Review([repo, number, review_id])`.
- **Clarification**: *"Trace PR #412"* when `#412` exists in both `synth/billing` and `synth/ledger` → Composite key `[repo, number]` requires `repo` clarification.
- **Cross-domain handoff**: *"Which customer commitment was fulfilled by release v2.4.0?"* → Hands off to `sales` (`SalesCommitment -[FULFILLED_BY_RELEASE]-> pdlc:Release`).

---

### Task Card: `pdlc:trace`

- **Status**: `existing declaration`
- **Purpose & Exclusions**:
  - *Workplace job*: Engineer, PM, or auditor following a requirement, ticket, or change end-to-end across spec, design, implementation, review, tests, release, and deployment.
  - *Justified because*: Enables deep multi-hop traversal (`max_depth: 5`) across 12 delivery-chain edges (`REFINES`, `DECOMPOSES_INTO`, `APPROVES`, `IMPLEMENTS`, `REVIEWS`, `VERIFIES`, `EXECUTES`, `RAN_AGAINST`, `INCLUDES`, `DEPLOYS`, `DEPLOYED_TO`, `SUPERSEDES`).
  - *Excludes*: Missing-link audits (`completeness`), validity/contradiction checks (`status`), blast-radius analysis (`impact`), and incident root-cause triage (`incident_investigation`).
- **Paraphrases & Near Miss**:
  - *Paraphrase 1*: "Where is work item PAY-341 deployed and which PRs implemented it?" → `pdlc:trace`
  - *Paraphrase 2*: "Which changes and tests cover requirement REQ-12 in release v1.4.0?" → `pdlc:trace`
  - *Near miss*: "Which requirements in SPEC-9 still have no tests?" → **`pdlc:completeness`**, not `trace` (set difference, not traversal).
- **Source Record & Key**: Any seeded delivery artifact—e.g. `Requirement([spec_id, spec_version, local_id])`, `WorkItem([tracker, external_key])`, `Change([repo, number])`, `Spec([doc_id, version])`, `DesignElement([doc_id, section_path, version])`, `Release([repo, version])`, `TestCase([repo, test_id])`, `TestRun([run_id])`, `Review([repo, number, review_id])`, `DesignApproval([approval_id])`. *(Gap: `Request([source_system, external_id])` and `Deployment([environment, artifact_id, started_at])` are not in `seed_types`.)*
- **Allowed Relationship Path, Direction & Endpoint**:
  - Planning/Design: `Spec -[REFINES]-> Request`; `Requirement -[REFINES]-> Spec`; `DesignElement -[REFINES]-> Requirement | DesignElement`; `DesignApproval -[APPROVES]-> DesignElement`; `Spec | WorkItem -[DECOMPOSES_INTO]-> WorkItem`; `Spec | DesignElement -[SUPERSEDES]-> Spec | DesignElement`.
  - Implementation/Verification: `Change | WorkItem -[IMPLEMENTS]-> WorkItem | Requirement | DesignElement`; `Review -[REVIEWS]-> Change`; `TestCase -[VERIFIES]-> Requirement | Spec | Change | WorkItem`; `TestRun -[EXECUTES]-> TestCase`; `TestRun -[RAN_AGAINST]-> Change`.
  - Delivery: `Release -[INCLUDES]-> Change`; `Deployment -[DEPLOYS]-> Change | Release`; `Deployment -[DEPLOYED_TO]-> Component`.
- **Proving Source Citation**:
  - Deterministic events: `pdlc.spec.approved`, `pdlc.spec.changed`, `pdlc.requirement.changed`, `pdlc.design.section_changed`, `pdlc.design.approval_recorded`, `pdlc.ticket.created|updated|closed`, `pdlc.change.created|updated|reviewed|merged|committed`, `pdlc.testcaserun.finished`, `pdlc.release.published`, `pdlc.service.deployed` (all emit `method: declared, link_status: confirmed` where `link_policy` applies, plus implicit `DERIVED_FROM`).
  - Inferred/derived proposals: `extraction.propose` (`IMPLEMENTS`, `VERIFIES`, `link_status: proposed`) and `derived_proposals.VERIFIES` (`method: co_change, confidence: 0.3`).
- **Absent / Ambiguous Evidence Behavior**:
  - *Partial chain*: Report the verified prefix of the trail and explicitly mark where the trail ends (e.g., merged `Change` with no `DEPLOYS` edge).
  - *`proposed` vs `confirmed` links*: Under `admission.proposed_links`, display inferred links with confidence and **never** assert them as confirmed traceability.
  - *Composite-key ambiguity*: If `REQ-12` matches multiple `spec_version`s or `#412` matches multiple `repo`s, disambiguate via latest non-superseded version (per `admission.superseded_or_reversed: default: exclude`) or ask for clarification.
- **Interaction with Generic Intents & Multi-Intent Queries**:
  - `when` + `trace`: Include `pdlc.release.published` (`released_at`), `Deployment.started_at`, `TestRun.finished_at`.
  - `why` + `trace`: Merge `core_intent_weights.why` (`CITES`, `APPLIES_TO`) to surface the rationale alongside the delivery path.
- **Spanner Tests (Synthetic)**:
  - *Positive*: Seed `pdlc.ticket.created(tracker="jira", key="PAY-341", work_type="story")`, `pdlc.change.created(repo="synth/pay", number=55, work_items=[{tracker:"jira", external_key:"PAY-341"}])`, `pdlc.change.merged(repo="synth/pay", number=55, merge_sha="sha-55a")`, and `pdlc.service.deployed(service="pay-svc", environment="prod", artifact_id="sha-55a", repo="synth/pay", change_numbers=[55])`. Query: *"Where is PAY-341 deployed?"* → Must return `Deployment(prod, sha-55a, ...)` and `Component(pay-svc)` via `Change(synth/pay, 55) -[IMPLEMENTS]-> WorkItem(jira, PAY-341)` and `Deployment -[DEPLOYS]-> Change`, citing `pdlc.change.created` and `pdlc.service.deployed`.
  - *Forbidden-citation*: Add an abandoned change `pdlc.change.abandoned(repo="synth/pay", number=56)` linked to `PAY-341` and an unverified `proposed` link (`link_status: proposed, confidence: 0.3, method: co_change`) to `TestCase(synth/pay, t-99)`. Query: *"Confirm which tests and prod deployments delivered PAY-341"* → Must **forbid** citing `TestCase(synth/pay, t-99)` as confirmed verification and must not claim `Change(56)` was deployed.

---

### Task Card: `pdlc:completeness`

- **Status**: `existing declaration`
- **Purpose & Exclusions**:
  - *Workplace job*: Tech lead or release manager auditing coverage gaps—requirements lacking verified tests, merged changes lacking reviews, or specs lacking implementation.
  - *Justified because*: Graph traversal alone cannot answer absence questions; `completeness` dispatches to `plugin: missing_links` (set difference) and applies the three-state `link_policy.completeness_reports: [no_link, proposed_only, confirmed]`.
  - *Excludes*: Following present links (`trace`), checking if a spec is superseded (`status`), and pre-edit warnings (`preflight`).
- **Paraphrases & Near Miss**:
  - *Paraphrase 1*: "Which requirements in SPEC-10 have no confirmed test coverage?" → `pdlc:completeness`
  - *Paraphrase 2*: "List merged pull requests in synth/pay that lack a review." → `pdlc:completeness`
  - *Near miss*: "Which tests verify REQ-12?" → **`pdlc:trace`** (positive link traversal, not missing-link set difference).
- **Source Record & Key**: Target artifact sets—`Requirement([spec_id, spec_version, local_id])`, `Change([repo, number])`, `Spec([doc_id, version])`, `WorkItem([tracker, external_key])`, `DesignElement([doc_id, section_path, version])`.
- **Allowed Relationship Path, Direction & Endpoint**:
  - Absence checks over inbound edges:
    - `TestCase -[VERIFIES]-> Requirement | Spec | Change | WorkItem`
    - `Change | WorkItem -[IMPLEMENTS]-> WorkItem | Requirement | DesignElement`
    - `Review -[REVIEWS]-> Change`
    - `Spec | Requirement | DesignElement -[REFINES]-> Request | Spec | Requirement | DesignElement`
  - *(Note: `DesignApproval -[APPROVES]-> DesignElement` is not currently in `completeness.weights`; add in `2.2.0` if auditing unapproved designs.)*
- **Proving Source Citation**:
  - Existence of the audited artifact: `pdlc.requirement.changed`, `pdlc.change.merged`, `pdlc.spec.approved`, etc.
  - Absence / proposal status: absence of any `link_status: confirmed` edge from `pdlc.testcaserun.finished`, `pdlc.change.reviewed`, `pdlc.ticket.created|updated`, `pdlc.change.created|merged|committed`, alongside any `link_status: proposed` edges from `extraction.propose` / `derived_proposals` (`method: inferred | co_change`).
  - Also check `Change.ticket_exempt: true` (e.g., `MINOR:` commits) when auditing unlinked changes.
- **Absent / Ambiguous Evidence Behavior**:
  - *Three-state reporting (`link_policy.completeness_reports`)*: Explicitly distinguish **`no_link`** (zero edges) from **`proposed_only`** (only `link_status: proposed` edges exist—never counted as `confirmed` per `admission.proposed_links`) and **`confirmed`**.
  - *Unscoped audit*: If the user asks *"what is untested?"* without specifying a `Spec`, `repo`, or time window, clarify scope before scanning the entire tenant graph.
  - *Engine caveat*: `plugin: missing_links` and `read_time_threshold: per_edge_type_fitted` are **designed**, not verified from schema alone.
- **Interaction with Generic Intents & Multi-Intent Queries**:
  - `what` + `completeness`: Return itemized gaps grouped by `no_link` vs `proposed_only`.
  - `completeness` + `status`: Exclude `superseded`/`retired`/`abandoned` artifacts by default (`admission.superseded_or_reversed: default: exclude`, `terminal_states_reduce_importance`).
- **Spanner Tests (Synthetic)**:
  - *Positive*: Seed `pdlc.requirement.changed(spec_id="SPEC-10", spec_version="v1", local_id="R1", statement="Retry idempotently")` with zero `VERIFIES` edges, and `R2` with only a `link_status: proposed` (`method: co_change, confidence: 0.3`) `VERIFIES` edge from `TestCase(synth/pay, tc-2)`. Query: *"Which requirements in SPEC-10 v1 lack confirmed tests?"* → Must report `R1` as `no_link` and `R2` as `proposed_only`, citing `pdlc.requirement.changed`.
  - *Forbidden-citation*: Seed `R3` with `pdlc.testcaserun.finished(repo="synth/pay", test_id="tc-3", run_id="run-3", outcome="success", requirements=[{spec_id:"SPEC-10", spec_version:"v1", local_id:"R3"}])` (projects confirmed `VERIFIES`) and `R4` with a `rejected` link (`link_status: rejected`). Query for untested requirements → Must **forbid** listing `R3` as missing tests and must **forbid** citing `R2`'s `proposed` link or `R4`'s `rejected` link as `confirmed` coverage.

---

### Task Card: `pdlc:status`

- **Status**: `existing declaration`
- **Purpose & Exclusions**:
  - *Workplace job*: Engineer or architect verifying whether a decision, spec, or design section is still current/approved or has been superseded, reversed, amended, or contradicted.
  - *Justified because*: Overrides default admission (`admission.superseded_or_reversed.include_for_intents: [status, why]`, `label_as: superseded`), applies `prefer_types: [Spec]`, and weights revision/approval/conflict edges (`SUPERSEDES: 5`, `APPROVES: 5`, `AMENDS: 4`, `CONTRADICTS: 4`, `CITES: 4`, `APPLIES_TO: 3`, `REFINES: 3`, `DECIDED_BY: 2`).
  - *Excludes*: Downstream implementation/deployment trace (`trace`), dependency blast radius (`impact`), and general rationale queries without currency/supersession checks (generic `why`).
- **Paraphrases & Near Miss**:
  - *Paraphrase 1*: "Is the idempotency-key decision still valid, or was it replaced?" → `pdlc:status`
  - *Paraphrase 2*: "What is the latest approved version of the refunds HLD design?" → `pdlc:status`
  - *Near miss*: "What breaks if we change the refunds API?" → **`pdlc:impact`**, not `status`.
- **Source Record & Key**: `Spec([doc_id, version])`, `Decision([content_hash])`, `DesignElement([doc_id, section_path, version])`, `DesignApproval([approval_id])`.
- **Allowed Relationship Path, Direction & Endpoint**:
  - `Decision | Spec | DesignElement -[SUPERSEDES]-> Decision | Spec | DesignElement` (core edge extension)
  - `DesignApproval -[APPROVES]-> DesignElement`
  - `Decision -[AMENDS]-> Decision` (`kind: builds_on | updates | replaces_part`)
  - `Decision | Constraint -[CONTRADICTS]-> Decision | Constraint` (core edge extension; **no projection/extraction rule yet**)
  - `Spec | Change -[CITES]-> Decision | Constraint | DesignElement | Lesson | Requirement` (`pinned_position`)
  - `Decision -[APPLIES_TO]-> Component | Requirement | DesignElement | Change`
  - `Decision | Constraint -[DECIDED_BY]-> core:Entity` (**no projection rule yet**)
  - `Spec | Requirement | DesignElement -[REFINES]-> Request | Spec | Requirement | DesignElement`
- **Proving Source Citation**:
  - `pdlc.spec.changed` / `pdlc.spec.approved` (`version`, `supersedes_version`, `content_hash`, `source_uri`, `cited_node_ids`).
  - `pdlc.design.section_changed` (`doc_id`, `section_path`, `version`, `supersedes_version`).
  - `pdlc.design.approval_recorded` (`approval_id`, `reviewer`, `verdict: approved`, `recorded_at` — note schema caveat: *source assertion about an exact design revision, not cryptographic attestation*).
  - `pdlc.decision.recorded` (`statement`, `rationale`, `supersedes_hash`, `applies_to_node_ids`) and LLM-proposed `AMENDS` (`link_status: proposed`).
- **Absent / Ambiguous Evidence Behavior**:
  - *Superseded artifact found*: Include it, explicitly label it `superseded` (or `reversed`), and point to the superseding revision; when both an RFC/Decision and an approved `Spec` address the same contract, prioritize `Spec` (`prefer_types: [Spec]`).
  - *Unconfirmed `AMENDS`*: Surface with confidence and `proposed` status; do not declare the prior decision overturned without a confirmed `SUPERSEDES` or `reversed` lifecycle state.
  - *Missing `CONTRADICTS`/`DECIDED_BY` data*: Report only recorded approvals/supersessions; do not claim "no contradictions exist" as a verified negative when no `CONTRADICTS` producer is wired.
- **Interaction with Generic Intents & Multi-Intent Queries**:
  - `why` + `status`: Both intents are admitted in `admission.superseded_or_reversed.include_for_intents`, allowing historical rationale + supersession chain together.
  - `who_is` + `status`: Uses `DesignApproval.reviewer` (projected) and `DECIDED_BY` (when populated).
- **Spanner Tests (Synthetic)**:
  - *Positive*: Seed `pdlc.design.section_changed(doc_id="HLD-REFUND", section_path="retries", version="v1", kind="hld", body="Retry 3x")`, `pdlc.design.section_changed(doc_id="HLD-REFUND", section_path="retries", version="v2", kind="hld", body="Retry with idempotency key", supersedes_version="v1")`, and `pdlc.design.approval_recorded(approval_id="APR-7", reviewer="alice-synth", doc_id="HLD-REFUND", section_path="retries", version="v2", verdict="approved")`. Query: *"What is the latest approved version of HLD-REFUND retries?"* → Must return `DesignElement(HLD-REFUND, retries, v2)` as current/approved, label `v1` as `superseded`, and cite `pdlc.design.section_changed` + `pdlc.design.approval_recorded`.
  - *Forbidden-citation*: Seed an unapproved draft `v3` (`pdlc.design.section_changed(..., version="v3", supersedes_version=null)`) with no `APPROVES` edge, and an approval `APR-1` pointing only to superseded `v1`. Query for latest approved version → Must **forbid** citing `v3` as approved and must **forbid** citing `APR-1` as approving `v2` or `v3`.

---

### Task Card: `pdlc:impact`

- **Status**: `existing declaration` *(caveat: `DEPENDS_ON`, `CONSTRAINS`, and `OWNED_BY` have no deterministic projection rules in v2.1.0, and `OWNED_BY` direction conflicts with `direction: inbound`)*
- **Purpose & Exclusions**:
  - *Workplace job*: Engineer assessing blast radius before modifying a component, API, work item, or requirement—what depends on it, what constraints govern it, and what incidents affect it.
  - *Justified because*: Restricts traversal to `direction: inbound` and weights dependency/governance/incident edges (`DEPENDS_ON: 5`, `CONSTRAINS: 4`, `AFFECTS: 3`, `OWNED_BY: 2`).
  - *Excludes*: Pre-edit lessons/reverts/test failures (`preflight`), delivery trace (`trace`), and pure owner lookups (generic `who_is`).
- **Paraphrases & Near Miss**:
  - *Paraphrase 1*: "What depends on the ledger component and what constraints apply to it?" → `pdlc:impact`
  - *Paraphrase 2*: "What is the blast radius if we change the refunds service?" → `pdlc:impact`
  - *Near miss*: "Anything I should watch out for—lessons or reverted PRs—before editing refund/retry.py?" → **`pdlc:preflight`**, not `impact`.
- **Source Record & Key**: `Component([catalog_name])`, `WorkItem([tracker, external_key])`, `Requirement([spec_id, spec_version, local_id])`, `DesignElement([doc_id, section_path, version])`.
- **Allowed Relationship Path, Direction & Endpoint**:
  - Inbound to target:
    - `WorkItem | Component -[DEPENDS_ON]-> WorkItem | Component` (`kind: blocks | needs`) — *schema-declared; no projection rule in v2.1.0*.
    - `Constraint -[CONSTRAINS]-> Requirement | DesignElement | Component | WorkItem` (`scope`) — *`Constraint` extracted from prose; `CONSTRAINS` edge has no projection/extraction rule in v2.1.0*.
    - `Incident -[AFFECTS]-> Component` — *projected by `pdlc.incident.detected`*.
  - Direction mismatch note: `Component | WorkItem | Request | Incident -[OWNED_BY]-> Team | core:Entity` is **outbound** from `Component`, conflicting with `impact.direction: inbound` (recommend moving owner enrichment to outbound fallback or `2.2.0` per-edge direction config).
- **Proving Source Citation**:
  - Currently projected: `pdlc.incident.detected` (`AFFECTS`), `pdlc.service.deployed` (`Component` creation).
  - Designed/pending producers: Catalog/tracker events populating `DEPENDS_ON`, `CONSTRAINS`, and `OWNED_BY` (plus `core:observation.input` / spec extraction for `Constraint` nodes).
- **Absent / Ambiguous Evidence Behavior**:
  - *No `DEPENDS_ON` / `CONSTRAINS` edges*: Clearly state that no dependency or constraint edges are recorded (and note if dependency ingestion is unpopulated) rather than declaring "zero blast radius".
  - *Unconfirmed `AFFECTS` (`link_policy`)*: Display `proposed` links with confidence; do not report them as confirmed service impact.
- **Interaction with Generic Intents & Multi-Intent Queries**:
  - `who_is` + `impact`: Composes `core_intent_weights.who_is` (`OWNED_BY: 5`) to identify owning `Team`s of affected dependent `Component`s.
  - `impact` + `preflight`: Combines inbound blast radius (`DEPENDS_ON`, `CONSTRAINS`) with file/component warnings (`TOUCHES`, `LEARNED_FROM`, `REVERTS`).
- **Spanner Tests (Synthetic)**:
  - *Positive*: Seed `Component(ledger)` and `Component(checkout)` with confirmed `Component(checkout) -[DEPENDS_ON {kind:"needs"}]-> Component(ledger)` plus `pdlc.incident.detected(incident_id="PDLC-INC-12", service="ledger", severity="sev2", description="Ledger timeout")` (`AFFECTS`). Query: *"What depends on or affects the ledger component?"* → Must return `Component(checkout)` (via inbound `DEPENDS_ON`) and `Incident(PDLC-INC-12)` (via inbound `AFFECTS`).
  - *Forbidden-citation*: Seed an **outbound** dependency `Component(ledger) -[DEPENDS_ON {kind:"needs"}]-> Component(postgres-cluster)`. Query: *"What depends on the ledger component?"* → Must **forbid** citing `Component(postgres-cluster)` as a dependent of `ledger` (wrong direction; violates `direction: inbound`).

---

### Task Card: `pdlc:preflight`

- **Status**: `existing declaration` *(caveat: `TOUCHES`, `AFFECTS`, `RAN_AGAINST`, `REVERTS`, `APPLIES_TO` are projected/extracted; `LEARNED_FROM`, `CONSTRAINS`, `ATTRIBUTED_TO` currently lack projection/extraction rules)*
- **Purpose & Exclusions**:
  - *Workplace job*: Developer about to edit a file, component, or module asking for operational gotchas—pinned constraints, lessons learned, prior reverted changes, failing test runs, active decisions, and open incidents.
  - *Justified because*: Aggregates safety-critical evidence across 8 risk/context edges (`LEARNED_FROM: 5`, `CONSTRAINS: 5`, `TOUCHES: 5`, `AFFECTS: 4`, `APPLIES_TO: 4`, `REVERTS: 4`, `RAN_AGAINST: 3`, `ATTRIBUTED_TO: 3`) while respecting `lifecycle.decay.Constraint: {class: pinned, compressible: false}` and `admission.untrusted_uncorroborated: exclude_from_action_context`.
  - *Excludes*: Downstream consumer blast radius (`impact`), spec currency audits (`status`), and full requirement-to-prod delivery trace (`trace`).
- **Paraphrases & Near Miss**:
  - *Paraphrase 1*: "Anything I should know before editing `refund/retry.py`?" → `pdlc:preflight`
  - *Paraphrase 2*: "What warnings, constraints, or past reverts exist on the refunds component?" → `pdlc:preflight`
  - *Near miss*: "Who owns the refunds component?" → **Generic `who_is`** (`core_intent_weights.who_is`), not `preflight`.
- **Source Record & Key**: `Component([catalog_name])` (via `path_prefixes` matching file path), `Change([repo, number])`, `Requirement`, `DesignElement`.
- **Allowed Relationship Path, Direction & Endpoint**:
  - `Change -[TOUCHES]-> Component` (derived via `path_prefixes` match on `pdlc.change.merged`)
  - `Change -[REVERTS]-> Change` (projected on `pdlc.change.merged`)
  - `TestRun -[RAN_AGAINST]-> Change` (projected on `pdlc.testcaserun.finished`) *(note: `EXECUTES -> TestCase` is not currently in `preflight.weights`)*
  - `Incident -[AFFECTS]-> Component` (projected on `pdlc.incident.detected`)
  - `Decision -[APPLIES_TO]-> Component | Requirement | DesignElement | Change` (projected on `pdlc.decision.recorded` or extracted)
  - `Constraint -[CONSTRAINS]-> Component | Requirement | DesignElement | WorkItem` *(schema-declared; edge producer pending)*
  - `Lesson -[LEARNED_FROM]-> Incident | Change` *(schema-declared; `Lesson` extracted, edge producer pending)*
  - `Incident -[ATTRIBUTED_TO]-> Change | WorkItem` *(schema-declared; edge producer pending)*
- **Proving Source Citation**:
  - Deterministic: `pdlc.change.merged` (`files`, `TOUCHES`, `REVERTS`), `pdlc.testcaserun.finished` (`outcome`, `RAN_AGAINST`), `pdlc.incident.detected` (`AFFECTS`), `pdlc.decision.recorded` (`APPLIES_TO`).
  - Extracted prose: `extraction.propose` from `pdlc.design.section_changed`, `pdlc.spec.approved`, `core:observation.input` (`Constraint`, `Lesson`, `Decision`, `APPLIES_TO` with `max_confidence` caps 0.6–0.8).
- **Absent / Ambiguous Evidence Behavior**:
  - *Untrusted/uncorroborated claims*: Exclude from action context per `admission.untrusted_uncorroborated: {default: exclude_from_action_context, available_via: lookup_untrusted}`.
  - *Pinned constraints*: Never summarize away active `Constraint` nodes (`compressible: false`).
  - *File path matches no `Component.path_prefixes`*: Fall back to `Change.files` / text search or clarify which `Component` / `repo` is being edited; never assert "all clear" when `CONSTRAINS`/`LEARNED_FROM` have no ingested records.
- **Interaction with Generic Intents & Multi-Intent Queries**:
  - `personalize` + `preflight`: Could tailor warning presentation style while keeping `Constraint` nodes verbatim (`compressible: false`).
  - `preflight` + `status`: Excludes `superseded`/`reversed` decisions by default (since `preflight` is not in `superseded_or_reversed.include_for_intents`) unless combined with `status`.
- **Spanner Tests (Synthetic)**:
  - *Positive*: Seed `Component(refunds, repo="synth/pay", path_prefixes=["refund/"])`, `pdlc.change.merged(repo="synth/pay", number=70, title="Batch retry", files=["refund/retry.py"])`, `pdlc.change.merged(repo="synth/pay", number=71, title="Revert \"Batch retry (#70)\"", files=["refund/retry.py"])` (projects `TOUCHES` + `REVERTS`), and `pdlc.testcaserun.finished(repo="synth/pay", test_id="t-retry", run_id="r-71", outcome="failure", change_number=70)`. Query: *"What should I know before editing refund/retry.py?"* → Must surface `Change(71) -[REVERTS]-> Change(70)` and failing `TestRun(r-71)` citing `pdlc.change.merged` and `pdlc.testcaserun.finished`.
  - *Forbidden-citation*: Seed a `superseded` `Decision(hash-old)` (`APPLIES_TO -> Component(refunds)`) and an untrusted uncorroborated `Lesson(hash-untrusted)` (`source_trust` below allowlist). Query: *"Anything I should know before editing refund/retry.py?"* → Must **forbid** citing `Decision(hash-old)` as active guidance (excluded by `admission.superseded_or_reversed`) and must **forbid** injecting `Lesson(hash-untrusted)` into action context (`admission.untrusted_uncorroborated`).

---

### Task Card: `pdlc:incident_investigation` *(Proposed)*

- **Status**: `proposed using existing data` *(for `OCCURRED_ON`, `DEPLOYS`, `AFFECTS`, `REVERTS`; `ATTRIBUTED_TO`, `REMEDIATES`, `RAISES` are schema-declared and need projection rules in `2.2.0`)*
- **Purpose & Exclusions**:
  - *Workplace job*: On-call engineer using `pdlc:Incident` (CDEvents) investigating which service component was affected, which deployment the incident occurred on, which merged changes were deployed, and whether any change reverted or remediated it.
  - *Reason for proposal*: `pdlc.incident.detected` already projects `Incident -[AFFECTS]-> Component` and `Incident -[OCCURRED_ON]-> Deployment`, and `pdlc.service.deployed`/`pdlc.change.merged` already project `Deployment -[DEPLOYS]-> Change` and `Change -[REVERTS]-> Change`—yet **none** of `pdlc`'s 5 existing intents (nor `core_intent_weights.why`) weights `OCCURRED_ON` or `REMEDIATES` or connects `Incident -> Deployment -> Change -> Reverts`.
  - *Proposed retrieval config*: `weights: {OCCURRED_ON: 5, DEPLOYS: 5, ATTRIBUTED_TO: 5, REMEDIATES: 5, AFFECTS: 4, REVERTS: 4, RAISES: 3}`, `max_depth: 3`.
  - *Excludes*: Forward requirement-to-deployment traceability (`trace`), pre-edit developer warnings (`preflight`), and `incops:R01Incident` queries seeded by `INC-\d+` (handoff to `incops:deployment_history`).
- **Paraphrases & Near Miss**:
  - *Paraphrase 1*: "Which deployment and PRs are tied to incident PDLC-INC-12?" → `pdlc:incident_investigation`
  - *Paraphrase 2*: "What service did outage PDLC-INC-12 hit, and was the offending change reverted?" → `pdlc:incident_investigation`
  - *Near miss*: "Which rollout was linked to INC-401?" *(when tenant uses `incops` with `INC-\d+`)* → **Cross-domain handoff to `incops:deployment_history`** (avoid competing with `incops` key pattern).
- **Source Record & Key**: `Incident([incident_id])` (seeded in `pdlc`), optionally `Component([catalog_name])`.
- **Allowed Relationship Path, Direction & Endpoint**:
  - Currently projected:
    - `Incident(incident_id) -[OCCURRED_ON]-> Deployment(environment, artifact_id, started_at) -[DEPLOYS]-> Change(repo, number)`
    - `Incident(incident_id) -[AFFECTS]-> Component(catalog_name)`
    - `Change(repo, number) -[REVERTS]-> Change(repo, number)`
  - Schema-declared (needs projection in `2.2.0`):
    - `Incident -[ATTRIBUTED_TO]-> Change | WorkItem`
    - `Change -[REMEDIATES]-> Incident`
    - `Incident -[RAISES]-> Request`
- **Proving Source Citation**:
  - `pdlc.incident.detected` (`incident_id`, `service`, `environment`, `artifact_id` → `AFFECTS`, `OCCURRED_ON` via `to_latest` matching `Deployment`), `pdlc.incident.resolved` (`summary`), `pdlc.service.deployed` (`DEPLOYS`), `pdlc.change.merged` (`merge_sha`, `REVERTS`).
- **Absent / Ambiguous Evidence Behavior**:
  - *No `artifact_id` on `pdlc.incident.detected`*: `OCCURRED_ON` (`when: $.artifact_id`) is not projected; report `AFFECTS -> Component` only and state no deployment artifact was recorded on the incident.
  - *Unconfirmed attribution*: `ATTRIBUTED_TO` and `REMEDIATES` are governed by `link_policy`; show `proposed` links with confidence, never as confirmed root cause.
  - *Dual-pack overlap (`incops` + `pdlc`)*: If both `incops:R01Incident` and `pdlc:Incident` are granted and query uses `INC-\d+`, route to `incops` unless a `pdlc:Incident` ID is matched, or clarify if records exist in both packs.
- **Interaction with Generic Intents & Multi-Intent Queries**:
  - `why` + `incident_investigation`: Combines `OCCURRED_ON -> DEPLOYS -> Change` with `ATTRIBUTED_TO` and `RAISES`.
  - `when` + `incident_investigation`: Surfaces `Deployment.started_at` and incident lifecycle transitions (`detected` → `resolved`).
- **Spanner Tests (Synthetic)**:
  - *Positive*: Seed `pdlc.change.merged(repo="synth/pay", number=80, merge_sha="sha-80z", title="Optimize pool")`, `pdlc.service.deployed(service="pay-svc", environment="prod", artifact_id="sha-80z", repo="synth/pay", change_numbers=[80])`, `pdlc.incident.detected(incident_id="PDLC-INC-12", service="pay-svc", severity="sev1", description="Pool exhaustion", environment="prod", artifact_id="sha-80z")`, and `pdlc.change.merged(repo="synth/pay", number=81, title="Revert \"Optimize pool (#80)\"")`. Query: *"Which deployment and changes are tied to PDLC-INC-12?"* → Must return `Component(pay-svc)`, `Deployment(prod, sha-80z, ...)`, `Change(synth/pay, 80)`, and revert `Change(synth/pay, 81)` citing `pdlc.incident.detected`, `pdlc.service.deployed`, and `pdlc.change.merged`.
  - *Forbidden-citation*: Seed an earlier deployment `pdlc.service.deployed(service="pay-svc", environment="prod", artifact_id="sha-79y", repo="synth/pay", change_numbers=[79])` (`Change(79)`) not referenced by `OCCURRED_ON`. Query for `PDLC-INC-12` → Must **forbid** citing `Deployment(prod, sha-79y)` or `Change(synth/pay, 79)` as the deployment on which `PDLC-INC-12` occurred.

---

## Cross-Pack Overlap & Domain-Owner Action Matrix

| Overlap / Gap | Affected Packs | Nature of Risk | Recommended Resolution |
| :--- | :--- | :--- | :--- |
| `incops:R01Incident` vs `pdlc:Incident` | `incops`, `pdlc`, `support` | Duplicate incident entity & deployment edges (`ASSOCIATED_DEPLOYMENT` vs `OCCURRED_ON`); `support` only links to `incops:R01Incident` | Decide canonical incident model per tenant tier; gate `pdlc:incident_investigation` vs `incops:deployment_history` by pack eligibility & key pattern |
| `generic.note.recorded` & `generic.handoff.logged` in `sales` | `sales`, `core` | `generic.*` event namespace owned by `sales` risks collision with other packs | Keep in `sales` v1.x for compatibility; migrate to `core` or `sales.*` in `sales` v2.0.0 |
| Composite keys (`[scope, *_key]`) vs single-part `key_patterns` | `incops`, `sales` | `INC-\d+` and `DEAL-\d+` omit `scope`, risking cross-scope ambiguity | Enforce clarification when >1 `scope` matches; never merge edges across scopes |
| Unseeded / unlinked nodes | `sales` (`R01Handoff`, `R01Note`), `pdlc` (`Request`, `Deployment`, `Team`) | Nodes exist in schema but cannot seed retrieval directly | Add `Request`/`Deployment`/`Team` to `pdlc.seed_types` (v2.2.0); add `HANDOFF_FOR` + seed in `sales` (v1.1.0) if `deal_handoff` is approved |
| Missing `text_fields` | `support` (`SupportTicket`), `sales` (`SalesCommitment`), `incops` (`confirmed_root_cause`, `service`) | Queries without exact regex IDs (`TKT-\d+`, `CMT-\d+`) cannot fall back to lexical search | Add `text_fields` in respective `1.1.0` minor bumps |
| Unprojected weighted edges & `impact` direction mismatch | `pdlc` | `DEPENDS_ON`, `CONSTRAINS`, `OWNED_BY`, `DECIDED_BY`, `ATTRIBUTED_TO`, `REMEDIATES`, `RAISES`, `LEARNED_FROM`, `CONTRADICTS` have no projection rules; `OWNED_BY` is outbound while `impact` is `direction: inbound` | Assign `pdlc` owner (currently `TBD`), wire projection rules, and fix `OWNED_BY` handling in `pdlc` v2.2.0 |
