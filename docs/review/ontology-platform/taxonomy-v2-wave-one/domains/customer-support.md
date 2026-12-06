# Customer Support

**Accountable domain:** Customer Support

**Proposed ontology families:** Case management, entitlement, escalation and customer knowledge

Owns the support case and customer follow-up. Finance books credits and Incident Operations owns the incident timeline.

### Case Management

**Included work:** Intake and triage, Case resolution, Reopen and repeat contact (historical), Support Data Hygiene & Sensitive Payload Redaction

**Accountable roles and proposed sources:**
- Role/system: support agent; ticketing system. Lifecycle: new → triaged → in progress → waiting → solved → closed → reopened.
- Role / Source System: Knowledge Manager & Support QA Lead / Help Center CMS + QA/WFM Tool | Lifecycle: Drafted -> Reviewed -> Published -> Refreshed -> Archived

**Adjacent ownership boundary:** Owns the support case and customer follow-up. Finance books credits and Incident Operations owns the incident timeline.

#### Intake and triage

**Intake and triage** — case ↔ contact, account, entitlement, product area, priority. 

Candidate accountable role: support agent

- **TASK-F5.1.1** · set priority on a new case
  - set priority on a new case [reported impact, customer plan, entitlement, similar open cases]. Now: current priority and assignee. As-of: the priority history, because response targets depend on it. Proposed records: case ↔ contact, account, entitlement, product area, priority.
- **TASK-N5.1.1** · Classify incoming ticket, verify premium-support entitlement, and enforce first-response timer
  - Classify incoming ticket, verify premium-support entitlement, and enforce first-response timer (*Facts:* customer support tier, business-hours calendar, severity rubric, product area; *Current vs PIT:* Current=live queue backlog and ticking SLA clock; PIT=entitlement tier and SLA policy active when the ticket was opened). Proposed records: `SupportTicket -> Contact -> Account -> SupportEntitlement -> SLAQueue`.
- **SUP-TKT-01** · Account & ticket operational lookup
  - What open tickets does customer X have right now, what is their SLA tier, and who owns each? Earlier evidence requirement: support.supportticket.recorded -> support:SupportTicket(ticket_id,account,summary,opened_on,closed_on)
- **SUP-TKT-03** · Unassigned, bouncing, or stalled-ticket check
  - Which tickets sit unassigned, bounced across queues, or stalled in 'waiting on engineering' with no update? Earlier evidence requirement: support.supportticket.recorded -> support:SupportTicket(ticket_id,account,summary,opened_on,closed_on)

#### Case resolution

**Case resolution** — case ↔ conversation, diagnostics, knowledge article, linked defect. 

Candidate accountable role: support agent

- **TASK-F5.1.2** · draft a reply for a known issue
  - draft a reply for a known issue [symptoms, matching article, product version, workaround]. Now: latest case state. As-of: the product version and configuration when the problem occurred. Proposed records: case ↔ conversation, diagnostics, knowledge article, linked defect.
- **TASK-N5.1.2** · Diagnose customer config issue using time-limited, customer-authorized workspace impersonation
  - Diagnose customer config issue using time-limited, customer-authorized workspace impersonation (*Facts:* customer consent flag, ticket ID link, session duration, diagnostic logs; *Current vs PIT:* Current=live customer configuration state; PIT=workspace configuration and impersonation access log at the time the error occurred). Proposed records: `SupportTicket -> TenantWorkspace -> ImpersonationSession -> AuditLog -> ResolutionNote`.
- **SUP-TKT-10** · Promised workaround & follow-up closure
  - Did support promise a customer a temporary limit override, check-in, or fix notification that hasn't been closed out? Earlier evidence requirement: support.supportticket.recorded -> support:SupportTicket(ticket_id,account,summary,opened_on,closed_on)

#### Reopen and repeat contact (historical)

**Reopen and repeat contact (historical)** — case ↔ prior cases, account, root-cause code. 

Candidate accountable role: support agent

