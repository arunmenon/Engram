# Sales

**Accountable domain:** Sales

**Proposed ontology families:** CRM, pipeline, commercial terms, renewal and compensation

Owns commercial commitments and bookings. Software Delivery supplies shipment evidence and Finance owns accounting treatment.

### Lead and Account Management

**Included work:** Lead qualification, Account and contact data, Territory and assignment

**Accountable roles and proposed sources:**
- Role/system: sales development and account executives; CRM. Lifecycle: lead → qualified → converted or disqualified; account prospect → customer → former customer.

**Adjacent ownership boundary:** Owns commercial commitments and bookings. Software Delivery supplies shipment evidence and Finance owns accounting treatment.

#### Lead qualification

**Lead qualification** — lead ↔ source, company, contact, score, owner. 

Candidate accountable role: sales development and account executives

- **TASK-F7.1.1** · qualify an inbound lead
  - qualify an inbound lead [company size, need, existing account match, consent]. Now: current status and owner. As-of: the source and campaign at creation, for attribution. Proposed records: lead ↔ source, company, contact, score, owner.
- **TASK-N7.1.1** · Route inbound enterprise demo request, resolve account hierarchy conflicts, and qualify Stage-2 pipeline
  - Route inbound enterprise demo request, resolve account hierarchy conflicts, and qualify Stage-2 pipeline (*Facts:* firmographics, parent-child account match, active territory rules, qualification criteria; *Current vs PIT:* Current=live account owner and opportunity stage; PIT=owner and territory rules active when the lead was created or opportunity closed). Proposed records: `Lead -> Contact -> Account -> TerritoryRule -> Opportunity -> Owner`.

#### Account and contact data

**Account and contact data** — account ↔ parent company, contacts, owner, territory, contracts. 

Candidate accountable role: sales development and account executives

Single-task capability; further task discrimination is untested.

- **TASK-F7.1.2** · merge duplicate accounts
  - merge duplicate accounts [matching identifiers, open opportunities, linked contracts and cases]. Now: the current hierarchy. As-of: the account owner on the date a deal closed. Proposed records: account ↔ parent company, contacts, owner, territory, contracts.

#### Territory and assignment

**Territory and assignment** — territory ↔ rule, representative, accounts, effective dates. 

Candidate accountable role: sales development and account executives

Single-task capability; further task discrimination is untested.

- **TASK-F7.1.3** · reassign accounts after a departure
  - reassign accounts after a departure [territory rules, open opportunities, quota impact]. Now: the current owner. As-of: the owner at booking, which decides commission. Proposed records: territory ↔ rule, representative, accounts, effective dates.
  - Reassign accounts after mid-quarter AE departure and apply split-credit rules to late-stage deals (*Facts:* departing/receiving reps, opportunity stage at transfer, holdover policy, quota adjustments; *Current vs PIT:* Current=live account book of business; PIT=pre-transfer opportunity ownership and split percentages frozen for commission credit). Proposed records: `Account -> TerritoryVersion -> ReassignmentRule -> OpportunitySplit -> RepQuota`.

### Opportunity and Forecast

**Included work:** Opportunity management, Forecasting, Win and loss analysis (historical)

**Accountable roles and proposed sources:**
- Role/system: account executive and sales manager; CRM. Lifecycle: open → stages → commit → closed won or lost.

**Adjacent ownership boundary:** Owns commercial commitments and bookings. Software Delivery supplies shipment evidence and Finance owns accounting treatment.

#### Opportunity management

**Opportunity management** — opportunity ↔ account, contacts, products, amount, stage, close date. 

Candidate accountable role: account executive and sales manager

- **TASK-F7.2.1** · prepare a deal review
  - prepare a deal review [stage history, next steps, stakeholders, risks]. Now: the current stage and amount. As-of: the stage and amount at an earlier forecast date. Proposed records: opportunity ↔ account, contacts, products, amount, stage, close date.
