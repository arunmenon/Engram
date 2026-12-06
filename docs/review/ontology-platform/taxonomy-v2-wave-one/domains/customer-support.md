# Customer Support

**Candidate business owner:** Customer Support

**Proposed ontology families:** Case management, entitlement, escalation and customer knowledge

Owns the support case and customer follow-up. Finance books credits and Incident Operations owns the incident timeline.

Proposed records and relationships. Tenant-pack verification belongs to Wave 2.

**Owner:** VP Customer Support. **Adjacent families:** Sales and Customer Success (accounts, renewals), Software Delivery (defects), Incident Operations (outages), Finance (credits, billing questions), Security (data requests, reports).
**Owner:** VP of Customer Support (or VP of CX) | **Adjacent Families:** Incident Operations, Software Delivery, Sales, Finance, Security

## Case Management

### Intake and triage

*Role/system:* support agent; ticketing system. *Lifecycle:* new → triaged → in progress → waiting → solved → closed → reopened.

**Proposed records and links** — case ↔ contact, account, entitlement, product area, priority.

- **F5.1.1** · set priority on a new case. [F5.1.1](../discovery/fable.md#L172)
  - [reported impact, customer plan, entitlement, similar open cases]. Now: current priority and assignee. As-of: the priority history, because response targets depend on it.
- **N5.1.1** · Classify incoming ticket, verify premium-support entitlement, and enforce first-response timer. [N5.1.1](../discovery/neon.md#L138)
  - (*Facts:* customer support tier, business-hours calendar, severity rubric, product area; *Current vs PIT:* Current=live queue backlog and ticking SLA clock; PIT=entitlement tier and SLA policy active when the ticket was opened).
  - Additional proposed evidence: `SupportTicket -> Contact -> Account -> SupportEntitlement -> SLAQueue`.
- **SUP-TKT-01** · What open tickets does customer X have right now, what is their SLA tier, and who owns each? (preserved legacy wording).
  - Required evidence: support.supportticket.recorded -> support:SupportTicket(ticket_id,account,summary,opened_on,closed_on)
- **SUP-TKT-03** · Which tickets sit unassigned, bounced across queues, or stalled in 'waiting on engineering' with no update? (preserved legacy wording).
  - Required evidence: support.supportticket.recorded -> support:SupportTicket(ticket_id,account,summary,opened_on,closed_on)

### Case resolution

*Role/system:* support agent; ticketing system. *Lifecycle:* new → triaged → in progress → waiting → solved → closed → reopened.

**Proposed records and links** — case ↔ conversation, diagnostics, knowledge article, linked defect.

- **F5.1.2** · draft a reply for a known issue. [F5.1.2](../discovery/fable.md#L173)
  - [symptoms, matching article, product version, workaround]. Now: latest case state. As-of: the product version and configuration when the problem occurred.
- **N5.1.2** · Diagnose customer config issue using time-limited, customer-authorized workspace impersonation. [N5.1.2](../discovery/neon.md#L139)
  - (*Facts:* customer consent flag, ticket ID link, session duration, diagnostic logs; *Current vs PIT:* Current=live customer configuration state; PIT=workspace configuration and impersonation access log at the time the error occurred).
  - Additional proposed evidence: `SupportTicket -> TenantWorkspace -> ImpersonationSession -> AuditLog -> ResolutionNote`.
- **SUP-TKT-10** · Did support promise a customer a temporary limit override, check-in, or fix notification that hasn't been closed out? (preserved legacy wording).
  - Required evidence: support.supportticket.recorded -> support:SupportTicket(ticket_id,account,summary,opened_on,closed_on)

### Reopen and repeat contact (historical)

*Role/system:* support agent; ticketing system. *Lifecycle:* new → triaged → in progress → waiting → solved → closed → reopened.

**Proposed records and links** — case ↔ prior cases, account, root-cause code.

- **F5.1.3** · summarise an account's past six months of cases. [F5.1.3](../discovery/fable.md#L174)
  - [cases, themes, resolutions]. Now: open cases. As-of: the complete history, including closed and merged cases.
- **SUP-TKT-08** · Which tickets reopened or auto-closed on timeout while the underlying issue remained unresolved? (preserved legacy wording).
  - Required evidence: support.supportticket.recorded -> support:SupportTicket(ticket_id,opened_on,closed_on)
- **SUP-TKT-12** · Which product modules or lingering bugs drove the most escalations and engineering interrupts last quarter? (preserved legacy wording).
  - Required evidence: support:SupportTicket -> support:ESCALATED_TO -> incops:R01Incident(service) -> incops:ASSOCIATED_DEPLOYMENT -> pdlc:Deployment -> pdlc:DEPLOYED_TO/DEPLOYS -> pdlc:Component(kind)/Change -> pdlc:IMPLEMENTS -> pdlc:WorkItem(work_type=bug)

### Support Data Hygiene & Sensitive Payload Redaction

**Role / Source System:** Knowledge Manager & Support QA Lead / Help Center CMS + QA/WFM Tool | **Lifecycle:** `Drafted -> Reviewed -> Published -> Refreshed -> Archived`

**Proposed records and links** — `SupportTicket -> Attachment/Comment -> RedactionEvent -> SecurityAlert -> AuditLog`.

- **N5.3.3** · Permanently redact accidentally uploaded API keys/PII and alert customer to rotate secrets. [N5.3.3](../discovery/neon.md#L154)
  - (*Facts:* sensitive pattern match, ticket attachment IDs, redaction confirmation, customer notification timestamp; *Current vs PIT:* Current=sanitized ticket text; PIT=exposure window between upload timestamp and confirmed purge/rotation).

## Entitlements and Service Levels

### Entitlement verification (shared with Sales)

*Role/system:* support operations; ticketing plus contract data from CRM. *Lifecycle:* entitlement defined → clock running → paused → met or breached.

**Proposed records and links** — account ↔ contract, support plan, valid dates, named contacts.

- **F5.2.1** · confirm whether a customer has round-the-clock support. [F5.2.1](../discovery/fable.md#L179)
  - [contract, plan, dates]. Now: the plan today. As-of: the plan on the date the case was opened.
- **SUP-TKT-14** · Which contractual response deadline applied to this customer when the ticket was opened? (preserved legacy wording).
  - Required evidence: The applicable signed agreement or amendment, account, covered service, effective period and deadline definition.

### Service-level tracking

*Role/system:* support operations; ticketing plus contract data from CRM. *Lifecycle:* entitlement defined → clock running → paused → met or breached.

**Proposed records and links** — case ↔ target policy, timers, pauses, breach event.

- **F5.2.2** · list cases about to breach. [F5.2.2](../discovery/fable.md#L180)
  - [timers, priority, business hours, assignee]. Now: time remaining. As-of: whether a past case met the target under the policy then in force.
- **SUP-TKT-02** · Which open tickets are nearing or past first-response or resolution SLA, and what is blocking movement? (preserved legacy wording).
  - Required evidence: support.supportticket.recorded -> support:SupportTicket(ticket_id,opened_on,closed_on)

### Service-level reporting and credits (shared with Finance)

*Role/system:* support operations; ticketing plus contract data from CRM. *Lifecycle:* entitlement defined → clock running → paused → met or breached.

**Proposed records and links** — account ↔ cases, breaches, uptime, credit terms.

- **F5.2.3** · prepare a quarterly service review. [F5.2.3](../discovery/fable.md#L181)
  - [cases, breaches, uptime, credits]. Now: quarter-to-date. As-of: the closed quarter as reported.
- **SUP-TKT-11** · Over the past 12 months, how many high-severity tickets did customer X file, what was actual SLA attainment, and what hurt most? (preserved legacy wording).
  - Required evidence: support.supportticket.recorded -> support:SupportTicket(ticket_id,account,summary,opened_on,closed_on); support:ESCALATED_TO -> incops:R01Incident(severity,resolution_summary,confirmed_root_cause)

## Escalation

### Engineering escalation (shared with Software Delivery)

*Role/system:* escalation manager and senior engineers; ticketing linked to issue tracker. *Lifecycle:* escalated → accepted → investigated → fix or workaround → de-escalated.

**Proposed records and links** — case ↔ defect ticket, reproduction steps, logs, affected accounts.

- **F5.3.1** · escalate a suspected defect. [F5.3.1](../discovery/fable.md#L186)
  - [reproduction, version, impact, number of customers]. Now: defect status. As-of: which release contained the fix and when the customer received it.
  - Same job, additional example: Package minimal repro steps/logs into Jira defect and notify linked customers upon deploy. [N5.2.1](../discovery/neon.md#L145)
  - (*Facts:* tenant ID, app version, HAR/stack trace, affected customer ARR sum, target fix release; *Current vs PIT:* Current=live defect status and affected ticket count; PIT=software version running when the bug was reported vs version containing the verified patch).
  - Additional proposed evidence: `SupportTicket -> DefectIssue(Jira) -> AffectedTenants -> FixRelease -> CustomerUpdate`.
- **SUP-TKT-04** · Which customer tickets wait on a linked engineering bug, what release targets the fix, and was any silently deprioritized? (preserved legacy wording).
  - Required evidence: support:SupportTicket(ticket_id,closed_on); pdlc:WorkItem(tracker,external_key,work_type,priority,milestone), pdlc:IMPLEMENTS(Change->WorkItem), pdlc:Release(repo,version), pdlc:INCLUDES(Release->Change via pdlc.release.published), pdlc:trace

### Customer escalation (exceptional; shared with Sales)

*Role/system:* escalation manager and senior engineers; ticketing linked to issue tracker. *Lifecycle:* escalated → accepted → investigated → fix or workaround → de-escalated.

**Proposed records and links** — escalation ↔ account, executive sponsor, action plan, renewal date.

- **F5.3.2** · brief an executive before a customer call. [F5.3.2](../discovery/fable.md#L187)
  - [case history, incidents, contract value, commitments made]. Now: open actions. As-of: commitments previously made to the customer.
- **N5.1.3** · Trigger red-account escalation bridge uniting Support, Engineering, and Account Executive. [N5.1.3](../discovery/neon.md#L140)
  - (*Facts:* account ARR, upcoming renewal date, open defect list, business impact statement, exec sponsor; *Current vs PIT:* Current=active escalation temperature and live action owner; PIT=chronological escalation timeline and SLA breaches used in renewal/QBR reviews).
  - Additional proposed evidence: `SupportTicket -> EscalationCase -> Account(ARR/Renewal) -> CSM/AE -> EngineeringLead`.
- **SLS-DL-09c** · Which unresolved escalations should the renewal owner follow up? (preserved legacy wording).
  - Required evidence: Customer Support high-severity escalation list consumed for renewal judgement
- **SUP-TKT-07** · Which strategic or up-for-renewal accounts carry unresolved high-severity escalations Sales/CSM must know about? (preserved legacy wording).
  - Required evidence: support:SupportTicket(ticket_id,account,closed_on) -> support:ESCALATED_TO -> incops:R01Incident(scope,incident_key,severity,status); sales:R01Deal(scope,deal_key,account,stage,outcome,amount_usd,final_amount_usd)
- **SUP-TKT-09** · Are enterprise customers routing urgent issues through shared Slack or AEs without a tracked ticket or SLA clock? (preserved legacy wording).
  - Required evidence: support:SupportTicket(ticket_id,account,summary,opened_on,closed_on); sales:R01Note(scope,note_key,summary,author_role,topic) via generic.note.recorded; sales:R01Handoff(scope,handoff_key,deal_key,summary,from_session,to_session) via generic.handoff.logged

### Incident-linked case handling (shared with Incident Operations)

*Role/system:* escalation manager and senior engineers; ticketing linked to issue tracker. *Lifecycle:* escalated → accepted → investigated → fix or workaround → de-escalated.

**Proposed records and links** — case ↔ incident, affected service, status update.

- **F5.3.3** · bulk-update cases tied to an incident. [F5.3.3](../discovery/fable.md#L188)
  - [incident, linked cases, approved wording]. Now: incident status. As-of: which customers were affected during the incident window.
- **N5.2.2** · Link 200+ outage tickets to master incident, publish macros, and flag contractually eligible credit claims. [N5.2.2](../discovery/neon.md#L146)
  - (*Facts:* incident start/end, affected regions/tenants, custom SLA threshold, ticket linkage; *Current vs PIT:* Current=live linked ticket surge volume; PIT=verified customer-specific downtime overlap used by Finance for credit memo validation).
  - Additional proposed evidence: `IncidentRecord -> ParentProblemTicket -> ChildCustomerTickets -> CreditEligibility`.
- **SUP-TKT-05** · Are these incoming tickets across multiple customers actually an undeclared production incident requiring Incident Ops? (preserved legacy wording).
  - Required evidence: support.supportticket.recorded -> support:SupportTicket(ticket_id,account,summary,opened_on); support.escalated_to.recorded -> support:ESCALATED_TO(SupportTicket->incops:R01Incident); incops.incident.opened -> incops:R01Incident(scope,incident_key,service,severity)
- **SUP-TKT-06a** · Which incident was this support ticket escalated to? (preserved legacy wording).
  - Required evidence: Open tickets linked to active incident ID

## Knowledge and Customer Voice

### Knowledge maintenance

*Role/system:* knowledge manager; knowledge base and survey tool. *Lifecycle:* draft → review → publish → revise → retire.

**Proposed records and links** — article ↔ product version, owner, linked cases, review date.

- **F5.4.1** · flag articles made stale by a release. [F5.4.1](../discovery/fable.md#L193)
  - [release notes, articles, feature mapping]. Now: the published version. As-of: the article version a customer was sent.
- **N5.3.1** · Publish updated troubleshooting guide alongside breaking API/UI release. [N5.3.1](../discovery/neon.md#L152)
  - (*Facts:* release notes, deprecated steps, article views, ticket-link frequency; *Current vs PIT:* Current=live published article version; PIT=documented behavior applicable to legacy API versions still used by enterprise tenants).
  - Additional proposed evidence: `KnowledgeArticle -> ProductFeature/Release -> LinkedTickets -> SearchDeflection`.
- **SUP-TKT-13** · Has this SSO login error been reported before, and what resolved it last time? (preserved legacy wording).
  - Required evidence: historical resolved tickets symptom/error text and product area recorded resolution or workaround notes

### Satisfaction and feedback

*Role/system:* knowledge manager; knowledge base and survey tool. *Lifecycle:* draft → review → publish → revise → retire.

**Proposed records and links** — survey ↔ case, agent, account, score, comment.

- **F5.4.2** · follow up on a low score. [F5.4.2](../discovery/fable.md#L194)
  - [case, comment, account context]. Now: rolling score. As-of: the score for a fixed period.
- **N5.3.2** · Generate quarterly enterprise QBR support scorecard and calibrate agent QA rubric. [N5.3.2](../discovery/neon.md#L153)
  - (*Facts:* FRT/TTR attainment, CSAT response rate, QA rubric scores, shift adherence; *Current vs PIT:* Current=live staffing coverage and MTD CSAT; PIT=locked quarterly SLA attainment report delivered to an enterprise customer).
  - Additional proposed evidence: `Agent -> ShiftSchedule -> QAScorecard -> CSATSurvey -> SLAPerformanceReport`.

### Product feedback routing (shared with product management)

*Role/system:* knowledge manager; knowledge base and survey tool. *Lifecycle:* draft → review → publish → revise → retire.

**Proposed records and links** — feedback ↔ account, feature request, revenue weight.

- **F5.4.3** · quantify demand for a feature. [F5.4.3](../discovery/fable.md#L195)
  - [requests, accounts, contract value]. Now: open requests. As-of: demand at the time of a prioritisation decision.

### Recurring Contact-Driver & Deflection Trend Analysis

**Role / Source System:** Tier-3 Support & Escalation Manager / Ticketing + Issue Tracker (Jira) + Status Page | **Lifecycle:** `Reproduced -> Linked -> Eng Assigned -> Patched -> Verified -> Communicated`

**Proposed records and links** — `TicketTag/RootCause -> ProductModule -> ContactVolume -> DeflectionMetric -> Period`.

- **N5.2.3** · Analyze quarter-over-quarter top contact drivers post-major UI release. [N5.2.3](../discovery/neon.md#L147)
  - (*Facts:* normalized taxonomy tags, active user base, release dates, handle time; *Current vs PIT:* Current=current week's trending tags; PIT=historical contact rate per active tenant normalized to each release era).

