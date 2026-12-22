# Decision models in Engram: experiment handoff

As of 21 December 2026. Exported from the working document; the repository copy may lag behind it.

This is the story of one experiment thread in Engram: can a small, fast decision model tell the system which ontology a piece of text or a question belongs to, and does that make ingestion cleaner and retrieval better? It is written for a researcher who is picking the work up.

## The short version

Decision models are good at naming the right ontology, but so far that has not made Engram’s retrieval better. On the write side they cut wasted work and wrong records. In every retrieval run the weak point was the graph or the search underneath, not the model’s choice.

- **What we tested.** A decision model reads a piece of text and scores a list of yes/no questions, such as “is this about procurement?”. We used those scores in two places: to choose which ontologies look at incoming events (ingestion), and to choose where a question should search (retrieval).
- **Ingestion result.** Routing reduced unexpected records (11 down to 2 in the first test) and extraction calls (32 down to 12). It did not add correct records.
- **Retrieval result.** Across three datasets, no routed setup clearly beat plain Engram. The models picked the right ontology for about 9 in 10 questions, so the choice was mostly right and still did not help.
- **Why.** First the graph had too few links to follow. Then a hard ontology filter removed needed records. Then the graph itself held wrong and missing records, so we stopped and rebuilt it twice.
- **Where it stands.** The corrected graph is built on Spanner and matches the simulation’s ledger closely. A retrieval rerun on it finished on 21 December: the right record is found more often, and routing still does not help (chapter 7).

The two early ingestion studies were checked by a second reviewing agent. No retrieval run has been independently reviewed, and all data is synthetic. Read every number here with that in mind.

## Background you need first

### Engram in four sentences

Engram is a memory service for AI agents. Agents send it events: user messages, tool calls, tool results. Engram keeps every event unchanged in a log, and builds a graph from them. When an agent asks a question, Engram returns ranked evidence from that graph, each item traceable to the event it came from.

### Ontologies and packs

An ontology describes one business area: which kinds of records exist and how they link. In Engram an ontology is shipped as a **pack**. The experiment uses eight: finance, hr, incops (incident operations), pdlc (software delivery), procure, sales, security and support.

Two workers turn events into graph records:

- **Projection** applies fixed rules from the packs. No language model is involved.
- **Pack extraction** reads the text of an event with a language model and proposes records and links that a pack allows. In the experiment this model is `gpt-6-luna` with reasoning turned off.

### The task taxonomy

Each ontology also has a tree of what people do with it. The levels we route to are:

- **L1, the ontology** itself, for example procure.
- **L3, a capability**, for example “Incident Response: recent-change correlation”.
- **L4, a task**, the finest level, for example “3-way match (PO / receipt / invoice)”.

Every capability and task is tied to the record types a search should start from and the links it should follow. This tie is what lets a routing choice change a search.

### How the taxonomy is tied to the ontology

The taxonomy and the ontology are two separate things. The taxonomy is a tree of business work, written in business words. The ontology (the pack) is the list of record types and link types the graph can hold. A **binding** joins them: for one entry in the tree, it names the record type to start from and the link to follow.

| Level | What it is | How many | Tied to the ontology by |
| --- | --- | --- | --- |
| L1 | Ontology, for example finance | 8 | It is the pack itself |
| L2 | Area, for example Accounts Payable and Expenses | 36 | Nothing. It only groups capabilities. |
| L3 | Capability | 138 | The record types and links of the tasks under it |
| L4 | Task | 319 | One lookup: a start record type, a link, and a direction |

A worked example, from finance:

- **Task (L4):** "3-way match (PO / receipt / invoice)", under the capability for vendor bill matching, in the area Accounts Payable and Expenses.
- **Its binding:** start at a `VendorInvoice` record and follow the `BILLED_AGAINST` link outwards. The lookup this answers is "Which order is this identified vendor bill linked to, and for what billed amount?"
- **Its recorded gap:** the packs hold no receipts, quantities or tolerances, so the graph can answer only part of the business task. The binding says so in a `gap` field.
- **Its capability (L3):** starts at `VendorInvoice` and at the procurement pack's `PurchaseOrder`, and follows `BILLED_AGAINST`. A capability can reach into another ontology this way.

**Only bound entries can be routed to.** Each task was checked against the packs and marked supported, partial or unavailable. A task with no record type or link behind it is kept in the pack as a known gap and left out of what the decision model is shown.