- **TASK-F5.1.3** · summarise an account's past six months of cases
  - summarise an account's past six months of cases [cases, themes, resolutions]. Now: open cases. As-of: the complete history, including closed and merged cases. Proposed records: case ↔ prior cases, account, root-cause code.
- **SUP-TKT-08** · Reopened & premature-closure review
  - Which tickets reopened or auto-closed on timeout while the underlying issue remained unresolved? Earlier evidence requirement: support.supportticket.recorded -> support:SupportTicket(ticket_id,opened_on,closed_on)

#### Support Data Hygiene & Sensitive Payload Redaction

**Support Data Hygiene & Sensitive Payload Redaction** — `SupportTicket -> Attachment/Comment -> RedactionEvent -> SecurityAlert -> AuditLog`. 

Candidate accountable role: Knowledge Manager & Support QA Lead

Single-task capability; further task discrimination is untested.

- **TASK-N5.3.3** · Permanently redact accidentally uploaded API keys/PII and alert customer to rotate secrets
  - Permanently redact accidentally uploaded API keys/PII and alert customer to rotate secrets (*Facts:* sensitive pattern match, ticket attachment IDs, redaction confirmation, customer notification timestamp; *Current vs PIT:* Current=sanitized ticket text; PIT=exposure window between upload timestamp and confirmed purge/rotation). Proposed records: `SupportTicket -> Attachment/Comment -> RedactionEvent -> SecurityAlert -> AuditLog`.

### Entitlements and Service Levels

**Included work:** Entitlement verification (shared with Sales), Service-level tracking, Service-level reporting and credits (shared with Finance)

**Accountable roles and proposed sources:**
- Role/system: support operations; ticketing plus contract data from CRM. Lifecycle: entitlement defined → clock running → paused → met or breached.

**Adjacent ownership boundary:** Owns the support case and customer follow-up. Finance books credits and Incident Operations owns the incident timeline.

#### Entitlement verification (shared with Sales)

**Entitlement verification (shared with Sales)** — account ↔ contract, support plan, valid dates, named contacts. 

Candidate accountable role: support operations

Single-task capability; further task discrimination is untested.

- **SUP-TKT-14** · Applicable customer service terms
  - confirm whether a customer has round-the-clock support [contract, plan, dates]. Now: the plan today. As-of: the plan on the date the case was opened. Proposed records: account ↔ contract, support plan, valid dates, named contacts.
  - Which contractual response deadline applied to this customer when the ticket was opened? Earlier evidence requirement: The applicable signed agreement or amendment, account, covered service, effective period and deadline definition.

#### Service-level tracking

**Service-level tracking** — case ↔ target policy, timers, pauses, breach event. 

Candidate accountable role: support operations

- **TASK-F5.2.2** · list cases about to breach
  - list cases about to breach [timers, priority, business hours, assignee]. Now: time remaining. As-of: whether a past case met the target under the policy then in force. Proposed records: case ↔ target policy, timers, pauses, breach event.
- **SUP-TKT-02** · SLA breach & at-risk triage
  - Which open tickets are nearing or past first-response or resolution SLA, and what is blocking movement? Earlier evidence requirement: support.supportticket.recorded -> support:SupportTicket(ticket_id,opened_on,closed_on)

#### Service-level reporting and credits (shared with Finance)

**Service-level reporting and credits (shared with Finance)** — account ↔ cases, breaches, uptime, credit terms. 

Candidate accountable role: support operations

- **TASK-F5.2.3** · prepare a quarterly service review
  - prepare a quarterly service review [cases, breaches, uptime, credits]. Now: quarter-to-date. As-of: the closed quarter as reported. Proposed records: account ↔ cases, breaches, uptime, credit terms.
- **SUP-TKT-11** · Historical account support & SLA attainment
  - Over the past 12 months, how many high-severity tickets did customer X file, what was actual SLA attainment, and what hurt most? Earlier evidence requirement: support.supportticket.recorded -> support:SupportTicket(ticket_id,account,summary,opened_on,closed_on); support:ESCALATED_TO -> incops:R01Incident(severity,resolution_summary,confirmed_root_cause)