- **SLS-DL-01** · Active deal state & close-blocker lookup
  - Where does deal X stand, what non-standard terms or approvals remain open, and can it close this quarter? Earlier evidence requirement: sales.deal.created, sales.deal.updated, sales.deal.closed -> R01Deal(scope, deal_key){stage, outcome, summary, note, closing_note, amount_usd, final_amount_usd}; no commercial-terms, deal-approval, or close-quarter fields/events exist

#### Forecasting

**Forecasting** — forecast ↔ opportunities, category, submitter, snapshot. 

Candidate accountable role: account executive and sales manager

- **TASK-F7.2.2** · explain forecast movement since last week
  - explain forecast movement since last week [two snapshots, changed deals]. Now: the live pipeline. As-of: frozen weekly snapshots, which are the only way to answer what was forecast. Proposed records: forecast ↔ opportunities, category, submitter, snapshot.
- **TASK-N7.1.2** · Run weekly forecast call and compare current commit against historical stage-conversion benchmarks
  - Run weekly forecast call and compare current commit against historical stage-conversion benchmarks (*Facts:* weighted pipeline, commit/best-case categories, close dates, push counts; *Current vs PIT:* Current=live rolling quarter forecast; PIT=weekly locked pipeline snapshot as of Week-4 of prior quarters for accuracy/slippage analysis). Proposed records: `Opportunity -> StageHistory -> ForecastSnapshot -> Quota -> Rep/Segment`.
- **SLS-DL-03** · Slipped & stalled commit-deal review
  - Which commit-forecast deals pushed close dates repeatedly or lack technical/buyer sign-off late in the quarter? Earlier evidence requirement: sales.deal.updated upserts R01Deal(scope, deal_key){stage, update_seq, note, amount_usd} in place with no forecast category, close date history, or sign-off edges; pdlc.retrieval.intents.completeness (plugin: missing_links) applies only to pdlc edges VERIFIES, IMPLEMENTS, REVIEWS, REFINES

#### Win and loss analysis (historical)

**Win and loss analysis (historical)** — closed opportunity ↔ reason, competitor, cycle length. 

Candidate accountable role: account executive and sales manager

- **TASK-F7.2.3** · analyse losses to one competitor
  - analyse losses to one competitor [closed-lost deals, reasons, segments]. Now: not applicable. As-of: the closed outcomes over a fixed period. Proposed records: closed opportunity ↔ reason, competitor, cycle length.
- **SLS-DL-12a** · Closed-lost win/loss reason analysis
  - What reasons did sellers record for losses this quarter? Earlier evidence requirement: CRM closed-lost reason codes citing missing roadmap items

### Quote to Contract

**Included work:** Quoting and pricing, Discount and non-standard approval (exceptional; shared with Finance and Legal), Contract execution and booking (shared with Finance), Sales-to-delivery handoff (shared with Support and Customer Success)

**Accountable roles and proposed sources:**
- Role/system: deal desk; quoting tool and contract repository. Lifecycle: quote → approval → negotiation → signature → booking → handoff.

**Adjacent ownership boundary:** Owns commercial commitments and bookings. Software Delivery supplies shipment evidence and Finance owns accounting treatment.

#### Quoting and pricing

**Quoting and pricing** — quote ↔ opportunity, price book, products, discount, term. 

Candidate accountable role: deal desk

- **TASK-F7.3.1** · build a renewal quote with uplift
  - build a renewal quote with uplift [current contract, price book, uplift rule]. Now: the current price book. As-of: the price book version the quote used. Proposed records: quote ↔ opportunity, price book, products, discount, term.
- **TASK-N7.2.1** · Configure multi-year tiered subscription quote and route >25% discount to VP Sales/Finance
  - Configure multi-year tiered subscription quote and route >25% discount to VP Sales/Finance (*Facts:* active price book, seat/usage minimums, multi-year ramp, discount authority matrix; *Current vs PIT:* Current=active quote version under negotiation; PIT=price book version and discount policy valid when the quote was approved/signed). Proposed records: `Opportunity -> Quote -> PriceBook/SKU -> DiscountApproval -> Approver`.

#### Discount and non-standard approval (exceptional; shared with Finance and Legal)

