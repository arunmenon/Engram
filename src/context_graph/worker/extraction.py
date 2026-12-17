"""Consumer 2: Session Knowledge Extraction worker (ADR-0013).

Listens for ``system.session_end`` events delivered by its subscription.
When a session ends, collects all session events, runs LLM-based
knowledge extraction, and writes results (entities, preferences,
skills, interests) to Neo4j.

Source: ADR-0013 Consumer 2
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

import structlog

from context_graph.domain.contradiction import detect_preference_contradictions
from context_graph.domain.entity_resolution import (
    EntityResolutionAction,
    SemanticCandidate,
    compute_transitive_closure,
    resolve_close_match,
    resolve_exact_match,
    resolve_semantic_match,
)
from context_graph.domain.extraction import locate_evidence, payload_fields, turns_naming
from context_graph.domain.models import Edge, EdgeType, Event
from context_graph.ports.errors import RuntimeFencedError
from context_graph.worker.consumer import BaseConsumer

if TYPE_CHECKING:
    from context_graph.adapters.llm.client import LLMExtractionClient
    from context_graph.domain.pack_bundle import ActiveBundle
    from context_graph.ports.embedding import EmbeddingService
    from context_graph.ports.event_log import EventLog
    from context_graph.ports.graph_store import GraphStore
    from context_graph.ports.subscription import Subscription
    from context_graph.ports.user_store import UserStore
    from context_graph.settings import Settings

log = structlog.get_logger(__name__)


def _turn_texts(events: list[Event], documents: list[dict[str, Any]]) -> list[str]:
    """What each event says, as the model was shown it, in event order."""
    from context_graph.adapters.llm.client import event_payload

    by_id = {str(document.get("event_id", "")): document for document in documents}
    return [
        "\n".join(
            text
            for _name, text in payload_fields(event_payload(event, by_id.get(str(event.event_id))))
        )
        for event in events
    ]


def _reference(event_id: str, entity_id: str) -> Edge:
    return Edge(source=event_id, target=entity_id, edge_type=EdgeType.REFERENCES)


class _Evidence:
    """Finds the events of one session that support each extracted item.

    An item whose quote matches no single event (one spanning two turns, for
    example) keeps the whole session as its source, with no turn index.
    """

    def __init__(
        self,
        session_id: str,
        event_ids: list[str],
        turns: list[str],
        times: list[datetime],
        result: dict[str, Any],
    ) -> None:
        self._times = [t if t.tzinfo else t.replace(tzinfo=UTC) for t in times]
        self._session_id = session_id
        self._event_ids = event_ids
        self._turns = turns
        self._model_id = result.get("model_id")
        self._prompt_version = result.get("prompt_version")

    def _events(self, indexes: list[int]) -> list[str]:
        if indexes:
            return [self._event_ids[index] for index in indexes]
        log.warning("extraction_evidence_not_located", session_id=self._session_id)
        return self._event_ids

    def mentions(self, item: dict[str, Any], name: str) -> list[str]:
        """Events that hold the item's quote or name it."""
        quoted = locate_evidence(item.get("source_quote", ""), self._turns)
        return self._events(sorted({*quoted, *turns_naming(name, self._turns)}))

    def derivation(self, item: dict[str, Any]) -> tuple[list[str], dict[str, Any]]:
        """Events that hold the item's quote, and what its links should record."""
        indexes = locate_evidence(item.get("source_quote", ""), self._turns)
        return self._events(indexes), {
            "method": "llm_extraction",
            "session_id": self._session_id,
            "model_id": self._model_id,
            "prompt_version": self._prompt_version,
            "evidence_quote": item.get("source_quote"),
            "turn_index_by_event": {self._event_ids[index]: index for index in indexes},
            # When it was said, not when it is processed: an old session processed
            # late must not override a newer statement
            "observed_at": max(self._times[index] for index in indexes or range(len(self._times)))
            .astimezone(UTC)
            .isoformat(),
        }


