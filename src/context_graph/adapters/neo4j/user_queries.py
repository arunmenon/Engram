"""User-specific Neo4j queries for personalization (ADR-0012).

Provides CRUD operations for user profile, preferences, skills,
behavioral patterns, and interests. All writes use MERGE for
idempotent upserts. Includes GDPR-compliant delete and export.

Source: ADR-0012
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

import structlog

from context_graph.domain.user_memory import (
    Observation,
    merged_preference,
    merged_skill_assessment,
    new_observations,
    preference_identity,
    skill_identity,
)

if TYPE_CHECKING:
    from neo4j import AsyncDriver

log = structlog.get_logger(__name__)

# ---------------------------------------------------------------------------
# Cypher Templates — Read
# ---------------------------------------------------------------------------

_GET_USER_PROFILE = """
MATCH (e:Entity {entity_id: $user_id})-[:HAS_PROFILE]->(p:UserProfile)
RETURN p
LIMIT 1
""".strip()

_GET_USER_PREFERENCES = """
MATCH (e:Entity {entity_id: $user_id})-[:HAS_PREFERENCE]->(p:Preference)
WHERE $active_only = false OR p.superseded_by IS NULL
RETURN p
ORDER BY p.last_confirmed_at DESC
""".strip()

_GET_USER_SKILLS = """
MATCH (e:Entity {entity_id: $user_id})-[:HAS_SKILL]->(s:Skill)
RETURN s
ORDER BY s.name
""".strip()

_GET_USER_PATTERNS = """
MATCH (e:Entity {entity_id: $user_id})-[:EXHIBITS_PATTERN]->(b:BehavioralPattern)
RETURN b
ORDER BY b.last_confirmed_at DESC
""".strip()

_GET_USER_INTERESTS = """
MATCH (e:Entity {entity_id: $user_id})-[r:INTERESTED_IN]->(target:Entity)
RETURN target.entity_id AS entity_id,
       target.name AS name,
       target.entity_type AS entity_type,
       r.weight AS weight,
       r.source AS source
ORDER BY r.weight DESC
""".strip()

# ---------------------------------------------------------------------------
# Cypher Templates — Write
# ---------------------------------------------------------------------------

_MERGE_USER_PROFILE = """
MERGE (e:Entity {entity_id: $user_id})
ON CREATE SET e.name = $display_name,
              e.entity_type = 'user',
              e.first_seen = $now,
              e.last_seen = $now,
              e.mention_count = 1
ON MATCH SET e.last_seen = $now
WITH e
MERGE (e)-[:HAS_PROFILE]->(p:UserProfile {profile_id: $profile_id})
SET p.user_id = $user_id,
    p.display_name = $display_name,
    p.timezone = $timezone,
    p.language = $language,
    p.communication_style = $communication_style,
    p.technical_level = $technical_level,
    p.created_at = coalesce(p.created_at, $now),
    p.updated_at = $now
""".strip()

_MERGE_PREFERENCE = """
MERGE (p:Preference {preference_id: $source_id})
SET p += $props
""".strip()

# What is stored for one memory, and which of its source events exist and are linked
_MEMORY_STATE = """
OPTIONAL MATCH (m:%(label)s {%(id_field)s: $source_id})
OPTIONAL MATCH (:Entity {entity_id: $user_entity_id})-[held:HAS_SKILL]->(m)
WITH m, held
OPTIONAL MATCH (e:Event) WHERE e.event_id IN $event_ids
RETURN properties(m) AS memory, properties(held) AS held,
       collect(e.event_id) AS present,
       collect(CASE WHEN m IS NOT NULL AND EXISTS { (m)-[:DERIVED_FROM]->(e) }
                    THEN e.event_id END) AS linked