**Discount and non-standard approval (exceptional; shared with Finance and Legal)** — approval ↔ quote, discount level, non-standard terms, approver chain. 

Candidate accountable role: deal desk

- **TASK-F7.3.2** · route a deep-discount request
  - route a deep-discount request [discount, margin, approval matrix, precedent]. Now: pending approvals. As-of: the matrix and approver authority at approval time. Proposed records: approval ↔ quote, discount level, non-standard terms, approver chain.
- **TASK-N7.2.2** · Route custom 99.99% SLA and committed SSO feature delivery clause for cross-functional approval
  - Route custom 99.99% SLA and committed SSO feature delivery clause for cross-functional approval (*Facts:* standard vs requested clause, engineering delivery date, Finance rev-rec hold risk, exec sign-off; *Current vs PIT:* Current=active contractual obligations per customer; PIT=exact custom commitment accepted at signature and whether it deferred revenue recognition). Proposed records: `Quote -> MSA/OrderForm -> RedlineException -> RoadmapCommitment -> FunctionalSignOff(Legal/Sec/Prod)`.
- **SLS-DL-02** · Non-standard commercial & SLA term gate
  - Does this quote include custom discounts, payment terms, uptime SLAs, or opt-outs requiring Deal Desk, Finance, or Support sign-off? Earlier evidence requirement: No quote node/event, discount/payment-term/uptime-SLA/opt-out fields, or Deal Desk/Legal/Finance/Support sign-off edges exist in sales, finance, procure, or support
- **SLS-DL-05** · Unbacked / unapproved commitment check
  - Which late-stage or closed deals contain delivery promises with no approved Engineering/Product owner or linked delivery item? Earlier evidence requirement: sales:R01Deal(scope, deal_key){stage, outcome}; generic.handoff.logged -> sales:LINKED_CHANGE (R01Deal -> pdlc:Change when $.deal_scope); sales:SalesCommitment(commitment_id) -> sales:FULFILLED_BY_RELEASE -> pdlc:Release; pdlc:WorkItem declares OWNED_BY with no projection writer; pdlc:completeness (plugin: missing_links) covers only VERIFIES, IMPLEMENTS, REVIEWS, REFINES

#### Contract execution and booking (shared with Finance)

**Contract execution and booking (shared with Finance)** — contract ↔ order form, signatories, start date, products, billing terms. 

Candidate accountable role: deal desk

- **TASK-F7.3.3** · validate a booking
  - validate a booking [signed document, quote match, start date, purchase order from customer]. Now: active contract. As-of: the terms as signed, before amendments. Proposed records: contract ↔ order form, signatories, start date, products, billing terms.
  - Audit countersigned order form for booking completeness and trigger automated tenant/billing creation (*Facts:* signature validity, start/billing dates, SKU quantities, billing contact, technical contact; *Current vs PIT:* Current=active customer entitlement state; PIT=exact booked ACV/TCV and contract terms captured on the booking date). Proposed records: `Opportunity -> SignedOrderForm -> BookingVerification -> BillingSub -> TenantProvisioning -> CSMHandoff`.
- **SLS-DL-10** · Contingent billing / acceptance-clause tracking
  - Which closed deals carry go-live or feature-acceptance conditions gating billing or allowing customer opt-out? Earlier evidence requirement: sales.deal.closed -> R01Deal(scope, deal_key){outcome, final_amount_usd, closing_note} and sales.salescommitment.recorded -> SalesCommitment(commitment_id){account, promise, signed_on}; no acceptance-clause, billing-gate, opt-out, or Finance AR schema exists
- **SLS-DL-11** · Historical contract & commitment lineage
  - What was promised at initial sale vs added in amendments/renewals for account X, and who approved each exception? Earlier evidence requirement: sales.salescommitment.recorded -> SalesCommitment(commitment_id){account, promise, signed_on} and sales.deal.created/updated/closed -> R01Deal(scope, deal_key){account, outcome, closing_note}; core:SUPERSEDES is extended only to pdlc Decision/Spec/DesignElement (not sales types); no amendment/renewal lineage or exception-approval schema exists in sales