### Escalation

**Included work:** Engineering escalation (shared with Software Delivery), Customer escalation (exceptional; shared with Sales), Incident-linked case handling (shared with Incident Operations)

**Accountable roles and proposed sources:**
- Role/system: escalation manager and senior engineers; ticketing linked to issue tracker. Lifecycle: escalated → accepted → investigated → fix or workaround → de-escalated.

**Adjacent ownership boundary:** Owns the support case and customer follow-up. Finance books credits and Incident Operations owns the incident timeline.

#### Engineering escalation (shared with Software Delivery)

**Engineering escalation (shared with Software Delivery)** — case ↔ defect ticket, reproduction steps, logs, affected accounts. 

Candidate accountable role: escalation manager and senior engineers

- **TASK-F5.3.1** · escalate a suspected defect
  - escalate a suspected defect [reproduction, version, impact, number of customers]. Now: defect status. As-of: which release contained the fix and when the customer received it. Proposed records: case ↔ defect ticket, reproduction steps, logs, affected accounts.
  - Package minimal repro steps/logs into Jira defect and notify linked customers upon deploy (*Facts:* tenant ID, app version, HAR/stack trace, affected customer ARR sum, target fix release; *Current vs PIT:* Current=live defect status and affected ticket count; PIT=software version running when the bug was reported vs version containing the verified patch). Proposed records: `SupportTicket -> DefectIssue(Jira) -> AffectedTenants -> FixRelease -> CustomerUpdate`.
- **SUP-TKT-04** · Defect escalation tracking
  - Which customer tickets wait on a linked engineering bug, what release targets the fix, and was any silently deprioritized? Earlier evidence requirement: support:SupportTicket(ticket_id,closed_on); pdlc:WorkItem(tracker,external_key,work_type,priority,milestone), pdlc:IMPLEMENTS(Change->WorkItem), pdlc:Release(repo,version), pdlc:INCLUDES(Release->Change via pdlc.release.published), pdlc:trace

#### Customer escalation (exceptional; shared with Sales)

**Customer escalation (exceptional; shared with Sales)** — escalation ↔ account, executive sponsor, action plan, renewal date. 

Candidate accountable role: escalation manager and senior engineers

- **TASK-F5.3.2** · brief an executive before a customer call
  - brief an executive before a customer call [case history, incidents, contract value, commitments made]. Now: open actions. As-of: commitments previously made to the customer. Proposed records: escalation ↔ account, executive sponsor, action plan, renewal date.
- **TASK-N5.1.3** · Trigger red-account escalation bridge uniting Support, Engineering, and Account Executive
  - Trigger red-account escalation bridge uniting Support, Engineering, and Account Executive (*Facts:* account ARR, upcoming renewal date, open defect list, business impact statement, exec sponsor; *Current vs PIT:* Current=active escalation temperature and live action owner; PIT=chronological escalation timeline and SLA breaches used in renewal/QBR reviews). Proposed records: `SupportTicket -> EscalationCase -> Account(ARR/Renewal) -> CSM/AE -> EngineeringLead`.
- **SLS-DL-09c** · Pre-renewal open escalation impact check
  - Which unresolved escalations should the renewal owner follow up? Earlier evidence requirement: Customer Support high-severity escalation list consumed for renewal judgement
- **SUP-TKT-07** · VIP & renewal-risk escalation alert
  - Which strategic or up-for-renewal accounts carry unresolved high-severity escalations Sales/CSM must know about? Earlier evidence requirement: support:SupportTicket(ticket_id,account,closed_on) -> support:ESCALATED_TO -> incops:R01Incident(scope,incident_key,severity,status); sales:R01Deal(scope,deal_key,account,stage,outcome,amount_usd,final_amount_usd)