| | In the taxonomy | Bound, so the model can choose it |
| --- | --- | --- |
| Tasks (L4) | 319 | 71 (2 fully supported, 69 partly) |
| Capabilities (L3) | 138 | 39 |

| Ontology | Capabilities the model can choose | Tasks the model can choose |
| --- | --- | --- |
| finance | 2 | 5 |
| hr | 3 | 4 |
| incops | 4 | 12 |
| pdlc | 10 | 15 |
| procure | 2 | 4 |
| sales | 7 | 11 |
| security | 5 | 10 |
| support | 6 | 10 |

So most of the taxonomy has nothing in the graph behind it yet. A question about an unbound task can still be routed to its ontology, but not to a capability or task.

**Intents are a second, smaller tie.** An intent is the kind of question being asked, not the business topic. There are two sorts:

- **Shared intents** (why, who_is, when, what, related, how_does) belong to no ontology. They change how the event search weighs the general links between events, such as what followed what and what caused what.
- **Pack intents** (12 of them, for example `invoice_order` in finance or `trace` in pdlc) belong to one pack. Each lists keywords and a weight per link type of that pack. `invoice_order` gives `BILLED_AGAINST` a weight of 5.

The decision model scores both sorts. The retrieval arms in this experiment pass on only the shared intent, to the event search. The record search is steered by the capability or task.

**What the decision model is asked, in order:**

1. One request per question with the eight ontology descriptions and the intents. This picks L1 and the shared intent.
2. One request per chosen ontology with that ontology's bound capabilities and tasks. A capability is worded as its area, the activities under it and the records it concerns. A task is worded as its activity plus the lookup that answers it.
3. Engram's record search then starts at the chosen entry's record types and follows its links, one step.

In the repository: the tree is `inputs/taxonomy/hierarchy.json`, the bindings are `inputs/taxonomy/ontology-bindings-v2.json`, `build_packs.py` writes them into each pack under `retrieval.tasks`, and `build_catalogue.py` turns the bound entries into the questions the models score (`out/catalogue.json`).

### What a decision model is

A decision model does not write text. You send it one piece of text and a list of yes/no questions, and it returns a probability for each question. It is cheap and answers in a few hundred milliseconds, which is why it is a candidate for a step that runs on every event or every question.

| Provider | Model | Used in the experiment |
| --- | --- | --- |
| TypeSafe | Jev (`jev-1.14.0`) | Yes, ingestion and retrieval |
| OpenAI | Decisions API (`gpt-6-luna`) | Yes, ingestion benchmark and retrieval |
| Google | Gemini Decision (`gemini-decision-1`) | Code written, no real call yet (no API key) |
| Microsoft | Microsoft-Decision-1 | Desk research only, no code |

A real question we send looks like this: “Does answering this request require evidence about the following domain? Vendor invoices, billed amounts, settlement and payment dates. An incidental mention is insufficient.” All providers get the same text and the same questions. We treat a score of 0.70 or more as a yes.

## The hypothesis

The overall claim is that Engram works better when it knows which ontology a piece of text or a question belongs to, and that a decision model is a cheap and reliable way to find that out. It splits into two parts.

**Ingestion.** Incoming events carry no ontology label. Today every pack that lists an event’s type asks the extraction model about it. If a decision model first picks the ontologies that apply, extraction should make fewer model calls and write fewer wrong records, without losing correct ones.

**Retrieval.** Today Engram searches from the question text alone. If a decision model first narrows the question to an ontology, and then to a capability or task inside it, the search can start at the right record types and follow the right links. The required evidence should then rank higher.

|  | Would support it | Would count against it |
| --- | --- | --- |
| Ingestion | Fewer wrong records and fewer calls, with the same correct records | Correct records are lost, or wrong records do not fall |
| Retrieval | A routed setup beats plain Engram on held-out questions, and the answer key’s own choice beats it by at least as much | Even the answer key’s own choice does not beat plain Engram on a graph that is known to be correct |

The second retrieval row matters most. The “answer key’s own choice” is the best routing any model could do. If that does not help, a better decision model will not help either, and the problem is elsewhere.

## Where the decision model sits

![The decision model chooses ontologies; Engram workers and search do the rest](decision-model-flow.png)

The highlighted boxes are the only places a decision model acts. In both flows it only chooses: Engram’s own extraction worker writes the graph, and Engram’s own search finds and ranks the evidence. A third use, tried once, is to have the model grade each search result and re-order the list (chapter 5).