""".strip()

_MERGE_HAS_PREFERENCE_EDGE = """
MATCH (e:Entity {entity_id: $user_entity_id})
MATCH (p:Preference {preference_id: $preference_id})
MERGE (e)-[:HAS_PREFERENCE]->(p)
""".strip()

_MERGE_PREFERENCE_ABOUT = """
MATCH (p:Preference {preference_id: $preference_id})
MERGE (target:Entity {entity_id: $target_entity_id})
ON CREATE SET target.name = $target_name,
              target.entity_type = $target_type,
              target.first_seen = $now,
              target.last_seen = $now,
              target.mention_count = 1
ON MATCH SET target.last_seen = $now
MERGE (p)-[:ABOUT]->(target)
""".strip()

# Allowlist: maps source type name -> (label, id_field) for DERIVED_FROM edges.
# Only these types are permitted — any other value raises ValueError.
_DERIVED_FROM_SOURCE_TYPES: dict[str, tuple[str, str]] = {
    "preference_id": ("Preference", "preference_id"),
    "skill_id": ("Skill", "skill_id"),
    "pattern_id": ("BehavioralPattern", "pattern_id"),
    "workflow_id": ("Workflow", "workflow_id"),
}


def _build_derived_from_query(source_id_field: str) -> str:
    """Build a safe DERIVED_FROM Cypher query for the given source type.

    Validates source_id_field against a static allowlist to prevent
    Cypher injection. Raises ValueError for unknown fields.
    """
    if source_id_field not in _DERIVED_FROM_SOURCE_TYPES:
        msg = (
            f"Unknown source_id_field: {source_id_field!r}. "
            f"Allowed: {sorted(_DERIVED_FROM_SOURCE_TYPES)}"
        )
        raise ValueError(msg)

    label, id_field = _DERIVED_FROM_SOURCE_TYPES[source_id_field]
    return f"""
MATCH (source:{label} {{{id_field}: $source_id}})
MATCH (e:Event {{event_id: $event_id}})
MERGE (source)-[r:DERIVED_FROM]->(e)
SET r.method = $method,
    r.session_id = $session_id,
    r.extracted_at = $now,
    r.model_id = $model_id,
    r.prompt_version = $prompt_version,
    r.evidence_quote = $evidence_quote,
    r.source_turn_index = $source_turn_index
""".strip()


_MERGE_SKILL = """
MERGE (s:Skill {skill_id: $skill_id})
SET s.name = $name,
    s.category = $category,
    s.description = $description,
    s.created_at = coalesce(s.created_at, $now)
""".strip()

_MERGE_HAS_SKILL_EDGE = """
MATCH (e:Entity {entity_id: $user_entity_id})
MATCH (s:Skill {skill_id: $skill_id})
MERGE (e)-[r:HAS_SKILL]->(s)
SET r += $props
""".strip()

_MERGE_INTERESTED_IN = """
MATCH (e:Entity {entity_id: $user_entity_id})
MERGE (target:Entity {entity_id: $target_entity_id})
ON CREATE SET target.name = $target_name,
              target.entity_type = $target_type,
              target.first_seen = $now,
              target.last_seen = $now,
              target.mention_count = 1
ON MATCH SET target.last_seen = $now
MERGE (e)-[r:INTERESTED_IN]->(target)
SET r.weight = $weight,
    r.source = $source,
    r.updated_at = $now