- **SUP-TKT-09** · Back-channel / untracked escalation capture
  - Are enterprise customers routing urgent issues through shared Slack or AEs without a tracked ticket or SLA clock? Earlier evidence requirement: support:SupportTicket(ticket_id,account,summary,opened_on,closed_on); sales:R01Note(scope,note_key,summary,author_role,topic) via generic.note.recorded; sales:R01Handoff(scope,handoff_key,deal_key,summary,from_session,to_session) via generic.handoff.logged

#### Incident-linked case handling (shared with Incident Operations)

**Incident-linked case handling (shared with Incident Operations)** — case ↔ incident, affected service, status update. 

Candidate accountable role: escalation manager and senior engineers

- **TASK-F5.3.3** · bulk-update cases tied to an incident
  - bulk-update cases tied to an incident [incident, linked cases, approved wording]. Now: incident status. As-of: which customers were affected during the incident window. Proposed records: case ↔ incident, affected service, status update.
- **TASK-N5.2.2** · Link 200+ outage tickets to master incident, publish macros, and flag contractually eligible credit claims
  - Link 200+ outage tickets to master incident, publish macros, and flag contractually eligible credit claims (*Facts:* incident start/end, affected regions/tenants, custom SLA threshold, ticket linkage; *Current vs PIT:* Current=live linked ticket surge volume; PIT=verified customer-specific downtime overlap used by Finance for credit memo validation). Proposed records: `IncidentRecord -> ParentProblemTicket -> ChildCustomerTickets -> CreditEligibility`.
- **SUP-TKT-05** · Multi-account symptom clustering & incident trigger
  - Are these incoming tickets across multiple customers actually an undeclared production incident requiring Incident Ops? Earlier evidence requirement: support.supportticket.recorded -> support:SupportTicket(ticket_id,account,summary,opened_on); support.escalated_to.recorded -> support:ESCALATED_TO(SupportTicket->incops:R01Incident); incops.incident.opened -> incops:R01Incident(scope,incident_key,service,severity)
- **SUP-TKT-06a** · Active-incident ticket linkage lookup
  - Which incident was this support ticket escalated to? Earlier evidence requirement: Open tickets linked to active incident ID

### Knowledge and Customer Voice

**Included work:** Knowledge maintenance, Satisfaction and feedback, Product feedback routing (shared with product management), Recurring Contact-Driver & Deflection Trend Analysis

**Accountable roles and proposed sources:**
- Role/system: knowledge manager; knowledge base and survey tool. Lifecycle: draft → review → publish → revise → retire.
- Role / Source System: Tier-3 Support & Escalation Manager / Ticketing + Issue Tracker (Jira) + Status Page | Lifecycle: Reproduced -> Linked -> Eng Assigned -> Patched -> Verified -> Communicated

**Adjacent ownership boundary:** Owns the support case and customer follow-up. Finance books credits and Incident Operations owns the incident timeline.

#### Knowledge maintenance

**Knowledge maintenance** — article ↔ product version, owner, linked cases, review date. 

Candidate accountable role: knowledge manager

- **TASK-F5.4.1** · flag articles made stale by a release
  - flag articles made stale by a release [release notes, articles, feature mapping]. Now: the published version. As-of: the article version a customer was sent. Proposed records: article ↔ product version, owner, linked cases, review date.
- **TASK-N5.3.1** · Publish updated troubleshooting guide alongside breaking API/UI release
  - Publish updated troubleshooting guide alongside breaking API/UI release (*Facts:* release notes, deprecated steps, article views, ticket-link frequency; *Current vs PIT:* Current=live published article version; PIT=documented behavior applicable to legacy API versions still used by enterprise tenants). Proposed records: `KnowledgeArticle -> ProductFeature/Release -> LinkedTickets -> SearchDeflection`.
- **SUP-TKT-13** · Known-issue & prior-resolution match
  - Has this SSO login error been reported before, and what resolved it last time? Earlier evidence requirement: historical resolved tickets symptom/error text and product area recorded resolution or workaround notes

#### Satisfaction and feedback