## The journey

The work ran from 6 to 21 December 2026 under Engram issue #177. Each chapter below says what we did, what we saw, and what it made us do next.

### Chapter 1. Does routing help ingestion at all? (6 December)

We started small: 20 made-up events, ten paired scenarios, two tenants on hosted Spanner. Each event was ingested twice. In the plain run, every eligible pack asked the extraction model about it. In the assisted run, Jev first scored the event against eight ontology descriptions, and only the packs at 0.70 or more were asked.

| Across both tenants | Plain | With Jev |
| --- | --- | --- |
| Unexpected business records | 11 | 2 |
| Extraction model calls | 32 | 12 |
| Expected records, complete with citation | 11 of 16 | 11 of 16 |
| Signer links missing | 8 of 10 | 8 of 10 |

Routing removed noise and work, but did not make extraction more correct. One failure was instructive: the question “Did Maya approve PO-42?” was routed to procurement correctly, and extraction then saved an approval that never happened. **Routing can say what a text is about. It cannot say whether the text states a fact or only asks about one.** That idea returns in chapter 6.

Branch `experiment/177-ontology-aware-ingestion`, PR #178, closed without merging. Accepted by a reviewing agent after two rounds.

### Chapter 2. Two providers, a bigger trace set (9 to 10 December)

Next we compared three setups on the same 1,223 synthetic events (52 sessions): plain Engram, Jev, and OpenAI Decisions. The events were delivered five different ways (live, session import, late, in turn batches, and replayed), giving 15 runs on hosted Spanner.

- **Wrong records fell.** Records traced to a source that should not produce them: 8 for plain Engram, 5 with Jev, 3 with OpenAI Decisions (live delivery).
- **Correct records did not change.** Required records in the graph were identical across the three setups in every schedule.
- **Exact routing per event was low.** The full set of ontologies was exactly right for 384 of 1,223 events with Jev and 266 with OpenAI Decisions. Picking the top ontology is much easier than picking the exact set.
- **The graph was thin.** It fully supported 8 of 84 checked facts, and none of the 14 required links.

The review allowed the handoff to retrieval and made no provider choice. The thin graph was a warning we only fully understood later.

### Chapter 3. First retrieval run: agent traces (11 December)

We built the retrieval experiment proper on those 1,223 events, with 48 questions (12 development, 36 held out) and a frozen answer key that the experimenter did not read. Each question was asked under several setups, called arms:

| Arm | What changes |
| --- | --- |
| baseline | Nothing. Engram searches from the question only. |
| ontology | The record search is limited to the ontologies the model chose. |
| capability, task | The record search starts at the chosen capability’s or task’s record types and follows its links. |
| task + intent | As above, and the event search gets the model’s intent (why, when, what and so on). |
| label | The capability or task the answer key names. This is the best possible routing. |
| fixed intent | One intent for every question, to see what an intent does by itself. |

Held-out nDCG@5 (a 0 to 1 score for how well the top five results match the key): baseline 0.395, best routed arm 0.411, answer key’s own capability 0.378. Those differences are within noise for 36 questions.

Routing itself was fine: top ontology right for 32 of 34 questions with Jev and 30 of 34 with OpenAI Decisions. Capabilities were easier than tasks (Jev 24 of 29 against 15 of 29).

**Why routing did nothing:** the graph had 11 record-to-record links in total. A capability or task works by following links, and there was almost nothing to follow.

### Chapter 4. A graph with plenty of links: the scenario dataset (11 December)

To take extraction out of the picture, we generated 1,890 events in the packs’ own event types. Rules alone built the graph, with about 1,150 record-to-record links. 54 questions, 41 held out.

| Held-out nDCG@5 | With ontology filter | Without it |
| --- | --- | --- |
| baseline | 0.456 | 0.456 |
| Jev capability | 0.386 | 0.413 |
| OpenAI capability | 0.315 | 0.340 |
| answer key’s capability | 0.372 | 0.473 |

**The ontology filter hurt.** Limiting the search to the chosen packs removes records from other packs, including the record the question names. On development questions a correct capability found 3 of 20 required evidence groups with the filter and 16 of 20 without it.

With the filter off, the answer key’s capability edged ahead of the baseline (0.473 against 0.456), mainly on questions that need one link. It fell behind on two-hop questions, because a capability follows only its own links, one step.