#### Sales-to-delivery handoff (shared with Support and Customer Success)

**Sales-to-delivery handoff (shared with Support and Customer Success)** — handoff ↔ account, commitments, contacts, entitlement. 

Candidate accountable role: deal desk

- **SLS-DL-04** · Customer delivery commitment register
  - summarise commitments made during the sale [notes, non-standard terms, promised dates]. Now: open onboarding tasks. As-of: what was promised at signature. Proposed records: handoff ↔ account, commitments, contacts, entitlement.
  - What features, integrations, certifications, or go-live dates did we promise customer X, and are they contractual or verbal? Earlier evidence requirement: sales.salescommitment.recorded -> SalesCommitment(commitment_id){account, promise, signed_on} (seed pattern CMT-\d+ only); generic.note.recorded -> R01Note(scope, note_key){summary, author_role, topic} (not in retrieval.seed_types, unlinked)
- **SLS-DL-06** · Post-close handoff completeness
  - After deal X closed-won, were custom SLAs, delivery dates, and scope cleanly transferred to Support and Delivery? Earlier evidence requirement: sales.deal.closed -> R01Deal(scope, deal_key){outcome, closing_note}; generic.handoff.logged -> R01Handoff(scope, handoff_key){deal_key, deal_scope, repo, number, summary, from_session, to_session} and sales:LINKED_CHANGE (R01Deal -> pdlc:Change when $.deal_scope); sales.retrieval.intents.dealchange
- **SLS-DL-08** · Side-channel / RFP promise capture
  - Did an AE or SE make an RFP answer or email promise ('coming in Q3') that bypassed Deal Desk and contract capture? Earlier evidence requirement: generic.note.recorded -> sales:R01Note(scope, note_key){summary, author_role, topic} (not in retrieval.seed_types, no account/deal link); sales.salescommitment.recorded -> SalesCommitment(commitment_id){account, promise, signed_on}; no email/call/RFP ingestion, Deal Desk workflow, or contract-capture edges exist

### Renewals, Expansion and Compensation

**Included work:** Renewal management, Expansion and amendment, Churn and downgrade (exceptional), Quota and commission (shared with Finance)

**Accountable roles and proposed sources:**
- Role/system: account manager and sales operations; CRM and commission tool. Lifecycle: renewal opened → risk assessed → negotiated → renewed, changed or churned.

**Adjacent ownership boundary:** Owns commercial commitments and bookings. Software Delivery supplies shipment evidence and Finance owns accounting treatment.

#### Renewal management

**Renewal management** — renewal ↔ contract, end date, usage, health signals, open cases. Renewal → applicable contract → delivery commitment → work item → released version → customer acceptance.

Candidate accountable role: account manager and sales operations

- **TASK-F7.4.1** · assess renewal risk
  - assess renewal risk [usage trend, support history, incidents, sponsor changes]. Now: current health. As-of: the health and usage when the last renewal was signed. Proposed records: renewal ↔ contract, end date, usage, health signals, open cases.
- **SLS-DL-07** · Commitment-slip revenue/churn alert
  - Which engineering delays now jeopardize a contractual milestone, acceptance payment, or upcoming renewal? Earlier evidence requirement: sales:FULFILLED_BY_RELEASE (SalesCommitment -> pdlc:Release) records already-shipped releases only; sales:LINKED_CHANGE (R01Deal -> pdlc:Change) links deals to code changes; pdlc:WorkItem declares milestone and DEPENDS_ON but neither has a projection writer in pdlc; no delay, due-date, acceptance-payment, or renewal fields exist in pdlc, sales, or finance
- **SLS-DL-09a** · Pre-renewal delivery-promise fulfillment check
  - Which commitments on this renewal have a linked release, and were they fulfilled on time? Earlier evidence requirement: Closed-deal commitments reconciled with Software Delivery completion status
- **SLS-DL-13** · Upcoming renewal pipeline
  - Which customer renewals are due in the next 90 days, at what ARR, and who owns each? Earlier evidence requirement: renewal opportunity/contract dates ARR amounts account/renewal owner (AE vs CSM ownership unresolved)