""".strip()

# ---------------------------------------------------------------------------
# Cypher Templates — GDPR
# ---------------------------------------------------------------------------

_DELETE_USER_DATA = """
MATCH (e:Entity {entity_id: $user_id})
OPTIONAL MATCH (e)-[:HAS_PROFILE]->(p:UserProfile)
DETACH DELETE p
WITH DISTINCT e
OPTIONAL MATCH (e)-[:HAS_PREFERENCE]->(pref:Preference)
DETACH DELETE pref
WITH DISTINCT e
OPTIONAL MATCH (e)-[:EXHIBITS_PATTERN]->(bp:BehavioralPattern)
DETACH DELETE bp
WITH DISTINCT e
OPTIONAL MATCH (e)-[:HAS_SKILL]->(own:Skill)
WHERE NOT EXISTS { MATCH (own)<-[:HAS_SKILL]-(other:Entity) WHERE other <> e }
DETACH DELETE own
WITH DISTINCT e
OPTIONAL MATCH (e)-[r_skill:HAS_SKILL]->(:Skill)
DELETE r_skill
WITH DISTINCT e
OPTIONAL MATCH (e)-[r_interest:INTERESTED_IN]->(:Entity)
DELETE r_interest
WITH DISTINCT e
OPTIONAL MATCH (e)-[r_same:SAME_AS]-(:Entity)
DELETE r_same
WITH DISTINCT e
SET e.name = 'REDACTED',
    e.entity_type = 'user'
RETURN count(e) AS affected
""".strip()

_EXPORT_USER_PROFILE = """
MATCH (e:Entity {entity_id: $user_id})-[:HAS_PROFILE]->(p:UserProfile)
RETURN properties(p) AS profile
LIMIT 1
""".strip()

_EXPORT_USER_PREFERENCES = """
MATCH (e:Entity {entity_id: $user_id})-[:HAS_PREFERENCE]->(p:Preference)
RETURN properties(p) AS preference
""".strip()

_EXPORT_USER_SKILLS = """
MATCH (e:Entity {entity_id: $user_id})-[:HAS_SKILL]->(s:Skill)
RETURN properties(s) AS skill
""".strip()

_EXPORT_USER_PATTERNS = """
MATCH (e:Entity {entity_id: $user_id})-[:EXHIBITS_PATTERN]->(b:BehavioralPattern)
RETURN properties(b) AS pattern
""".strip()

_EXPORT_USER_INTERESTS = """
MATCH (e:Entity {entity_id: $user_id})-[r:INTERESTED_IN]->(target:Entity)
RETURN target.entity_id AS entity_id,
       target.name AS name,
       target.entity_type AS entity_type,
       r.weight AS weight,
       r.source AS source
""".strip()

_EXPORT_USER_DERIVED_FROM = """
MATCH (e:Entity {entity_id: $user_id})-[:HAS_PREFERENCE]->(p:Preference)
MATCH (p)-[r:DERIVED_FROM]->(evt:Event)
RETURN p.preference_id AS source_id,
       'Preference' AS source_type,
       evt.event_id AS event_id,
       r.method AS method,
       r.session_id AS session_id,
       r.extracted_at AS extracted_at
UNION ALL
MATCH (e:Entity {entity_id: $user_id})-[:HAS_SKILL]->(s:Skill)
MATCH (s)-[r:DERIVED_FROM]->(evt:Event)
RETURN s.skill_id AS source_id,
       'Skill' AS source_type,
       evt.event_id AS event_id,
       r.method AS method,
       r.session_id AS session_id,
       r.extracted_at AS extracted_at
""".strip()


# ---------------------------------------------------------------------------
# Read Functions
# ---------------------------------------------------------------------------


async def get_user_profile(
    driver: AsyncDriver,
    database: str,
    user_id: str,
) -> dict[str, Any] | None:
    """Fetch a user's profile node. Returns None if not found."""
    async with driver.session(database=database) as session:
        result = await session.run(_GET_USER_PROFILE, {"user_id": user_id})
        record = await result.single()

    if record is None:
        return None
    return dict(record["p"])


async def get_user_preferences(
    driver: AsyncDriver,
    database: str,
    user_id: str,
    active_only: bool = True,
) -> list[dict[str, Any]]:
    """Fetch a user's preferences. When active_only=True, excludes superseded."""
    async with driver.session(database=database) as session:
        result = await session.run(
            _GET_USER_PREFERENCES,
            {"user_id": user_id, "active_only": active_only},
        )
        records = [record async for record in result]

    return [dict(record["p"]) for record in records]