### Chapter 5. Scale: a 60-day simulated company (13 December)

Both datasets so far were small. We had a language model play out 60 working days of a company as agent traces: 6,176 sessions and 45,612 events across all eight ontologies. A larger model designed the company, and two model reviews checked realism.

The simulation keeps a **ledger** of what its business systems really did: 2,328 records and 980 links. The ledger never passes through the extraction model, so it is an independent truth for both the graph and the questions. A script built 216 questions from it (54 development, 162 held out), half of them needing more than one ontology.

Results on the first graph were poor for every arm. The right record was in the top five for 28% of held-out questions with plain Engram and 28% with the best routed arm. The event search found none of the evidence for the 82 cross-ontology questions.

We also tried using the decision model after the search, to re-order what the search returned:

| Held-out nDCG@5 | Score |
| --- | --- |
| Engram’s own order | 0.053 |
| Re-ordered by capability match (Jev) | 0.055 |
| Model grades each item (OpenAI Decisions) | 0.079 |
| Model grades each item (Jev) | 0.075 |
| Best possible order of the same items | 0.171 |

The last row is the key one. Even a perfect ordering of what the search returned scores 0.171. The evidence was mostly not among the candidates at all, so no re-ordering could fix it.

### Chapter 6. Stop and fix the graph (13 to 16 December)

Comparing the first graph with the ledger explained the poor scores: it held 1,933 of 2,328 records and 593 of 980 links, plus 509 records and 222 links the ledger does not have. Retrieval was being tested on a wrong graph. We paused retrieval and rebuilt the graph twice.

| Against the ledger | First graph | Second graph | Third graph |
| --- | --- | --- | --- |
| Ledger records found (of 2,328) | 1,933 | 2,325 | 2,325 |
| Records not in the ledger | 509 | 111 | 67 |
| Ledger links found (of 980) | 593 | 971 | 961 |
| Links not in the ledger | 222 | 183 | 53 |

**Second graph (14 December).** Three changes together: the packs were fixed so extraction could write reviews, releases and handoffs; extraction read each event with up to 24 earlier events of the same exchange; and extraction asked only three packs per session.

That last change is where the decision model comes back into ingestion. Jev scored each whole session against the eight ontologies. For the 3,155 sessions that wrote to one ontology, Jev’s top choice was right for 96.2%, and the right one was always in its top three. So asking the top three packs loses nothing and avoids five of eight extraction calls.

**Third graph (15 to 16 December).** We added the *stated-only* rule, a plain check after the model answers. A record is kept only if every part of its key is written in the text. A link is kept only if the event, or the tool call it answers, names both ends. This is the fix for the “Did Maya approve PO-42?” problem from chapter 1. Extra links fell from 183 to 53 at a cost of 10 true links.

The saved model answers made this cheap. Rule changes were tested by replaying 45,612 events in memory in about two minutes, with no model calls. The Spanner rebuild took most of a day.

### Chapter 7. Back to retrieval (21 December)

**What was run.** All 216 questions were asked again on the third graph, under every arm, on Spanner. The routing decisions are the saved ones from the first-graph run, because the questions and the catalogue did not change. Embeddings were off, as before, so the two runs differ only in the graph. No paid calls were made. Numbers below are for the 162 held-out questions unless stated.

**How to read the scores.** Three measures are used, from loose to strict:

- **Right record:** every record the key gives as the answer is among the first five records returned.
- **Right session:** the evidence returned comes from the session the key names.
- **Exact evidence:** the evidence returned is the exact event the key names. nDCG@5 is computed on this.

A record becomes evidence through the one event it was extracted from. The same fact is often repeated in several events and sessions, so the right record can be found while its event is not the one the key names.

#### The graph change helped the record search

| Plain Engram, held-out | First graph | Third graph |
| --- | --- | --- |
| Questions whose answer records are in the graph | 136 of 162 | 162 of 162 |
| Right record in the top five | 0.28 | 0.40 |
| Right record at any rank | 0.30 | 0.43 |
| Questions that got at least one record back | 144 | 150 |
| Questions that got at least one link back | 40 | 66 |
| Failed calls | 2 | 0 |

The margin on the third-graph figure is about plus or minus 0.07, so the rise from 0.28 to 0.40 is larger than chance alone would explain. The development questions moved the same way (0.20 to 0.30). The gain shows in every kind of question:

