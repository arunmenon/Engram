# Context Graph — Project Guide

For reviews across all eight Engram pillars, apply the [cross-pack verification instructions](AGENTS.md#cross-pack-verification).

## Overview

A traceability-first context graph service for AI agents. Captures immutable event records of agent/tool actions, projects them into a graph for lineage queries, and returns provenance-annotated context to agents.

## Architecture (from ADRs)

- **Stack**: Python 3.12+ / FastAPI / Pydantic v2
- **Dual Store**: Redis Stack (source of truth, immutable event ledger) + Neo4j Community (query-optimized graph projection)
- **Projection**: 4 async consumer groups read from Redis Streams → project into Neo4j
- **API**: REST endpoints at `/v1/` for event ingest, session context retrieval, subgraph query, and node lineage

### Dual Store Roles (ADR-0003, ADR-0010)

| Store | Role | Data |
|-------|------|------|
| Redis Stack (Streams + JSON + Search) | Event ledger, source of truth | Immutable events, hot/cold tiers |
| Neo4j Community | Derived graph projection | 11 node types, 20 edge types, intent-weighted traversal |

### Consumer Groups (ADR-0013)

| Consumer | Stream Group | Trigger | LLM Required |
|----------|-------------|---------|-------------|
| Consumer 1: Graph Projection | `graph-projection` | Per-event | No |
| Consumer 2: Session Extraction | `session-extraction` | Session end | Yes |
| Consumer 3: Enrichment | `enrichment` | Per-event-batch | No (embedding model) |
| Consumer 4: Consolidation | `consolidation` | Scheduled (6h) | Yes |

## Key Design Principles

1. **Traceability over memory** — every piece of context must have provenance back to source events
2. **Immutable events** — never mutate the event ledger; append-only with idempotent ingestion via Lua dedup script
3. **Derived projection** — Neo4j is disposable and rebuildable from Redis events
4. **Framework-agnostic domain** — `domain/` package must have zero imports from FastAPI or any web framework
4a. **Backend-neutral core** (ADR-0019) — only `adapters/` imports `redis`, `neo4j` or other storage libraries; everything else opens stores via `adapters/registry.py` and uses `ports/` (enforced by `tests/unit/test_hex_purity.py`). No query text crosses a port: add a named operation instead of calling `run_session_query`.
5. **Bounded queries** — all graph queries enforce depth, node count, and timeout limits
6. **System-owned retrieval** — the context graph infers intent, selects seeds, and surfaces proactive context

## Project Structure

```
src/context_graph/
    settings.py               # Pydantic BaseSettings (CG_ env prefix)
    domain/                   # Pure Python — NO framework imports
        models.py             # Event, Node, Edge, Query, Atlas models (FROZEN Phase 1)
        validation.py         # Event envelope rules
        projection.py         # Event → graph transform logic
        scoring.py            # 4-factor Ebbinghaus decay scoring
        intent.py             # Rule-based intent classification
        lineage.py            # Bounded traversal algorithms
        consolidation.py      # Re-consolidation logic
        forgetting.py         # Retention tier enforcement
        extraction.py         # Extraction target models
        entity_resolution.py  # Three-tier entity resolution
        user_memory.py        # Identity and merging of preferences and skills: one record per statement
        keyword_search.py     # search_text built from payload at ingest; any-term query terms (keyword channel)
        ontology.py           # Ontology pack format + OntologyRegistry: compose, validate, version hash (ADR-0018)
        pack_expressions.py   # Projection-rule value language ($.x, $event.x, regex, map, sha256, ...)
        pack_projection.py    # PackProjector: event + pack rules -> node/edge/state writes (no I/O)
        pack_intents.py       # RegistryIntents: intent classification, weights, seed strategy from packs
        pack_extraction.py    # ExtractionProfile from packs: prompt, output schema, answer -> plan
        pack_versioning.py    # classify_change: none / additive / mapping / breaking; pack version checks
    ports/                    # typing.Protocol interfaces (FROZEN Phase 1)
        event_store.py        # EventStore protocol
        event_log.py          # EventLog protocol: worker reads, retention, ordered read_after; MigrationTarget (ADR-0019)
        subscription.py       # Subscription protocol: consumer groups (ADR-0019)
        graph_reads.py        # GraphReads protocol: bounded reads for retrieval (ADR-0019)
        graph_backend.py      # GraphBackend: GraphStore + GraphMaintenance + UserStore + reads
        search.py             # KeywordIndex / VectorIndex, SearchHit with 0-1 scores (ADR-0019)
        pack_graph.py         # PackGraph: generic upsert_nodes/upsert_edges/change_states/find/neighbors (ADR-0018)
        retrieval.py          # Retrieval protocol used by context/lineage/query routes
        errors.py             # Neutral storage errors; adapters translate driver errors
        graph_store.py        # GraphStore protocol
        embedding.py          # EmbeddingService protocol
        extraction.py         # ExtractionService protocol
    retrieval/                # Backend-neutral retrieval engine (ADR-0019) — ports only
        engine.py             # get_subgraph / get_context / get_lineage
        access.py             # AccessRecorder: read counts saved in batches, off the query path
        atlas.py              # Atlas node + adjacency helpers
        artifacts.py          # ArtifactRetriever: pack-type questions (seeds, traversal, admission, completeness)
    adapters/
        registry.py           # Opens stores by CG_STORAGE_* (ADR-0019); the only way in from api/ and worker/
        search.py             # KeywordIndex/VectorIndex over EventStore/GraphStore search methods
        errors.py             # translate_errors class decorator
        graph_ops.py          # Generic GraphBackend methods over 8 storage primitives (memory, Spanner)
        memory/               # In-memory reference backend for every port (CG_STORAGE_*=memory)
            log.py            # EventLog
            stream.py         # Stream + consumer groups shared by log and subscriptions
            subscription.py   # Subscription
            graph.py          # Graph primitives for graph_ops
        spanner/              # Cloud Spanner backend for every port (CG_STORAGE_*=spanner, CG_SPANNER_*)
            schema.py         # DDL: Events, consumer tables, GraphNodes/GraphEdges, property graph, indexes; schema check on open
            commits.py        # Commit budgets: writes split under Spanner's mutation and size limits
            log.py            # EventLog: commit-ts positions, sharded by session, full-text search
            subscription.py   # Consumer groups: per-shard cursors, deliveries, dead letters
            graph.py          # Graph primitives + GQL lineage and vector-index fast paths
            search.py         # KeywordIndex with native SCORE
        redis/                # Redis Stack EventStore implementation
            store.py          # XADD, JSON.SET, FT.SEARCH
            subscription.py   # Consumer groups: XREADGROUP, XACK, XAUTOCLAIM, DLQ
            lua/              # Lua scripts (ingest.lua, dedup)
            indexes.py        # RediSearch index definitions
        neo4j/                # Neo4j GraphStore implementation
            store.py          # MERGE-based Cypher
            queries.py        # Intent-weighted traversals
            graph_reads.py    # GraphReads implementation (Cypher for the retrieval engine)
            retrieval.py      # Compatibility: RetrievalPipeline = engine wired to a Neo4j driver
            maintenance.py    # Batch pruning, centrality
            user_queries.py   # User subgraph queries
            ontology_schema.py # Constraints and indexes generated from the ontology registry
            pack_graph.py     # PackGraph in Cypher (labels checked, values parameterised)
        llm/                  # LLM client adapter
            client.py         # Instructor/litellm
    api/                      # FastAPI layer
        app.py                # Factory: create_app()
        routes/               # events, context, query, artifacts, ontology, lineage, health, entities, admin, users, webhooks
        middleware.py         # Error handling, metrics
        ingest.py             # Bounded, gzip-aware ingest bodies; event checks for /events, /batch, /import
        dependencies.py       # Dependency injection
    ontology/                 # Pack files and loader (ADR-0018); CG_ONTOLOGY_PACKS selects packs (core always)
        loader.py             # Strict YAML parsing, pack lookup, load_registry()
        runtime.py            # configured_registry / configured_projector from CG_ONTOLOGY_*
        versioning.py         # Graph's recorded ontology (OntologyState); reconcile at projection start
        evaluation.py         # <pack>.eval.yaml sets: the gate for retrieval weights
        task_bindings.py      # Curated task bindings -> a pack's retrieval.tasks section (#191)
        rebuild.py            # Blue/green: ledger -> fresh graph via LedgerReplay, gate, record
        __main__.py           # python -m context_graph.ontology status|evaluate|rebuild --target CG_KEY=VALUE
        packs/                # core, memory, user (today's schema) and pdlc .pack.yaml
    migration/                # Ledger copy, mirror (dual run) and comparison between backends (ADR-0019 §7)
        mirror.py             # LogMirror: ordered read → import with legacy_position; target is its checkpoint
        compare.py            # Ledger / graph / retrieval divergence reports
        __main__.py           # python -m context_graph.migration copy|mirror|compare --to <backend>
    sources/                  # Source adapters: GitHub / Jira webhooks -> pdlc.* events (pure)
    worker/                   # Consumer workers (separate processes)
        consumer.py           # Base consumer class (backend-neutral, over Subscription)
        projection.py         # Consumer 1: structural graph projection + ontology pack rules
        pack_projection.py    # apply_plan: pack projection plans through PackGraph
        pack_extraction.py    # LLM proposals from pack extraction sources (group pack-extraction)
        extraction.py         # Consumer 2: LLM session extraction
        enrichment.py         # Consumer 3: embeddings, SIMILAR_TO, REFERENCES
        consolidation.py      # Consumer 4: summaries, forgetting, patterns
```

## Graph Schema (ADR-0009, ADR-0011, ADR-0012)

### 11 Node Types

| Node Type | Label | Source |
|-----------|-------|--------|
| Event | `:Event` | ADR-0009 — projected from Redis events |
| Entity | `:Entity` | ADR-0009 — derived during enrichment |
| Summary | `:Summary` | ADR-0009 — created during re-consolidation |
| UserProfile | `:UserProfile` | ADR-0012 — persistent cross-session user profile |
| Preference | `:Preference` | ADR-0012 — user preference as first-class node |
| Skill | `:Skill` | ADR-0012 — user skill/competency |
| Workflow | `:Workflow` | ADR-0012 — detected workflow pattern |
| BehavioralPattern | `:BehavioralPattern` | ADR-0012 — cross-session behavioral pattern |
| Belief | `:Belief` | ADR-0009 Amendment — inferred/stated belief with confidence and category |
| Goal | `:Goal` | ADR-0009 Amendment — tracked user/agent goal with lifecycle status |
| Episode | `:Episode` | ADR-0009 Amendment — coherent event group within a session |

### 20 Edge Types

| Edge Type | From → To | View | Source |
|-----------|-----------|------|--------|
| FOLLOWS | Event → Event | Temporal | ADR-0009 |
| CAUSED_BY | Event → Event | Causal | ADR-0009 |
| SIMILAR_TO | Event → Event | Semantic | ADR-0009 |
| REFERENCES | Event → Entity | Entity | ADR-0009 |
| SUMMARIZES | Summary → Event/Summary | Hierarchical | ADR-0009 |
| SAME_AS | Entity → Entity | Entity Resolution | ADR-0011 |
| RELATED_TO | Entity → Entity | Entity Resolution | ADR-0011 |
| HAS_PROFILE | Entity → UserProfile | User | ADR-0012 |
| HAS_PREFERENCE | Entity → Preference | User | ADR-0012 |
| HAS_SKILL | Entity → Skill | User | ADR-0012 |
| DERIVED_FROM | Pref/Pattern/Skill/Workflow → Event | Provenance | ADR-0012 |
| EXHIBITS_PATTERN | Entity → BehavioralPattern | Behavioral | ADR-0012 |
| INTERESTED_IN | Entity → Entity | User | ADR-0012 |
| ABOUT | Preference → Entity | User | ADR-0012 |
| ABSTRACTED_FROM | Workflow → Workflow | Behavioral | ADR-0012 |
| PARENT_SKILL | Skill → Skill | User | ADR-0012 |
| CONTRADICTS | Belief → Belief | Epistemic | ADR-0009 Amendment |
| SUPERSEDES | Belief → Belief | Epistemic | ADR-0009 Amendment |
| PURSUES | Entity → Goal | Motivational | ADR-0009 Amendment |
| CONTAINS | Episode → Event | Episodic | ADR-0009 Amendment |

### 8 Intent Types

`why`, `when`, `what`, `related`, `general`, `who_is`, `how_does`, `personalize`

## Event Schema (ADR-0004 + ADR-0010)

Required: `event_id` (UUID), `event_type` (dot-namespaced), `occurred_at`, `session_id`, `agent_id`, `trace_id`, `payload_ref`, `global_position` (Redis Stream entry ID, auto-assigned).

Optional: `tool_name`, `parent_event_id` (UUID), `ended_at`, `status`, `schema_version` (int), `importance_hint` (1-10).

## ADR-to-Module Mapping

| ADR | Primary Module(s) |
|-----|-------------------|
| ADR-0001 | Core principles — enforced throughout |
| ADR-0002 | `pyproject.toml`, stack choices |
| ADR-0003 | `adapters/redis/`, `adapters/neo4j/` |
| ADR-0004 | `domain/models.py` (Event), `domain/validation.py` |
| ADR-0005 | `worker/consumer.py`, `worker/projection.py` |
| ADR-0006 | `api/routes/*`, `domain/models.py` (Atlas pattern) |
| ADR-0007 | `settings.py` (tier config) |
| ADR-0008 | `domain/scoring.py`, `domain/forgetting.py`, `worker/consolidation.py` |
| ADR-0009 | `domain/models.py` (edges/nodes/intents), `domain/intent.py` |
| ADR-0010 | `adapters/redis/store.py`, `adapters/redis/lua/` |
| ADR-0011 | `domain/models.py` (enums/taxonomy), `domain/entity_resolution.py` |
| ADR-0012 | `domain/models.py` (user types), `adapters/neo4j/user_queries.py` |
| ADR-0013 | `worker/extraction.py`, `adapters/llm/client.py` |

## Coding Conventions

- Use descriptive variable names
- Never implement mock data — real functionality or TODO comments
- Don't use adjectives in file names
- Use `redis` async client (redis-py with hiredis)
- Use `neo4j` async driver with MERGE-based Cypher for idempotent writes
- Use `orjson` via `ORJSONResponse` for JSON serialization
- Use `typing.Protocol` for port interfaces (not ABCs)
- Pydantic v2 with strict mode for event validation
- Use `structlog` for structured logging
- All configuration in `settings.py` — no hardcoded magic numbers
- Event types: dot-namespaced (`agent.invoke`, `tool.execute`)
- Edge types: UPPER_SNAKE_CASE (`CAUSED_BY`, `SIMILAR_TO`)
- Redis keys: colon-namespaced (`evt:{event_id}`, `events:{session_id}`)
- Bulk ingestion: history goes through `POST /v1/events/import` (admin key, NDJSON); its ordering contract is in `docs/runbooks/bulk-import.md`
- Ontology packs: a new domain pack follows `docs/runbooks/pack-authoring.md` (worked example: `tests/fixtures/packs/crm/`)
- Storage backends: a new or changed adapter must pass `tests/conformance/` (ADR-0019 §5); the memory backend is the reference and runs in the unit job, Redis, Neo4j and Spanner (emulator, `CG_SPANNER_EMULATOR_HOST`) run as `integration`

## Spanner cost

Passing `tests/conformance/` shows a backend returns the right results. It says nothing about the work done to get them. Apply these rules to every change that reads or writes storage; the full text is `docs/runbooks/spanner-cost-review.md`.

- The database filters, orders and limits. Never read a label or a table and then filter, sort or slice in Python.
- Name the access path of every read: primary key, a named index, or a scan. A limit bounds the output, not the rows examined; state how rows examined grow.
- Every storage operation is a bounded lookup, a paged listing, or an approved bulk operation (rebuild, migration). A new scan outside an approved bulk operation needs an issue number before merge.
- Pack record properties live in one JSON column with no index. A lookup by a pack field examines every record of that label (#167, #252); do not add one silently.
- State the write cost (rows and index entries per event, within `adapters/spanner/commits.py` budgets) and the contention (rows written concurrently, behaviour when the transaction is aborted).
- The memory backend and the emulator are not evidence of Spanner cost. Evidence is a hosted run of the `scripts/engram_*_probe.py` probes. When nothing was measured, write "not measured".
- Every pull request fills in its `## Spanner cost` section. CI checks it for changes under `adapters/`, `ports/`, `retrieval/`, `worker/`, `migration/` and `ontology/rebuild.py`.

## API Response Pattern

All graph query responses use the Atlas pattern:
```json
{
  "nodes": {
    "node-id": {
      "node_type": "Event",
      "attributes": {...},
      "provenance": {
        "event_id": "...", "global_position": "1707644400000-0",
        "source": "redis", "occurred_at": "...", "session_id": "...",
        "agent_id": "...", "trace_id": "..."
      },
      "scores": {"decay_score": 0.87, "relevance_score": 0.92, "importance_score": 7},
      "retrieval_reason": "direct"
    }
  },
  "edges": [{"source": "...", "target": "...", "edge_type": "FOLLOWS", "properties": {"delta_ms": 1200}}],
  "pagination": {"cursor": "...", "has_more": false},
  "meta": {
    "query_ms": 145, "nodes_returned": 18, "truncated": false,
    "inferred_intents": {"why": 0.7, "when": 0.4},
    "seed_nodes": ["entity:card_declined"],
    "proactive_nodes_count": 3,
    "scoring_weights": {"recency": 1.0, "importance": 1.0, "relevance": 1.0},
    "capacity": {"max_nodes": 100, "used_nodes": 18, "max_depth": 1, "requested_max_depth": 3}
  }
}
```

## Dependencies

```
fastapi>=0.115, uvicorn[standard]>=0.32, pydantic>=2.9, pydantic-settings>=2.5,
redis>=5.0, neo4j>=5.25, orjson>=3.10, structlog>=24.4, prometheus-client>=0.21
```

Dev: `pytest>=8.0, pytest-asyncio>=0.24, pytest-cov>=6.0, ruff>=0.8, mypy>=1.13, pre-commit>=4.0, httpx>=0.28`

Future (Phase 3+): `sentence-transformers, instructor, litellm`

## Contract Freeze Rules (Implementation Phases)

- Phase 0 outputs are FROZEN for Phase 1+: `docker-compose.yml`, `redis.conf`, `constraints.cypher`, `tests/infra/*`
- Phase 1 outputs are FROZEN for Phase 2+: `domain/models.py`, `ports/*`, `settings.py`
- Phase 2 outputs are FROZEN for Phase 3+: `adapters/redis/store.py`, `adapters/neo4j/store.py`
- Phase 3 outputs are FROZEN for Phase 4+: `domain/scoring.py`, `api/routes/query.py`
- "Frozen" means: DO NOT modify existing method signatures or model fields. You MAY add new methods, new fields (with defaults), new files.

## File Ownership Zones (Per Phase)

### Phase 2: Core Event Store + Projection
| Agent | Files |
|-------|-------|
| data-engineer | `adapters/redis/*`, `adapters/neo4j/store.py`, `adapters/neo4j/queries.py` |
| domain-architect | `domain/projection.py`, `worker/consumer.py`, `worker/projection.py` |
| api-engineer | `api/app.py`, `api/routes/events.py`, `api/routes/health.py`, `api/middleware.py`, `api/dependencies.py` |

### Phase 3: Graph Schema + API + Decay
| Agent | Files |
|-------|-------|
| domain-architect | `domain/scoring.py`, `domain/lineage.py`, `domain/intent.py` |
| data-engineer | `adapters/neo4j/queries.py` (extend), `worker/enrichment.py` |
| api-engineer | `api/routes/context.py`, `api/routes/query.py`, `api/routes/lineage.py`, `api/routes/entities.py` |

### Phase 4: Memory Intelligence
| Agent | Files |
|-------|-------|
| memory-architect | `domain/consolidation.py`, `domain/forgetting.py`, `worker/consolidation.py`, `adapters/neo4j/maintenance.py`, `adapters/redis/trimmer.py` |
| test-api-engineer | `api/routes/admin.py`, tests |

### Phase 5: Personalization + Extraction
| Agent | Files |
|-------|-------|
| domain-architect | `domain/extraction.py`, `domain/entity_resolution.py`, `domain/models.py` (extend) |
| data-engineer | `worker/extraction.py`, `adapters/llm/client.py`, `adapters/neo4j/user_queries.py` |
| api-engineer | `api/routes/users.py`, extend `api/routes/query.py` |


## Operator UI and AI-native interaction reviews

For substantive workbench/operator UI work, including explain panels, request review,
onboarding usability and narrow/430px layouts, read
`.claude/skills/ai-native-ui-review/SKILL.md` and its relevant references. The declarative
routing index is `.claude/skills/skill-rules.json`; match task meaning, not keywords alone.
This instruction supplies routing; no automatic skill hook is assumed or installed.

The project-local copy is available without Codex's home directory. When updating the
installed Codex skill or this mirror, synchronize both intentionally and verify content
matches; do not overwrite an independently changed copy silently. All existing task,
review and authorization boundaries still apply.