async def get_user_skills(
    driver: AsyncDriver,
    database: str,
    user_id: str,
) -> list[dict[str, Any]]:
    """Fetch a user's skills."""
    async with driver.session(database=database) as session:
        result = await session.run(_GET_USER_SKILLS, {"user_id": user_id})
        records = [record async for record in result]

    return [dict(record["s"]) for record in records]


async def get_user_patterns(
    driver: AsyncDriver,
    database: str,
    user_id: str,
) -> list[dict[str, Any]]:
    """Fetch a user's behavioral patterns."""
    async with driver.session(database=database) as session:
        result = await session.run(_GET_USER_PATTERNS, {"user_id": user_id})
        records = [record async for record in result]

    return [dict(record["b"]) for record in records]


async def get_user_interests(
    driver: AsyncDriver,
    database: str,
    user_id: str,
) -> list[dict[str, Any]]:
    """Fetch a user's interests (INTERESTED_IN edges to entities)."""
    async with driver.session(database=database) as session:
        result = await session.run(_GET_USER_INTERESTS, {"user_id": user_id})
        records = [record async for record in result]

    return [
        {
            "entity_id": record["entity_id"],
            "name": record["name"],
            "entity_type": record["entity_type"],
            "weight": record["weight"],
            "source": record["source"],
        }
        for record in records
    ]


# ---------------------------------------------------------------------------
# Write Functions
# ---------------------------------------------------------------------------


async def write_user_profile(
    driver: AsyncDriver,
    database: str,
    profile_data: dict[str, Any],
) -> None:
    """Create or update a user profile with HAS_PROFILE edge."""
    now = datetime.now(UTC).isoformat()
    user_id = profile_data.get("user_id", "")
    profile_id = profile_data.get("profile_id", f"profile:{user_id}")

    params = {
        "user_id": user_id,
        "profile_id": profile_id,
        "display_name": profile_data.get("display_name"),
        "timezone": profile_data.get("timezone"),
        "language": profile_data.get("language"),
        "communication_style": profile_data.get("communication_style"),
        "technical_level": profile_data.get("technical_level"),
        "now": now,
    }

    async with driver.session(database=database) as session:

        async def _write(tx: Any) -> None:
            await tx.run(_MERGE_USER_PROFILE, params)

        await session.execute_write(_write)

    log.info("wrote_user_profile", user_id=user_id, profile_id=profile_id)


async def _observe(
    tx: Any,
    source_id_field: str,
    source_id: str,
    user_entity_id: str,
    source_event_ids: list[str],
    derivation_info: dict[str, Any],
    now: str,
) -> tuple[dict[str, Any], dict[str, Any], Observation]:
    """The stored memory, its HAS_SKILL properties, and what this write adds."""
    label, id_field = _DERIVED_FROM_SOURCE_TYPES[source_id_field]
    result = await tx.run(
        _MEMORY_STATE % {"label": label, "id_field": id_field},
        {
            "source_id": source_id,
            "user_entity_id": user_entity_id,
            "event_ids": source_event_ids,
        },
    )
    state = await result.single()
    added = new_observations(
        source_event_ids,
        linked=set(state["linked"]),
        present=set(state["present"]),
        derivation=derivation_info,
    )
    seen = Observation(at=derivation_info.get("observed_at") or now, now=now, added=added)
    return state["memory"] or {}, state["held"] or {}, seen