| Right record in the top five, plain Engram | First graph | Third graph |
| --- | --- | --- |
| Single ontology (80) | 0.24 | 0.36 |
| Cross ontology (82) | 0.33 | 0.44 |
| Asked inside the session that holds the answer (54) | 0.35 | 0.52 |
| Asked in a new session (108) | 0.25 | 0.34 |
| Question names the record (49) | 0.39 | 0.41 |
| Question describes the record (58) | 0.22 | 0.40 |
| Question is vague (55) | 0.26 | 0.40 |

Questions that name the record hardly moved. The gain came from questions that describe it or are vague, which is where the missing records and links of the first graph would matter most.

#### Routing still does not beat plain Engram

| Right record in the top five, third graph | All (162) | Single (80) | Cross (82) |
| --- | --- | --- | --- |
| Plain Engram | 0.40 | 0.36 | 0.44 |
| Jev, ontology filter | 0.41 | 0.40 | 0.43 |
| Jev, capability | 0.40 | 0.40 | 0.39 |
| Jev, top capability only | 0.33 | 0.36 | 0.30 |
| Jev, top task only | 0.37 | 0.38 | 0.37 |
| OpenAI, ontology filter | 0.43 | 0.40 | 0.45 |
| OpenAI, capability | 0.41 | 0.39 | 0.43 |
| Answer key's capability | 0.37 | 0.38 | 0.37 |

Every figure in the first column is within the margin (about 0.07) of plain Engram. What can be said:

- **No arm is clearly better.** The best, OpenAI with the ontology filter, is 0.03 ahead, which is about five questions.
- **The answer key's capability is not ahead.** It is 0.03 behind on the record in the top five, and level with plain Engram at any rank (0.43). So the capability mostly re-orders records that plain Engram also finds, and not for the better.
- **Forcing one choice is worse.** Using only the model's single top capability gives 0.33. Using every capability it scored at 0.70 or more gives 0.40.
- **Routing helps a little on single-ontology questions and costs a little on cross-ontology ones.** About three questions each way, so this is a pattern to check, not a finding.
- **The ontology filter did not hurt here.** On the scenario dataset (chapter 4) it removed needed records. Here the models often select two or three ontologies per question (Jev chose more than one for 90 of 162), so less is filtered out.

Three cautions on these arms:

- **The task arm from the answer key tests nothing.** No held-out question has a key task that is bound to the graph (0 of 162), so that arm sends the same request as plain Engram and scores the same. Only the capability level can be compared with the key. 123 of 162 questions have a key capability; for the other 39 none fits.
- **Routed arms answer fewer questions.** Plain Engram returned records for 150 questions, the Jev ontology arm for 122. The "right to answer or abstain" score falls with it, from 0.94 to about 0.82. A route that is slightly off returns nothing, where plain Engram returns something.
- **The models select a capability even when none fits:** Jev for 37 of those 39 questions, OpenAI for 32.

Routing accuracy itself is unchanged, since the decisions are the same: top ontology right for 156 of 162 (Jev) and 144 of 162 (OpenAI); exact set of ontologies right for 89 and 99; top capability is one the key names for 79 and 76 of 123.

#### The exact evidence is still rarely returned

| Held-out, records ranked first | First graph | Third graph |
| --- | --- | --- |
| nDCG@5, plain Engram | 0.053 | 0.038 |
| nDCG@5, best routed arm | 0.057 | 0.047 |
| nDCG@5, answer key's capability | 0.054 | 0.043 |
| Exact evidence in the top five, plain Engram | 0.07 | 0.05 |
| Right session in the top five, plain Engram | 0.21 | 0.18 |
| Event search alone, nDCG@5 | 0.069 | 0.069 |

- **These went down while the right-record score went up.** The margin on the exact-evidence share is about 0.03, so the fall is within chance, but there is clearly no gain. The right-session score fell as well, which says the records now found are more often tied to an event in a different session from the one the key names. This is consistent with a fuller graph in which a record is written from several sessions, but it has not been checked question by question.
- **New-session questions get no exact evidence at all** on the third graph (0.00, from 0.02). In-session questions get 0.15.
- **Cross-ontology questions get no exact evidence** under any arm, on either graph.
- **The event search is identical in both runs** (0.069). It reads events, not records, and it only looks inside the asking session. It scores zero on every question asked in a new session.

#### Intents