#### Expansion and amendment

**Expansion and amendment** — amendment ↔ contract, added products, co-term date. 

Candidate accountable role: account manager and sales operations

Single-task capability; further task discrimination is untested.

- **TASK-F7.4.2** · quote added seats co-termed to the contract end
  - quote added seats co-termed to the contract end [contract, seats, proration]. Now: current entitlement. As-of: entitlement before the amendment. Proposed records: amendment ↔ contract, added products, co-term date.
  - Structure mid-term seat expansion co-termed to annual renewal date and process quote (*Facts:* current committed seats, active usage overage, remaining term days, contractual uplift cap; *Current vs PIT:* Current=combined live ARR and active entitlement ceiling; PIT=pre-amendment base ARR vs incremental expansion ARR effective on amendment date). Proposed records: `Account -> BaseContract -> Amendment/RenewalOpp -> ProductUsage -> HealthScore`.

#### Churn and downgrade (exceptional)

**Churn and downgrade (exceptional)** — churn record ↔ account, reason, end date, data-return obligation. 

Candidate accountable role: account manager and sales operations

- **TASK-F7.4.3** · process a non-renewal
  - process a non-renewal [notice received date, notice clause, end date, offboarding steps]. Now: accounts under notice. As-of: whether notice arrived within the contract window. Proposed records: churn record ↔ account, reason, end date, data-return obligation.
- **TASK-N7.3.2** · Execute executive save offer or process mid-term cancellation waiver for insolvent customer
  - Execute executive save offer or process mid-term cancellation waiver for insolvent customer (*Facts:* contract notice window, product adoption/support history, save concession approval, true churn reason; *Current vs PIT:* Current=active/churned account status; PIT=churn classification and ARR lost recorded in the specific renewal cohort period). Proposed records: `RenewalOpp -> RiskEscalation -> TerminationNotice -> ChurnReason -> WinBackRecord`.
- **SLS-DL-12b** · Missed-commitment churn pattern analysis
  - Which renewals were lost because a delivery commitment was missed? Earlier evidence requirement: Churned accounts linked to missed delivery commitments and churn reasons

#### Quota and commission (shared with Finance)

**Quota and commission (shared with Finance)** — commission ↔ booking, representative, plan, split, clawback. 

Candidate accountable role: account manager and sales operations

- **TASK-F7.4.4** · resolve a commission dispute
  - resolve a commission dispute [booking date, owner at booking, plan version, split agreement]. Now: the current plan. As-of: the plan and ownership on the booking date. Proposed records: commission ↔ booking, representative, plan, split, clawback.
- **TASK-N7.3.3** · Calculate monthly commission payout with accelerator tiers and apply clawback for early customer default
  - Calculate monthly commission payout with accelerator tiers and apply clawback for early customer default (*Facts:* rep YTD attainment, comp plan accelerators, split percentages, invoice payment status; *Current vs PIT:* Current=YTD attainment and pending payable balance; PIT=comp plan rules and booked deal splits effective when the deal closed). Proposed records: `SalesRep -> CompPlan -> BookedOpp -> InvoiceCollection -> CommissionStatement -> Clawback`.

### Customer Onboarding Handoff

**Included work:** Customer-success handoff and onboarding

**Accountable roles and proposed sources:**
- Role / Source System: Deal Desk Manager & Commercial Legal / CPQ + CLM + CRM | Lifecycle: Configured -> Priced -> Approved -> Sent -> Countersigned -> Booked

**Adjacent ownership boundary:** Owns commercial commitments and bookings. Software Delivery supplies shipment evidence and Finance owns accounting treatment.

#### Customer-success handoff and onboarding

**Customer-success handoff and onboarding** — Signed account commitment → onboarding owner → success milestone → acceptance 

Candidate accountable role: Sales handoff lead

Single-task capability; further task discrimination is untested.

- **TASK-C14** · Who accepted the customer handoff and which milestones remain open?
  - Who accepted the customer handoff and which milestones remain open? Proposed records: Signed account commitment → onboarding owner → success milestone → acceptance