async def write_preference_with_edges(
    driver: AsyncDriver,
    database: str,
    user_entity_id: str,
    preference_data: dict[str, Any],
    source_event_ids: list[str],
    derivation_info: dict[str, Any],
) -> None:
    """Write a Preference node with HAS_PREFERENCE, ABOUT, and DERIVED_FROM edges."""
    now = datetime.now(UTC).isoformat()
    preference_id = preference_data.get("preference_id") or preference_identity(
        user_entity_id, preference_data
    )

    has_pref_params = {
        "user_entity_id": user_entity_id,
        "preference_id": preference_id,
    }

    async with driver.session(database=database) as session:

        async def _write(tx: Any) -> None:
            # Ensure user entity exists
            await tx.run(
                "MERGE (e:Entity {entity_id: $user_entity_id}) "
                "ON CREATE SET e.entity_type = 'user', "
                "e.name = $user_entity_id, "
                "e.first_seen = $now, "
                "e.last_seen = $now, "
                "e.mention_count = 1",
                {
                    "user_entity_id": user_entity_id,
                    "now": now,
                },
            )
            # Create preference node
            stored, _held, seen = await _observe(
                tx,
                "preference_id",
                preference_id,
                user_entity_id,
                source_event_ids,
                derivation_info,
                now,
            )
            props = merged_preference(
                stored, preference_data, observed_at=seen.at, added=seen.added
            )
            await tx.run(_MERGE_PREFERENCE, {"source_id": preference_id, "props": props})
            # Create HAS_PREFERENCE edge
            await tx.run(_MERGE_HAS_PREFERENCE_EDGE, has_pref_params)

            # Create ABOUT edge if about_entity is specified
            about_entity = preference_data.get("about_entity")
            if about_entity:
                target_entity_id = f"entity:{about_entity}"
                await tx.run(
                    _MERGE_PREFERENCE_ABOUT,
                    {
                        "preference_id": preference_id,
                        "target_entity_id": target_entity_id,
                        "target_name": about_entity,
                        "target_type": "concept",
                        "now": now,
                    },
                )

            # Create DERIVED_FROM edges to source events
            for event_id in source_event_ids:
                query = _build_derived_from_query("preference_id")
                await tx.run(
                    query,
                    {
                        "source_id": preference_id,
                        "event_id": event_id,
                        "method": derivation_info.get("method", "llm_extraction"),
                        "session_id": derivation_info.get("session_id", ""),
                        "now": now,
                        "model_id": derivation_info.get("model_id"),
                        "prompt_version": derivation_info.get("prompt_version"),
                        "evidence_quote": derivation_info.get("evidence_quote"),
                        "source_turn_index": (derivation_info.get("turn_index_by_event") or {}).get(
                            event_id, derivation_info.get("source_turn_index")
                        ),
                    },
                )

        await session.execute_write(_write)

    log.info(
        "wrote_preference",
        preference_id=preference_id,
        user_entity_id=user_entity_id,
        source_events=len(source_event_ids),
    )


async def write_skill_with_edges(
    driver: AsyncDriver,
    database: str,
    user_entity_id: str,
    skill_data: dict[str, Any],
    source_event_ids: list[str],
    derivation_info: dict[str, Any],
) -> None:
    """Write a Skill node with HAS_SKILL and DERIVED_FROM edges."""
    now = datetime.now(UTC).isoformat()
    skill_id = skill_data.get("skill_id") or skill_identity(user_entity_id, skill_data)

    skill_params = {
        "skill_id": skill_id,
        "name": skill_data.get("name", ""),
        "category": skill_data.get("category", "domain_knowledge"),
        "description": skill_data.get("description"),
        "now": now,
    }

    async with driver.session(database=database) as session:

        async def _write(tx: Any) -> None:
            # Ensure user entity exists
            await tx.run(
                "MERGE (e:Entity {entity_id: $user_entity_id}) "
                "ON CREATE SET e.entity_type = 'user', "
                "e.name = $user_entity_id, "
                "e.first_seen = $now, "
                "e.last_seen = $now, "
                "e.mention_count = 1",
                {
                    "user_entity_id": user_entity_id,
                    "now": now,
                },
            )
            # Create skill node
            _stored, held, seen = await _observe(
                tx,
                "skill_id",
                skill_id,
                user_entity_id,
                source_event_ids,
                derivation_info,
                now,
            )
            await tx.run(_MERGE_SKILL, skill_params)
            # Create HAS_SKILL edge
            assessment = merged_skill_assessment(
                held, skill_data, observed_at=seen.at, now=now, added=seen.added
            )
            await tx.run(
                _MERGE_HAS_SKILL_EDGE,
                {"user_entity_id": user_entity_id, "skill_id": skill_id, "props": assessment},
            )

            # Create DERIVED_FROM edges to source events
            for event_id in source_event_ids:
                query = _build_derived_from_query("skill_id")
                await tx.run(
                    query,
                    {
                        "source_id": skill_id,
                        "event_id": event_id,
                        "method": derivation_info.get("method", "llm_extraction"),
                        "session_id": derivation_info.get("session_id", ""),
                        "now": now,
                        "model_id": derivation_info.get("model_id"),
                        "prompt_version": derivation_info.get("prompt_version"),
                        "evidence_quote": derivation_info.get("evidence_quote"),
                        "source_turn_index": (derivation_info.get("turn_index_by_event") or {}).get(
                            event_id, derivation_info.get("source_turn_index")
                        ),
                    },
                )

        await session.execute_write(_write)

    log.info(
        "wrote_skill",
        skill_id=skill_id,
        user_entity_id=user_entity_id,
        source_events=len(source_event_ids),
    )