- **Passing the model's intent to the event search made it slightly worse** (0.064 against 0.069 with no intent).
- **One fixed intent, how_does, was the best event setting** (0.112 for events alone on both graphs, against 0.069 with no intent). The models almost never choose it: once each in 162 questions.
- **The two models disagree on intent.** Jev says "what" for 129 questions and matches the key's intent label for 152 of 162. OpenAI says "when" for 77 and matches for 88.

The fixed-intent result was seen on held-out questions, so it is a lead, not a setting to adopt.

#### Speed

Median time per question for plain Engram fell from about 2.2 seconds to 1.2 seconds. The two runs were a week apart on a shared free instance, so this is not a controlled comparison.

#### What this run does and does not show

- **It shows** that fixing the graph was worth it for the record search, and that on this graph a correct capability, taken from the key, does not find the answer record more often than the question text alone.
- **It does not show** that routing cannot help. Embeddings were off, the event search cannot see other sessions, only 39 capabilities are bound to the graph, and a capability follows links one step only. Each of these limits what a right route can do.
- **It is one run,** not reviewed by anyone else, on synthetic data.

Re-ordering by model has not been run on the third graph. The candidate lists for it are saved, and it needs new paid calls.

## What we learned

1. **Decision models route well at the coarse level.** Top ontology was right for roughly 9 in 10 questions on both question sets where it was scored. Capabilities (L3) are clearly easier for them than tasks (L4). Getting the exact set of ontologies right is much harder than getting the top one.
2. **On ingestion, routing saves work and removes noise.** It cut extraction calls and unexpected records in both ingestion studies. It never increased the number of correct records.
3. **Routing does not check facts.** A question about an approval routes to the same ontology as a statement of one. The fix was a separate rule that keeps only what the text states.
4. **A correct route cannot rescue a weak graph or a weak search.** In every retrieval run the limit was downstream of the model: too few links, a filter that removed needed records, or evidence that never reached the candidate list.
5. **A hard ontology filter is the wrong way to use a route.** It removes the far end of cross-ontology links. Using the route to choose a starting point and links works better than using it to exclude.
6. **Check the graph before testing retrieval.** The ledger comparison is what revealed that the first large graph was wrong. Without an independent truth for the graph, a retrieval score cannot be read.
7. **Save every model answer.** Extraction and routing answers are stored by request hash. That made reruns free and let us test seven rule variants in minutes.

## Limits and open questions

**The retrieval hypothesis is still open.** It has not been supported, and it has not had a fair test either: only one retrieval run has been made on a graph checked against the ledger (chapter 7), with embeddings off, and it did not support it.

- **All data is synthetic.** One simulated company per dataset, written by language models. Realism was reviewed by models, not by domain experts.
- **No confidence intervals, one run per setup.** Differences of a few hundredths mean nothing at these sample sizes.
- **The effect of session routing on the graph is not isolated.** In the second graph, routing changed together with pack fixes and added context. There is no matching run without routing.
- **Session routing needs the finished session.** It does not show that routing event by event, as events arrive, works as well.
- **Top three always picks three packs,** even when nothing fits.
- **Only Jev has been tested for session routing.** OpenAI Decisions and Gemini have no result there.
- **The 0.70 cut-off was carried over** from the earlier evaluation and may not suit every provider.
- **The development questions are unbalanced.** All 54 are asked inside the session that holds the answer, unlike the held-out set. Settings chosen on them may not transfer.
- **The stated-only rule was tuned against the same ledger** that later judges the graph.
- **The experiment’s Engram code differs from the product branch.** Session routing, exchange context and the stated-only rule exist only on the experiment branch. Its retrieval code also differs, so these scores do not describe the product as it stands.
- **Known gaps in the third graph.** DEPLOYS links at 145 of 157, LINKED_CHANGE at 30 of 34, and 66 Change and Release records that are not in the ledger.
- **Event search has no content embeddings in these runs.** It also looks only inside the asking session, which is why it finds nothing for cross-ontology questions asked elsewhere.

## Where it stands and what to do next

| Piece | State on 21 December |
| --- | --- |
| Third graph on Spanner (database `engram-sim-company`) | Built and compared with the ledger |
| Routing decisions, Jev and OpenAI Decisions, 216 questions | Saved; the question catalogue is unchanged, so they are reused |
| Retrieval and scoring on the third graph | Done on 21 December, embeddings off (chapter 7) |
| Re-ordering by model on the third graph | Not started; needs new paid calls (at most 432 short requests) |
| Gemini Decision as a third provider | Code committed, never run; needs a `GEMINI_API_KEY` |
| Microsoft-Decision-1 | Researched only |

