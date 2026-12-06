# Sales

**Candidate business owner:** Sales

**Proposed ontology families:** CRM, pipeline, commercial terms, renewal and compensation

Owns commercial commitments and bookings. Software Delivery supplies shipment evidence and Finance owns accounting treatment.

Proposed records and relationships. Tenant-pack verification belongs to Wave 2.

**Owner:** Chief Revenue Officer (Sales Operations for process and data). **Adjacent families:** Marketing (leads), Finance (billing, revenue, commissions), Legal (contracts), Customer Support and Customer Success (post-sale), Security (assurance), product management (roadmap).
**Owner:** Chief Revenue Officer (CRO) / VP of Sales | **Adjacent Families:** Finance, Legal, Security, Customer Support, Software Delivery

## Lead and Account Management

### Lead qualification

*Role/system:* sales development and account executives; CRM. *Lifecycle:* lead → qualified → converted or disqualified; account prospect → customer → former customer.

**Proposed records and links** — lead ↔ source, company, contact, score, owner.

- **F7.1.1** · qualify an inbound lead. [F7.1.1](../discovery/fable.md#L245)
  - [company size, need, existing account match, consent]. Now: current status and owner. As-of: the source and campaign at creation, for attribution.
- **N7.1.1** · Route inbound enterprise demo request, resolve account hierarchy conflicts, and qualify Stage-2 pipeline. [N7.1.1](../discovery/neon.md#L190)
  - (*Facts:* firmographics, parent-child account match, active territory rules, qualification criteria; *Current vs PIT:* Current=live account owner and opportunity stage; PIT=owner and territory rules active when the lead was created or opportunity closed).
  - Additional proposed evidence: `Lead -> Contact -> Account -> TerritoryRule -> Opportunity -> Owner`.

### Account and contact data

*Role/system:* sales development and account executives; CRM. *Lifecycle:* lead → qualified → converted or disqualified; account prospect → customer → former customer.

**Proposed records and links** — account ↔ parent company, contacts, owner, territory, contracts.

- **F7.1.2** · merge duplicate accounts. [F7.1.2](../discovery/fable.md#L246)
  - [matching identifiers, open opportunities, linked contracts and cases]. Now: the current hierarchy. As-of: the account owner on the date a deal closed.

### Territory and assignment

*Role/system:* sales development and account executives; CRM. *Lifecycle:* lead → qualified → converted or disqualified; account prospect → customer → former customer.

**Proposed records and links** — territory ↔ rule, representative, accounts, effective dates.

- **F7.1.3** · reassign accounts after a departure. [F7.1.3](../discovery/fable.md#L247)
  - [territory rules, open opportunities, quota impact]. Now: the current owner. As-of: the owner at booking, which decides commission.
  - Same job, additional example: Reassign accounts after mid-quarter AE departure and apply split-credit rules to late-stage deals. [N7.1.3](../discovery/neon.md#L192)
  - (*Facts:* departing/receiving reps, opportunity stage at transfer, holdover policy, quota adjustments; *Current vs PIT:* Current=live account book of business; PIT=pre-transfer opportunity ownership and split percentages frozen for commission credit).
  - Additional proposed evidence: `Account -> TerritoryVersion -> ReassignmentRule -> OpportunitySplit -> RepQuota`.

## Opportunity and Forecast

### Opportunity management

*Role/system:* account executive and sales manager; CRM. *Lifecycle:* open → stages → commit → closed won or lost.

**Proposed records and links** — opportunity ↔ account, contacts, products, amount, stage, close date.

- **F7.2.1** · prepare a deal review. [F7.2.1](../discovery/fable.md#L252)
  - [stage history, next steps, stakeholders, risks]. Now: the current stage and amount. As-of: the stage and amount at an earlier forecast date.
- **SLS-DL-01** · Where does deal X stand, what non-standard terms or approvals remain open, and can it close this quarter? (preserved legacy wording).
  - Required evidence: sales.deal.created, sales.deal.updated, sales.deal.closed -> R01Deal(scope, deal_key){stage, outcome, summary, note, closing_note, amount_usd, final_amount_usd}; no commercial-terms, deal-approval, or close-quarter fields/events exist

### Forecasting

*Role/system:* account executive and sales manager; CRM. *Lifecycle:* open → stages → commit → closed won or lost.

**Proposed records and links** — forecast ↔ opportunities, category, submitter, snapshot.

- **F7.2.2** · explain forecast movement since last week. [F7.2.2](../discovery/fable.md#L253)
  - [two snapshots, changed deals]. Now: the live pipeline. As-of: frozen weekly snapshots, which are the only way to answer what was forecast.
- **N7.1.2** · Run weekly forecast call and compare current commit against historical stage-conversion benchmarks. [N7.1.2](../discovery/neon.md#L191)
  - (*Facts:* weighted pipeline, commit/best-case categories, close dates, push counts; *Current vs PIT:* Current=live rolling quarter forecast; PIT=weekly locked pipeline snapshot as of Week-4 of prior quarters for accuracy/slippage analysis).
  - Additional proposed evidence: `Opportunity -> StageHistory -> ForecastSnapshot -> Quota -> Rep/Segment`.
- **SLS-DL-03** · Which commit-forecast deals pushed close dates repeatedly or lack technical/buyer sign-off late in the quarter? (preserved legacy wording).
  - Required evidence: sales.deal.updated upserts R01Deal(scope, deal_key){stage, update_seq, note, amount_usd} in place with no forecast category, close date history, or sign-off edges; pdlc.retrieval.intents.completeness (plugin: missing_links) applies only to pdlc edges VERIFIES, IMPLEMENTS, REVIEWS, REFINES

### Win and loss analysis (historical)

*Role/system:* account executive and sales manager; CRM. *Lifecycle:* open → stages → commit → closed won or lost.

**Proposed records and links** — closed opportunity ↔ reason, competitor, cycle length.

- **F7.2.3** · analyse losses to one competitor. [F7.2.3](../discovery/fable.md#L254)
  - [closed-lost deals, reasons, segments]. Now: not applicable. As-of: the closed outcomes over a fixed period.
- **SLS-DL-12a** · What reasons did sellers record for losses this quarter? (preserved legacy wording).
  - Required evidence: CRM closed-lost reason codes citing missing roadmap items

## Quote to Contract

### Quoting and pricing

*Role/system:* deal desk; quoting tool and contract repository. *Lifecycle:* quote → approval → negotiation → signature → booking → handoff.

**Proposed records and links** — quote ↔ opportunity, price book, products, discount, term.

- **F7.3.1** · build a renewal quote with uplift. [F7.3.1](../discovery/fable.md#L259)
  - [current contract, price book, uplift rule]. Now: the current price book. As-of: the price book version the quote used.
- **N7.2.1** · Configure multi-year tiered subscription quote and route >25% discount to VP Sales/Finance. [N7.2.1](../discovery/neon.md#L197)
  - (*Facts:* active price book, seat/usage minimums, multi-year ramp, discount authority matrix; *Current vs PIT:* Current=active quote version under negotiation; PIT=price book version and discount policy valid when the quote was approved/signed).
  - Additional proposed evidence: `Opportunity -> Quote -> PriceBook/SKU -> DiscountApproval -> Approver`.

### Discount and non-standard approval (exceptional; shared with Finance and Legal)

*Role/system:* deal desk; quoting tool and contract repository. *Lifecycle:* quote → approval → negotiation → signature → booking → handoff.

**Proposed records and links** — approval ↔ quote, discount level, non-standard terms, approver chain.

- **F7.3.2** · route a deep-discount request. [F7.3.2](../discovery/fable.md#L260)
  - [discount, margin, approval matrix, precedent]. Now: pending approvals. As-of: the matrix and approver authority at approval time.
- **N7.2.2** · Route custom 99.99% SLA and committed SSO feature delivery clause for cross-functional approval. [N7.2.2](../discovery/neon.md#L198)
  - (*Facts:* standard vs requested clause, engineering delivery date, Finance rev-rec hold risk, exec sign-off; *Current vs PIT:* Current=active contractual obligations per customer; PIT=exact custom commitment accepted at signature and whether it deferred revenue recognition).
  - Additional proposed evidence: `Quote -> MSA/OrderForm -> RedlineException -> RoadmapCommitment -> FunctionalSignOff(Legal/Sec/Prod)`.
- **SLS-DL-02** · Does this quote include custom discounts, payment terms, uptime SLAs, or opt-outs requiring Deal Desk, Finance, or Support sign-off? (preserved legacy wording).
  - Required evidence: No quote node/event, discount/payment-term/uptime-SLA/opt-out fields, or Deal Desk/Legal/Finance/Support sign-off edges exist in sales, finance, procure, or support
- **SLS-DL-05** · Which late-stage or closed deals contain delivery promises with no approved Engineering/Product owner or linked delivery item? (preserved legacy wording).
  - Required evidence: sales:R01Deal(scope, deal_key){stage, outcome}; generic.handoff.logged -> sales:LINKED_CHANGE (R01Deal -> pdlc:Change when $.deal_scope); sales:SalesCommitment(commitment_id) -> sales:FULFILLED_BY_RELEASE -> pdlc:Release; pdlc:WorkItem declares OWNED_BY with no projection writer; pdlc:completeness (plugin: missing_links) covers only VERIFIES, IMPLEMENTS, REVIEWS, REFINES

### Contract execution and booking (shared with Finance)

*Role/system:* deal desk; quoting tool and contract repository. *Lifecycle:* quote → approval → negotiation → signature → booking → handoff.

**Proposed records and links** — contract ↔ order form, signatories, start date, products, billing terms.

- **F7.3.3** · validate a booking. [F7.3.3](../discovery/fable.md#L261)
  - [signed document, quote match, start date, purchase order from customer]. Now: active contract. As-of: the terms as signed, before amendments.
  - Same job, additional example: Audit countersigned order form for booking completeness and trigger automated tenant/billing creation. [N7.2.3](../discovery/neon.md#L199)
  - (*Facts:* signature validity, start/billing dates, SKU quantities, billing contact, technical contact; *Current vs PIT:* Current=active customer entitlement state; PIT=exact booked ACV/TCV and contract terms captured on the booking date).
  - Additional proposed evidence: `Opportunity -> SignedOrderForm -> BookingVerification -> BillingSub -> TenantProvisioning -> CSMHandoff`.
- **SLS-DL-10** · Which closed deals carry go-live or feature-acceptance conditions gating billing or allowing customer opt-out? (preserved legacy wording).
  - Required evidence: sales.deal.closed -> R01Deal(scope, deal_key){outcome, final_amount_usd, closing_note} and sales.salescommitment.recorded -> SalesCommitment(commitment_id){account, promise, signed_on}; no acceptance-clause, billing-gate, opt-out, or Finance AR schema exists
- **SLS-DL-11** · What was promised at initial sale vs added in amendments/renewals for account X, and who approved each exception? (preserved legacy wording).
  - Required evidence: sales.salescommitment.recorded -> SalesCommitment(commitment_id){account, promise, signed_on} and sales.deal.created/updated/closed -> R01Deal(scope, deal_key){account, outcome, closing_note}; core:SUPERSEDES is extended only to pdlc Decision/Spec/DesignElement (not sales types); no amendment/renewal lineage or exception-approval schema exists in sales

### Sales-to-delivery handoff (shared with Support and Customer Success)

*Role/system:* deal desk; quoting tool and contract repository. *Lifecycle:* quote → approval → negotiation → signature → booking → handoff.

**Proposed records and links** — handoff ↔ account, commitments, contacts, entitlement.

- **SLS-DL-04** · summarise commitments made during the sale. [F7.3.4](../discovery/fable.md#L262)
  - [notes, non-standard terms, promised dates]. Now: open onboarding tasks. As-of: what was promised at signature.
- **SLS-DL-04** · What features, integrations, certifications, or go-live dates did we promise customer X, and are they contractual or verbal? (preserved legacy wording).
  - Required evidence: sales.salescommitment.recorded -> SalesCommitment(commitment_id){account, promise, signed_on} (seed pattern CMT-\d+ only); generic.note.recorded -> R01Note(scope, note_key){summary, author_role, topic} (not in retrieval.seed_types, unlinked)
- **SLS-DL-06** · After deal X closed-won, were custom SLAs, delivery dates, and scope cleanly transferred to Support and Delivery? (preserved legacy wording).
  - Required evidence: sales.deal.closed -> R01Deal(scope, deal_key){outcome, closing_note}; generic.handoff.logged -> R01Handoff(scope, handoff_key){deal_key, deal_scope, repo, number, summary, from_session, to_session} and sales:LINKED_CHANGE (R01Deal -> pdlc:Change when $.deal_scope); sales.retrieval.intents.dealchange
- **SLS-DL-08** · Did an AE or SE make an RFP answer or email promise ('coming in Q3') that bypassed Deal Desk and contract capture? (preserved legacy wording).
  - Required evidence: generic.note.recorded -> sales:R01Note(scope, note_key){summary, author_role, topic} (not in retrieval.seed_types, no account/deal link); sales.salescommitment.recorded -> SalesCommitment(commitment_id){account, promise, signed_on}; no email/call/RFP ingestion, Deal Desk workflow, or contract-capture edges exist

## Renewals, Expansion and Compensation

### Renewal management

*Role/system:* account manager and sales operations; CRM and commission tool. *Lifecycle:* renewal opened → risk assessed → negotiated → renewed, changed or churned.

**Proposed records and links** — renewal ↔ contract, end date, usage, health signals, open cases.

- **F7.4.1** · assess renewal risk. [F7.4.1](../discovery/fable.md#L267)
  - [usage trend, support history, incidents, sponsor changes]. Now: current health. As-of: the health and usage when the last renewal was signed.
- **SLS-DL-09a** · Which commitments on this renewal have a linked release, and were they fulfilled on time? (preserved legacy wording).
  - Required evidence: Closed-deal commitments reconciled with Software Delivery completion status
- **SLS-DL-13** · Which customer renewals are due in the next 90 days, at what ARR, and who owns each? (preserved legacy wording).
  - Required evidence: renewal opportunity/contract dates ARR amounts account/renewal owner (AE vs CSM ownership unresolved)

### Expansion and amendment

*Role/system:* account manager and sales operations; CRM and commission tool. *Lifecycle:* renewal opened → risk assessed → negotiated → renewed, changed or churned.

**Proposed records and links** — amendment ↔ contract, added products, co-term date.

- **F7.4.2** · quote added seats co-termed to the contract end. [F7.4.2](../discovery/fable.md#L268)
  - [contract, seats, proration]. Now: current entitlement. As-of: entitlement before the amendment.
  - Same job, additional example: Structure mid-term seat expansion co-termed to annual renewal date and process quote. [N7.3.1](../discovery/neon.md#L204)
  - (*Facts:* current committed seats, active usage overage, remaining term days, contractual uplift cap; *Current vs PIT:* Current=combined live ARR and active entitlement ceiling; PIT=pre-amendment base ARR vs incremental expansion ARR effective on amendment date).
  - Additional proposed evidence: `Account -> BaseContract -> Amendment/RenewalOpp -> ProductUsage -> HealthScore`.

### Churn and downgrade (exceptional)

*Role/system:* account manager and sales operations; CRM and commission tool. *Lifecycle:* renewal opened → risk assessed → negotiated → renewed, changed or churned.

**Proposed records and links** — churn record ↔ account, reason, end date, data-return obligation.

- **F7.4.3** · process a non-renewal. [F7.4.3](../discovery/fable.md#L269)
  - [notice received date, notice clause, end date, offboarding steps]. Now: accounts under notice. As-of: whether notice arrived within the contract window.
- **N7.3.2** · Execute executive save offer or process mid-term cancellation waiver for insolvent customer. [N7.3.2](../discovery/neon.md#L205)
  - (*Facts:* contract notice window, product adoption/support history, save concession approval, true churn reason; *Current vs PIT:* Current=active/churned account status; PIT=churn classification and ARR lost recorded in the specific renewal cohort period).
  - Additional proposed evidence: `RenewalOpp -> RiskEscalation -> TerminationNotice -> ChurnReason -> WinBackRecord`.
- **SLS-DL-07** · Which engineering delays now jeopardize a contractual milestone, acceptance payment, or upcoming renewal? (preserved legacy wording).
  - Required evidence: sales:FULFILLED_BY_RELEASE (SalesCommitment -> pdlc:Release) records already-shipped releases only; sales:LINKED_CHANGE (R01Deal -> pdlc:Change) links deals to code changes; pdlc:WorkItem declares milestone and DEPENDS_ON but neither has a projection writer in pdlc; no delay, due-date, acceptance-payment, or renewal fields exist in pdlc, sales, or finance
- **SLS-DL-12b** · Which renewals were lost because a delivery commitment was missed? (preserved legacy wording).
  - Required evidence: Churned accounts linked to missed delivery commitments and churn reasons

### Quota and commission (shared with Finance)

*Role/system:* account manager and sales operations; CRM and commission tool. *Lifecycle:* renewal opened → risk assessed → negotiated → renewed, changed or churned.

**Proposed records and links** — commission ↔ booking, representative, plan, split, clawback.

- **F7.4.4** · resolve a commission dispute. [F7.4.4](../discovery/fable.md#L270)
  - [booking date, owner at booking, plan version, split agreement]. Now: the current plan. As-of: the plan and ownership on the booking date.
- **N7.3.3** · Calculate monthly commission payout with accelerator tiers and apply clawback for early customer default. [N7.3.3](../discovery/neon.md#L206)
  - (*Facts:* rep YTD attainment, comp plan accelerators, split percentages, invoice payment status; *Current vs PIT:* Current=YTD attainment and pending payable balance; PIT=comp plan rules and booked deal splits effective when the deal closed).
  - Additional proposed evidence: `SalesRep -> CompPlan -> BookedOpp -> InvoiceCollection -> CommissionStatement -> Clawback`.