async def write_interest_edge(
    driver: AsyncDriver,
    database: str,
    user_entity_id: str,
    entity_name: str,
    entity_type: str,
    weight: float,
    source: str,
) -> None:
    """Create an INTERESTED_IN edge from user to a target entity."""
    now = datetime.now(UTC).isoformat()
    target_entity_id = f"entity:{entity_name}"

    params = {
        "user_entity_id": user_entity_id,
        "target_entity_id": target_entity_id,
        "target_name": entity_name,
        "target_type": entity_type,
        "weight": weight,
        "source": source,
        "now": now,
    }

    async with driver.session(database=database) as session:

        async def _write(tx: Any) -> None:
            # Ensure user entity exists
            await tx.run(
                "MERGE (e:Entity {entity_id: $user_entity_id}) "
                "ON CREATE SET e.entity_type = 'user', "
                "e.name = $user_entity_id, "
                "e.first_seen = $now, "
                "e.last_seen = $now, "
                "e.mention_count = 1",
                {
                    "user_entity_id": user_entity_id,
                    "now": now,
                },
            )
            await tx.run(_MERGE_INTERESTED_IN, params)

        await session.execute_write(_write)

    log.info(
        "wrote_interest",
        user_entity_id=user_entity_id,
        target=entity_name,
        weight=weight,
    )


async def write_derived_from_edge(
    driver: AsyncDriver,
    database: str,
    source_node_id: str,
    source_id_field: str,
    event_id: str,
    method: str,
    session_id: str,
) -> None:
    """Write a single DERIVED_FROM edge from a source node to an event."""
    now = datetime.now(UTC).isoformat()
    query = _build_derived_from_query(source_id_field)

    async with driver.session(database=database) as session:

        async def _write(tx: Any) -> None:
            await tx.run(
                query,
                {
                    "source_id": source_node_id,
                    "event_id": event_id,
                    "method": method,
                    "session_id": session_id,
                    "now": now,
                    "model_id": None,
                    "prompt_version": None,
                    "evidence_quote": None,
                    "source_turn_index": None,
                },
            )

        await session.execute_write(_write)


# ---------------------------------------------------------------------------
# GDPR Functions
# ---------------------------------------------------------------------------


async def delete_user_data(
    driver: AsyncDriver,
    database: str,
    user_id: str,
) -> int:
    """GDPR cascade delete: remove all user-specific nodes and anonymize Entity.

    Deletes UserProfile, Preference, BehavioralPattern nodes and their edges,
    and Skill nodes no other user has (their evidence links quote the user).
    Removes HAS_SKILL and INTERESTED_IN edges. Anonymizes the Entity node
    (sets name to 'REDACTED').

    Returns the number of affected entities (0 or 1).
    """
    async with driver.session(database=database) as session:

        async def _delete(tx: Any) -> int:
            result = await tx.run(_DELETE_USER_DATA, {"user_id": user_id})
            record = await result.single()
            return record["affected"] if record else 0

        affected: int = await session.execute_write(_delete)

    log.info("gdpr_delete_user_data", user_id=user_id, affected=affected)
    return affected


