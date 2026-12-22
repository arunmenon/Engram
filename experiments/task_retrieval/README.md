# Task-guided retrieval experiment

Does narrowing a question to an ontology, and then to a curated task of that
ontology, help Engram retrieve the right evidence? This directory holds
everything needed to rerun the experiment: the events, the ontology packs, the
task taxonomy, the questions, the frozen answer key, the cached model answers
and the scripts.

## The flow under test

1. **Ingestion.** 1,223 ordinary agent events (`inputs/events.jsonl`, synthetic)
   go through Engram's event API. The projection worker projects them. The pack
   extraction worker reads each event with a language model and writes the
   records and links the ontology packs allow.
2. **Routing.** A decision model (TypeSafe Jev, OpenAI Decisions) reads the
   question and chooses the ontologies it is about, a shared intent (why, when,
   what, ...) and, within each chosen ontology, a curated task.
3. **Retrieval.** Engram is asked the question with those choices:
   the record search starts at the task's record type and follows the task's
   links; the event search uses the shared intent.
4. **Scoring.** Ranked evidence is graded against a frozen answer key.

The task taxonomy lives in the pack definition. Each pack in `packs/` carries
`retrieval.tasks`: the curated tasks of that ontology, each with the record
types it starts from and the links it follows. `packs/` is generated from
`inputs/` by `build_packs.py`.

## Files

| Path | What it is |
|---|---|
| `inputs/events.jsonl` | The 1,223 synthetic events |
| `inputs/packs/` | The seven domain packs as authored (the eighth, `pdlc`, ships with Engram) |
| `inputs/taxonomy/` | The curated task taxonomy and its bindings to record types and links |
| `inputs/extraction-proposals.yaml` | What the extraction model may propose, per pack |
| `inputs/questions.json` | 48 questions: 12 development, 36 held out |
| `inputs/answer-key.json` | The frozen answer key (`answer-key.sha256`) |
| `packs/` | Generated packs: inputs plus extraction scope and `retrieval.tasks` |
| `cache/extraction-responses.jsonl` | The extraction model's answers, by prompt hash |
| `cache/provider-receipts.jsonl` | The decision models' answers, by request hash |
| `out/` | Generated: graph, decisions, raw retrieval answers, scores |

## Running it

From the repository root, with Engram's dependencies installed:

```bash
export PYTHONPATH=src:experiments/task_retrieval
export CG_SPANNER_PROJECT=... CG_SPANNER_INSTANCE=... CG_SPANNER_DATABASE=...   # a new database name

python experiments/task_retrieval/build_packs.py       # inputs -> packs/
python experiments/task_retrieval/build_catalogue.py   # packs -> out/catalogue.json
python experiments/task_retrieval/ingest.py            # events -> graph (once per database)
python experiments/task_retrieval/route.py             # questions -> out/decisions.json
python experiments/task_retrieval/retrieve.py          # every arm -> out/retrieval.json
python experiments/task_retrieval/score.py             # -> out/scores.json, out/results.md
```

With the two caches present, no model or provider credential is needed and no
model call is made. Spanner credentials are the application default ones, or
the local gcloud login when `EXPERIMENT_GCLOUD_BIN` names the gcloud binary.
The database is created if missing, with the record search index. An ingest
that was interrupted resumes on the same database.

`EXPERIMENT_BACKEND=memory` runs every stage on Engram's in-process reference
backend in a few seconds. Use it to check the scaffold. It says nothing about
storage behaviour, and no reported number comes from it.

To change the events, packs, proposals or questions, refill the caches:
`fill_extraction_cache.py` needs `OPENAI_API_KEY`; `route.py --max-new-requests N`
needs `TYPESAFE_API_KEY` and `OPENAI_API_KEY`.

## Arms

| Arm | Record search | Event search |
|---|---|---|
| `baseline` | question only | question only |
| `<provider>:ontology` | limited to the chosen ontologies | question only |
| `<provider>:task` | the chosen task, within the chosen ontologies | question only |
| `<provider>:task+intent` | as above | the chosen shared intent |
| `label:task` | the task the answer key names | question only |
| `fixed:<intent>` | question only | one intent for every question |

`label:task` shows what retrieval does when the task choice is right.
`fixed:<intent>` shows how much of an intent's effect is the intent itself.

## How the questions and key were made

A second model (Gemini) wrote the questions and the answer key from the graph's
records, links and source events, and a second pass by the same model checked
every key entry (43 accepted, 5 amended). The person running the experiment did
not read the key. Half of the answerable questions are asked inside the session
that holds the evidence and half from a new session. Engram's event search
answers within a session only, so new-session questions can be answered through
records alone.

## What makes it repeatable

- Extraction prompts do not depend on what was ingested earlier (checked at
  start), so the extraction cache is complete and the graph is the same on
  every run. `out/ingest-report.json` records the graph digest.
- Provider answers are stored by request hash and replayed.
- The answer key is frozen by hash before retrieval runs.

## Known limits

- One synthetic tenant, 1,223 events, 48 questions. No confidence intervals.
- The extraction model's answers are replayed from the cache; a new model call
  for the same prompt may differ.
- The experiment packs are served without a recorded pack evaluation
  (`CG_ONTOLOGY_SERVE_UNEVALUATED=true`).
- A record carries one source event in its provenance; that event is its
  evidence here, although a record may have been stated in several events.
- `sales` `FULFILLED_BY_RELEASE` cannot be extracted: the release it ends at
  cannot be proposed from text.
- The API is called in process (no network between the client and Engram).
  Latency therefore covers Engram and its storage, not HTTP transport.
- Embeddings are not configured, so the event search has no vector channel.

## Files left out of the repository

- `simulation_company/out/graph.json` (29 MB, every node and edge of the
  60-day company graph) is not committed. `ingest.py` writes it again;
  `score_levels.py`, `compare_ledger.py` and `analyze.py` read it.
- Run logs are not committed.

## Embeddings run (21 December 2026)

`simulation_company/out/embedding-seeds/` holds the retrieval and scores of the
same 216 questions with `EXPERIMENT_EMBEDDINGS=seeds` (event content embedded,
event vector seeds on). `score_levels.py` was not run for it.

Results are in `RESULTS.md`.