class ExtractionConsumer(BaseConsumer):
    """Consumer 2: Session Knowledge Extraction.

    Triggers on ``system.session_end`` events. Collects all events from
    the ended session, runs LLM extraction, and writes extracted
    knowledge to the Neo4j graph.
    """

    def __init__(
        self,
        subscription: Subscription,
        event_log: EventLog,
        llm_client: LLMExtractionClient,
        settings: Settings,
        embedding_service: EmbeddingService | None = None,
        graph_store: GraphStore | None = None,
        user_store: UserStore | None = None,
        bundle: ActiveBundle | None = None,
    ) -> None:
        super().__init__(
            subscription,
            block_timeout_ms=settings.consumer.block_timeout_ms,
            max_retries=settings.consumer.max_retries,
        )
        self._event_log = event_log
        self._llm_client = llm_client
        self._settings = settings
        self._session_turn_counts: dict[str, int] = {}
        self._mid_session_interval: int = getattr(settings, "mid_session_extraction_interval", 50)
        self._embedding_service = embedding_service
        self._graph_store = graph_store
        from context_graph.ontology.runtime import configured_bundle

        if bundle is None:
            bundle = configured_bundle(settings.ontology)
        self._user_store = user_store if bundle.enables("user.extract.v1") else None

    async def _fetch_event_doc(self, event_id: str) -> dict[str, Any] | None:
        """Fetch the full event document from the event log."""
        documents = await self._event_log.get_documents([event_id])
        return documents[0]

    async def process_message(self, entry_id: str, data: dict[str, str]) -> None:
        """Process a stream entry: check for session_end and trigger extraction.

        Deliveries only carry ``event_id`` — we must fetch the full
        document to read ``event_type`` and ``session_id``.
        """
        event_id = data.get("event_id")
        if not event_id:
            return

        doc = await self._fetch_event_doc(event_id)
        if doc is None:
            log.warning("extraction_event_json_not_found", event_id=event_id)
            return

        event_type = doc.get("event_type", "")
        session_id = doc.get("session_id")
        agent_id = doc.get("agent_id", "unknown")

        # Track per-session turn counts for mid-session extraction
        if event_type and not event_type.startswith("system.") and session_id:
            self._session_turn_counts[session_id] = self._session_turn_counts.get(session_id, 0) + 1
            if self._session_turn_counts[session_id] % self._mid_session_interval == 0:
                log.info(
                    "mid_session_extraction_triggered",
                    session_id=session_id,
                    turn_count=self._session_turn_counts[session_id],
                )
                events, raw_docs = await self._collect_session_events(session_id)
                if events:
                    source_event_ids = [str(e.event_id) for e in events]
                    result = await self._llm_client.extract_from_session(
                        events=events,
                        session_id=session_id,
                        agent_id=agent_id,
                        event_payloads=raw_docs,
                    )
                    await self._write_extraction_results(
                        session_id,
                        agent_id,
                        result,
                        source_event_ids,
                        _turn_texts(events, raw_docs),
                        [event.occurred_at for event in events],
                    )
                return

        if event_type != "system.session_end":
            return

        if not session_id:
            log.warning(
                "session_end_missing_session_id",
                entry_id=entry_id,
            )
            return

        log.info(
            "extraction_triggered",
            entry_id=entry_id,
            session_id=session_id,
            agent_id=agent_id,
        )

        events, raw_docs = await self._collect_session_events(session_id)
        if not events:
            log.info(
                "extraction_no_events",
                session_id=session_id,
            )
            return

        source_event_ids = [str(e.event_id) for e in events]

        result = await self._llm_client.extract_from_session(
            events=events,
            session_id=session_id,
            agent_id=agent_id,
            event_payloads=raw_docs,
        )

        await self._write_extraction_results(
            session_id,
            agent_id,
            result,
            source_event_ids,
            _turn_texts(events, raw_docs),
            [event.occurred_at for event in events],
        )

        log.info(
            "extraction_completed",
            session_id=session_id,
            entities=len(result.get("entities", [])),
            preferences=len(result.get("preferences", [])),
            skills=len(result.get("skills", [])),
            interests=len(result.get("interests", [])),
        )

    async def _collect_session_events(
        self, session_id: str
    ) -> tuple[list[Event], list[dict[str, Any]]]:
        """Collect all events for a session from the event log.

        Returns (events, raw_docs) where raw_docs contain the full
        documents including payload content for LLM extraction.
        """
        events: list[Event] = []
        raw_docs: list[dict[str, Any]] = []

        # Read the session's own event ids (bounded to this session only)
        try:
            session_event_ids = await self._event_log.read_session_ids(session_id)
        except RuntimeFencedError:
            raise
        except Exception:
            log.warning(
                "session_stream_read_failed",
                session_id=session_id,
            )
            return events, raw_docs

        documents = await self._event_log.get_documents(session_event_ids)
        for event_id, doc in zip(session_event_ids, documents, strict=True):
            if doc is None:
                continue

            # Keep full doc for payload extraction
            raw_docs.append(dict(doc))

            try:
                event = Event.model_validate(doc, strict=False)
                events.append(event)
            except Exception:
                log.warning(
                    "event_parse_failed",
                    event_id=event_id,
                    session_id=session_id,
                )

        events.sort(key=lambda e: e.occurred_at)
        # Sort raw_docs to match event order by event_id
        event_id_order = {str(e.event_id): i for i, e in enumerate(events)}
        raw_docs.sort(key=lambda d: event_id_order.get(d.get("event_id", ""), 999999))

        log.debug(
            "session_events_collected",
            session_id=session_id,
            event_count=len(events),
        )
        return events, raw_docs

    async def _fetch_existing_entities(self) -> list[dict[str, Any]]:
        """Fetch existing Entity nodes for deduplication."""
        if self._graph_store is None:
            return []
        return await self._graph_store.get_entities(limit=1000)

    async def _write_extraction_results(
        self,
        session_id: str,
        agent_id: str,
        result: dict[str, Any],
        source_event_ids: list[str],
        turns: list[str],
        times: list[datetime],
    ) -> None:
        """Write extraction results, each linked to the events that support it.

        ``turns`` and ``times`` hold the text and time of each event in
        ``source_event_ids``.
        """
        us = self._user_store
        evidence = _Evidence(session_id, source_event_ids, turns, times, result)
        user_entity_id = f"user:{agent_id}"
        now = datetime.now(UTC).isoformat()

        # --- Write UserProfile from persona data ---
        persona_data = result.get("persona")
        if us is not None and isinstance(persona_data, dict) and any(persona_data.values()):
            profile_data = {
                "user_id": user_entity_id,
                "display_name": persona_data.get("name") or agent_id,
                "timezone": None,
                "language": None,
                "communication_style": persona_data.get("communication_style"),
                "technical_level": persona_data.get("tech_level"),
            }
            role = persona_data.get("role")
            if role and persona_data.get("name"):
                profile_data["display_name"] = f"{persona_data['name']} ({role})"
            await us.write_user_profile(profile_data=profile_data)
            log.info(
                "extraction_wrote_user_profile",
                session_id=session_id,
                user_entity_id=user_entity_id,
                persona_name=persona_data.get("name"),
                persona_role=persona_data.get("role"),
            )

        # --- Write extracted entities + REFERENCES edges ---
        existing_entities = await self._fetch_existing_entities()
        same_as_edges: list[tuple[str, str]] = []
        references: dict[tuple[str, str], Edge] = {}
        mention_counts: dict[str, int] = {
            e["entity_id"]: 1 for e in existing_entities if "entity_id" in e
        }

        for entity_data in result.get("entities", []):
            entity_name = entity_data.get("name", "")
            entity_type = entity_data.get("entity_type", "concept")
            if not entity_name:
                continue

            # Run entity resolution cascade: Tier 1 -> 2a -> 2b
            resolution = resolve_exact_match(entity_name, entity_type, existing_entities)
            if resolution is None:
                resolution = resolve_close_match(
                    entity_name, entity_type, existing_entities, threshold=0.9
                )
            if resolution is None:
                resolution, _semantic_matches = await self._resolve_semantic(
                    entity_name, entity_type
                )

            canonical_id = ""
            if resolution is not None:
                matched_id = resolution.canonical_entity_id
                if not isinstance(matched_id, str) or not matched_id.strip():
                    raise ValueError("Matched Entity has no valid storage identity")
                canonical_id = matched_id

            # The same name with another type already has this id: keep the stored entity
            if resolution is not None and (
                resolution.action == EntityResolutionAction.MERGE
                or canonical_id == f"entity:{entity_name}"
            ):
                entity_id = canonical_id
                mention_counts[entity_id] = mention_counts.get(entity_id, 0) + 1
                log.debug(
                    "entity_resolved_merge",
                    name=entity_name,
                    canonical=resolution.canonical_name,
                )
            elif resolution is not None and resolution.action in (
                EntityResolutionAction.SAME_AS,
                EntityResolutionAction.RELATED_TO,
            ):
                entity_id = f"entity:{entity_name}"
                embedding = await self._compute_entity_embedding(entity_name)
                await self._merge_entity_node(
                    entity_id=entity_id,
                    name=entity_name,
                    entity_type=entity_type,
                    now=now,
                    embedding=embedding,
                )
                await self._merge_resolution_edge(
                    source_id=entity_id,
                    target_id=canonical_id,
                    action=resolution.action,
                    confidence=resolution.confidence,
                    justification=resolution.justification,
                )
                if resolution.action == EntityResolutionAction.SAME_AS:
                    same_as_edges.append((entity_id, canonical_id))
                mention_counts[entity_id] = mention_counts.get(entity_id, 0) + 1
                mention_counts[canonical_id] = mention_counts.get(canonical_id, 0) + 1
                log.debug(
                    "entity_resolved_link",
                    name=entity_name,
                    action=resolution.action,
                    canonical=resolution.canonical_name,
                )
            else:
                entity_id = f"entity:{entity_name}"
                embedding = await self._compute_entity_embedding(entity_name)
                await self._merge_entity_node(
                    entity_id=entity_id,
                    name=entity_name,
                    entity_type=entity_type,
                    now=now,
                    embedding=embedding,
                )
                existing_entities.append(
                    {"entity_id": entity_id, "name": entity_name, "entity_type": entity_type}
                )
                mention_counts[entity_id] = mention_counts.get(entity_id, 0) + 1
                log.debug("entity_created", name=entity_name, entity_id=entity_id)

            for event_id in evidence.mentions(entity_data, entity_name):
                references[(event_id, entity_id)] = _reference(event_id, entity_id)

        # One batch for the session, before clusters move their links
        if references and self._graph_store is not None:
            await self._graph_store.create_edges_batch(list(references.values()))

        # --- Transitive closure: consolidate SAME_AS clusters ---
        if same_as_edges and self._graph_store is not None:
            clusters = compute_transitive_closure(same_as_edges, mention_counts)
            for canonical_id, members in clusters.items():
                if len(members) > 1:
                    await self._graph_store.consolidate_entity_cluster(
                        cluster_ids=members, canonical_id=canonical_id
                    )
            log.info(
                "transitive_closure_applied",
                session_id=session_id,
                edge_count=len(same_as_edges),
                cluster_count=len(clusters),
            )

        # --- Write preferences ---
        if us is not None:
            for pref_data in result.get("preferences", []):
                supporting, derivation = evidence.derivation(pref_data)
                await us.write_preference_with_edges(
                    user_entity_id=user_entity_id,
                    preference_data=pref_data,
                    source_event_ids=supporting,
                    derivation_info=derivation,
                )

            # --- Detect and resolve preference contradictions ---
            await self._resolve_preference_contradictions(
                user_entity_id=user_entity_id,
                new_preferences=result.get("preferences", []),
                session_id=session_id,
            )

        # --- Write skills ---
        if us is not None:
            for skill_data in result.get("skills", []):
                supporting, derivation = evidence.derivation(skill_data)
                await us.write_skill_with_edges(
                    user_entity_id=user_entity_id,
                    skill_data=skill_data,
                    source_event_ids=supporting,
                    derivation_info=derivation,
                )

        # --- Write interests ---
        if us is not None:
            interest_references: dict[tuple[str, str], Edge] = {}
            for interest_data in result.get("interests", []):
                await us.write_interest_edge(
                    user_entity_id=user_entity_id,
                    entity_name=interest_data.get("entity_name", ""),
                    entity_type=interest_data.get("entity_type", "concept"),
                    weight=interest_data.get("weight", 0.5),
                    source=interest_data.get("source", "inferred"),
                )
                interest_name = interest_data.get("entity_name", "")
                for event_id in evidence.mentions(interest_data, interest_name):
                    link = _reference(event_id, f"entity:{interest_name}")
                    interest_references[(link.source, link.target)] = link
            # An interest's target is an Entity, which events reference; the
            # ontology has no DERIVED_FROM link from an Entity
            if interest_references and self._graph_store is not None:
                await self._graph_store.create_edges_batch(list(interest_references.values()))

        log.info(
            "extraction_results_written",
            session_id=session_id,
            user_entity_id=user_entity_id,
        )

    async def _resolve_semantic(
        self,
        entity_name: str,
        entity_type: str,
    ) -> tuple[Any | None, list[dict[str, Any]]]:
        """Tier 2b: Embed entity name and search for semantic matches via Neo4j.

        Returns (resolution_result, raw_matches) where raw_matches can be
        used for logging / diagnostics.  Returns (None, []) if embedding
        service or graph store is not configured or no match exceeds the threshold.
        """
        if self._embedding_service is None or self._graph_store is None:
            return None, []

        embedding_settings = self._settings.embedding
        query_vec = await self._embedding_service.embed_text(entity_name)
        raw_matches = await self._graph_store.search_similar_entities(
            query_embedding=query_vec,
            top_k=embedding_settings.knn_k,
            threshold=embedding_settings.related_to_threshold,
        )

        if not raw_matches:
            return None, []

        candidates = [
            SemanticCandidate(
                name=m["name"],
                entity_type=m["entity_type"],
                entity_id=m["entity_id"],
                similarity=m["score"],
            )
            for m in raw_matches
        ]

        resolution = resolve_semantic_match(
            name=entity_name,
            entity_type=entity_type,
            candidates=candidates,
            same_as_threshold=embedding_settings.same_as_threshold,
            related_to_threshold=embedding_settings.related_to_threshold,
        )
        return resolution, raw_matches

    async def _compute_entity_embedding(
        self,
        entity_name: str,
    ) -> list[float]:
        """Compute embedding for an entity name. Returns empty list on failure."""
        if self._embedding_service is None:
            return []
        try:
            return await self._embedding_service.embed_text(entity_name)
        except Exception:
            log.warning("entity_embedding_failed", name=entity_name)
            return []

    async def _merge_entity_node(
        self,
        entity_id: str,
        name: str,
        entity_type: str,
        now: str,
        embedding: list[float] | None = None,
    ) -> None:
        """MERGE an Entity node via GraphStore protocol."""
        if self._graph_store is None:
            return
        await self._graph_store.merge_entity_node_raw(
            entity_id=entity_id,
            name=name,
            entity_type=entity_type,
            first_seen=now,
            last_seen=now,
            mention_count=1,
            embedding=embedding,
        )

    async def _merge_resolution_edge(
        self,
        source_id: str,
        target_id: str,
        action: EntityResolutionAction,
        confidence: float,
        justification: str,
    ) -> None:
        """MERGE a SAME_AS or RELATED_TO edge between entities."""
        if self._graph_store is None:
            return
        edge_type = "SAME_AS" if action == EntityResolutionAction.SAME_AS else "RELATED_TO"
        await self._graph_store.merge_typed_edge(
            source_id=source_id,
            target_id=target_id,
            edge_type=edge_type,
            props={
                "confidence": confidence,
                "justification": justification,
                "resolved_at": datetime.now(UTC).isoformat(),
            },
        )

    async def _resolve_preference_contradictions(
        self,
        user_entity_id: str,
        new_preferences: list[dict[str, Any]],
        session_id: str,
    ) -> None:
        """Check newly extracted preferences against existing ones for contradictions.

        Preferences on one topic with different polarity cannot all hold: the
        latest statement stays active and the others point to it.
        """
        us = self._user_store
        if us is None or not new_preferences:
            return

        # Read after the writes, so this session's preferences are included
        active = await us.get_user_preferences(user_entity_id)
        active.sort(key=lambda p: (str(p.get("last_confirmed_at", "")), str(p["preference_id"])))
        superseded: dict[str, dict[str, Any]] = {}
        for earlier, later in detect_preference_contradictions(active):
            superseded[earlier["preference_id"]] = later

        for preference_id, later in superseded.items():
            await us.set_preference_superseded(
                preference_id=preference_id, superseded_by=later["preference_id"]
            )
            log.info(
                "preference_contradiction_resolved",
                session_id=session_id,
                loser_id=preference_id,
                winner_id=later["preference_id"],
                category=later.get("category"),
            )