**Satisfaction and feedback** — survey ↔ case, agent, account, score, comment. 

Candidate accountable role: knowledge manager

- **TASK-F5.4.2** · follow up on a low score
  - follow up on a low score [case, comment, account context]. Now: rolling score. As-of: the score for a fixed period. Proposed records: survey ↔ case, agent, account, score, comment.
- **TASK-N5.3.2** · Generate quarterly enterprise QBR support scorecard and calibrate agent QA rubric
  - Generate quarterly enterprise QBR support scorecard and calibrate agent QA rubric (*Facts:* FRT/TTR attainment, CSAT response rate, QA rubric scores, shift adherence; *Current vs PIT:* Current=live staffing coverage and MTD CSAT; PIT=locked quarterly SLA attainment report delivered to an enterprise customer). Proposed records: `Agent -> ShiftSchedule -> QAScorecard -> CSATSurvey -> SLAPerformanceReport`.

#### Product feedback routing (shared with product management)

**Product feedback routing (shared with product management)** — feedback ↔ account, feature request, revenue weight. 

Candidate accountable role: knowledge manager

Single-task capability; further task discrimination is untested.

- **TASK-F5.4.3** · quantify demand for a feature
  - quantify demand for a feature [requests, accounts, contract value]. Now: open requests. As-of: demand at the time of a prioritisation decision. Proposed records: feedback ↔ account, feature request, revenue weight.

#### Recurring Contact-Driver & Deflection Trend Analysis

**Recurring Contact-Driver & Deflection Trend Analysis** — `TicketTag/RootCause -> ProductModule -> ContactVolume -> DeflectionMetric -> Period`. 

Candidate accountable role: Tier-3 Support & Escalation Manager

- **TASK-N5.2.3** · Analyze quarter-over-quarter top contact drivers post-major UI release
  - Analyze quarter-over-quarter top contact drivers post-major UI release (*Facts:* normalized taxonomy tags, active user base, release dates, handle time; *Current vs PIT:* Current=current week's trending tags; PIT=historical contact rate per active tenant normalized to each release era). Proposed records: `TicketTag/RootCause -> ProductModule -> ContactVolume -> DeflectionMetric -> Period`.
- **SUP-TKT-12** · Repeat-defect & escalation-driver trend
  - Which product modules or lingering bugs drove the most escalations and engineering interrupts last quarter? Earlier evidence requirement: support:SupportTicket -> support:ESCALATED_TO -> incops:R01Incident(service) -> incops:ASSOCIATED_DEPLOYMENT -> pdlc:Deployment -> pdlc:DEPLOYED_TO/DEPLOYS -> pdlc:Component(kind)/Change -> pdlc:IMPLEMENTS -> pdlc:WorkItem(work_type=bug)

### Support Operations and Quality

**Included work:** Support workforce planning, Support quality assurance

**Accountable roles and proposed sources:**
- Support workforce lead; Contact forecast and staffing roster; forecast → schedule → observe → rebalance
- Support quality lead; Support quality system; sample → evaluate → calibrate → coach

**Adjacent ownership boundary:** Owns the support case and customer follow-up. Finance books credits and Incident Operations owns the incident timeline.

#### Support workforce planning

**Support workforce planning** — Support queue → demand interval → staffing plan → actual manned hours 

Candidate accountable role: Support workforce lead

Single-task capability; further task discrimination is untested.

- **TASK-C11** · Which shifts lack enough coverage for forecast demand?
  - Which shifts lack enough coverage for forecast demand? Proposed records: Support queue → demand interval → staffing plan → actual manned hours

#### Support quality assurance

**Support quality assurance** — Interaction sample → rubric version → reviewer and calibration result 

Candidate accountable role: Support quality lead

Single-task capability; further task discrimination is untested.

- **TASK-C12** · Which responses require coaching under the agreed rubric?
  - Which responses require coaching under the agreed rubric? Proposed records: Interaction sample → rubric version → reviewer and calibration result