Suggested order of work:

1. **Read the rerun.** Compare each arm with the first-graph scores, split by single-ontology and cross-ontology questions. The first thing to look at is whether the answer key’s own capability now beats the baseline.
2. **Rebalance the development questions** across in-session and new-session questions before choosing any setting on them.
3. **Turn on content embeddings and event vector search** on Spanner and rerun the baseline. The code is on the branch (`EXPERIMENT_EMBEDDINGS`), but it has not been run on Spanner. This addresses the event search finding nothing across sessions.
4. **Add Gemini Decision** once a key is available, with its cut-off chosen on development questions.
5. **Isolate the ingestion effect.** Build the graph once without session routing, same packs and rules, to see what routing alone changes.
6. **One held-out run** with the chosen settings, then an independent review before any claim is made.

Two decisions are waiting on the owner: whether to spend on the model re-ordering step, and whether to file the engine problems found along the way as issues.

## How to run it and where everything lives

Everything for chapters 3 to 7 is in the public repository `arunmenon/Engram`, branch `exp/177-task-retrieval` (last commit `f50efe53`), under `experiments/task_retrieval/`. PR #193 for that branch is closed and not merged. With the saved answers present, no model key is needed.

| Step | Script | Makes paid calls |
| --- | --- | --- |
| Simulate the company | `simulate_company.py`, `write_company_world.py` | Yes (already done) |
| Build packs and the question catalogue | `build_packs.py`, `build_catalogue.py` | No |
| Score sessions for pack selection | `label_sessions.py` | Only for sessions not saved |
| Build questions, freeze the key | `build_questions.py`, `freeze_key.py` | No |
| Build the graph | `ingest.py` | No, replays saved answers |
| Compare graph with ledger | `compare_ledger.py` | No |
| Route the questions | `route.py` | Only for requests not saved |
| Retrieve, score | `retrieve.py`, `score.py`, `score_levels.py` | No |
| Re-order candidates | `candidates.py`, `rerank.py` | Yes, one request per question per provider |

| Setting | Values | Effect |
| --- | --- | --- |
| `EXPERIMENT_DATASET` | unset, `scenario`, `simulation_company` | Which dataset |
| `EXPERIMENT_BACKEND` | `spanner`, `memory` | Storage. Memory is for checks only; no reported number comes from it. |
| `EXPERIMENT_PROVIDERS` | `jev,openai` (default), add `gemini` | Decision models compared |
| `EXPERIMENT_PACK_SELECTION` | `top3` | Extraction asks only the top three packs per session |
| `EXPERIMENT_REQUIRE_STATED` | `true` (default), `false` | The stated-only rule |
| `EXPERIMENT_EMBEDDINGS` | `off`, `type`, `content`, `seeds` | Event embeddings and vector search |

Things to know before touching it:

- **Do not read the answer keys.** `inputs/answer-key.json` and `inputs/task-labels.json` in each dataset are read by scripts only. Inspect individual questions only in the development set.
- **Test rule changes in memory first.** A full replay takes about two minutes. A Spanner rebuild takes many hours.
- **To rebuild on Spanner,** delete the database and run `ingest.py`; it creates the database with its schema. A pre-created empty database fails the schema check.
- **Run with `PYTHONPATH=src:experiments/task_retrieval`** from the worktree, or the scripts import another checkout’s code.
- **Spanner is a free trial instance** that expires on 3 January 2027.

### Sources

- Issue: [#177](https://github.com/arunmenon/Engram/issues/177)
- Chapter 1 report: [ingestion-177 README](https://github.com/arunmenon/Engram/blob/9cfa662ce68d6edee47c60003c538125a4884ba6/docs/review/ontology-platform/ingestion-177/README.md)
- Chapters 3 and 4 results: [RESULTS.md](https://github.com/arunmenon/Engram/blob/f50efe5338937e6df1f3472f8e298bc8f93b18f2/experiments/task_retrieval/RESULTS.md)
- Chapters 5 and 6 outputs: [simulation_company/out](https://github.com/arunmenon/Engram/tree/f50efe5338937e6df1f3472f8e298bc8f93b18f2/experiments/task_retrieval/simulation_company/out)
- Chapter 2 report: [routing-benchmark-report.md](routing-benchmark-report.md)