async def export_user_data(
    driver: AsyncDriver,
    database: str,
    user_id: str,
) -> dict[str, Any]:
    """GDPR export: return all data associated with a user.

    Returns a dict with keys: profile, preferences, skills, patterns, interests.
    """
    export: dict[str, Any] = {
        "user_id": user_id,
        "profile": None,
        "preferences": [],
        "skills": [],
        "patterns": [],
        "interests": [],
        "provenance_chains": [],
    }

    async with driver.session(database=database) as session:
        # Profile
        profile_result = await session.run(_EXPORT_USER_PROFILE, {"user_id": user_id})
        profile_record = await profile_result.single()
        if profile_record:
            export["profile"] = dict(profile_record["profile"])

        # Preferences
        pref_result = await session.run(_EXPORT_USER_PREFERENCES, {"user_id": user_id})
        pref_records = [record async for record in pref_result]
        export["preferences"] = [dict(r["preference"]) for r in pref_records]

        # Skills
        skill_result = await session.run(_EXPORT_USER_SKILLS, {"user_id": user_id})
        skill_records = [record async for record in skill_result]
        export["skills"] = [dict(r["skill"]) for r in skill_records]

        # Patterns
        pattern_result = await session.run(_EXPORT_USER_PATTERNS, {"user_id": user_id})
        pattern_records = [record async for record in pattern_result]
        export["patterns"] = [dict(r["pattern"]) for r in pattern_records]

        # Interests
        interest_result = await session.run(_EXPORT_USER_INTERESTS, {"user_id": user_id})
        interest_records = [record async for record in interest_result]
        export["interests"] = [
            {
                "entity_id": r["entity_id"],
                "name": r["name"],
                "entity_type": r["entity_type"],
                "weight": r["weight"],
                "source": r["source"],
            }
            for r in interest_records
        ]

        # Provenance chains (DERIVED_FROM)
        derived_result = await session.run(_EXPORT_USER_DERIVED_FROM, {"user_id": user_id})
        derived_records = [record async for record in derived_result]
        export["provenance_chains"] = [
            {
                "source_id": r["source_id"],
                "source_type": r["source_type"],
                "event_id": r["event_id"],
                "method": r["method"],
                "session_id": r["session_id"],
                "extracted_at": r["extracted_at"],
            }
            for r in derived_records
        ]

    log.info(
        "gdpr_export_user_data",
        user_id=user_id,
        preferences=len(export["preferences"]),
        skills=len(export["skills"]),
        patterns=len(export["patterns"]),
        interests=len(export["interests"]),
        provenance_chains=len(export["provenance_chains"]),
    )
    return export


# ---------------------------------------------------------------------------
# Preference Contradiction Resolution
# ---------------------------------------------------------------------------

_SET_PREFERENCE_SUPERSEDED = """
MATCH (p:Preference {preference_id: $preference_id})
SET p.superseded_by = $superseded_by
""".strip()


async def set_preference_superseded(
    driver: AsyncDriver,
    database: str,
    preference_id: str,
    superseded_by: str,
) -> None:
    """Mark a preference as superseded by another preference."""
    async with driver.session(database=database) as session:
        await session.execute_write(
            lambda tx: tx.run(
                _SET_PREFERENCE_SUPERSEDED,
                {
                    "preference_id": preference_id,
                    "superseded_by": superseded_by,
                },
            )
        )
    log.info(
        "preference_superseded",
        preference_id=preference_id,
        superseded_by=superseded_by,
    )
