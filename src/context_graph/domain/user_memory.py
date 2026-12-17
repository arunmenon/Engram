"""Identity and merging of user preferences and skills.

The same preference stated again must update one record, whichever session it
comes from, so its id is derived from what it says and not generated. Events
carry no user field, so the owner of a memory is the agent (ADR-0012): one
agent is treated as one user.

Pure Python, no framework or storage imports.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from datetime import datetime
from typing import Any


@dataclass(frozen=True)
class Observation:
    """One write of a memory: when it was stated, when it is written, what is new."""

    at: str
    now: str
    added: int


def normalized(text: Any) -> str:
    """Wording that differs only in case, spaces, hyphens or underscores is equal."""
    return re.sub(r"[\s_-]+", " ", str(text or "")).strip().casefold()


def _identity(prefix: str, parts: list[str]) -> str:
    digest = hashlib.sha256(json.dumps(parts).encode()).hexdigest()
    return f"{prefix}:{digest[:32]}"


def _topic_fields(preference: dict[str, Any]) -> list[str]:
    return [
        normalized(preference.get("category") or "domain"),
        normalized(preference.get("key")),
        normalized(preference.get("context")),
        normalized(preference.get("scope") or "global"),
        str(preference.get("scope_id") or ""),
    ]


def preference_identity(owner: str, preference: dict[str, Any]) -> str:
    """``pref:<topic>:<polarity>``: opposite statements on a topic share the middle part."""
    key, about = normalized(preference.get("key")), normalized(preference.get("about_entity"))
    # "likes vim" may come with or without the entity "vim": same topic either way
    topic = _identity("pref", [owner, *_topic_fields(preference), "" if about == key else about])
    return f"{topic}:{normalized(preference.get('polarity') or 'neutral')}"


def preference_topic(preference: dict[str, Any]) -> tuple[str, ...]:
    """Preferences that conflict when their polarity differs have equal topics.

    The id carries the topic. Records with any other id use their fields.
    """
    match = re.fullmatch(r"(pref:[0-9a-f]{32}):\w+", str(preference.get("preference_id") or ""))
    return (match[1],) if match else tuple(_topic_fields(preference))


def skill_identity(owner: str, skill: dict[str, Any]) -> str:
    return _identity(
        "skill",
        [
            owner,
            normalized(skill.get("category") or "domain_knowledge"),
            normalized(skill.get("name")),
        ],
    )


def new_observations(
    source_event_ids: list[str], linked: set[str], present: set[str], derivation: dict[str, Any]
) -> int:
    """How many new observations these source events add.

    Each event not linked before counts once, so a retry or a second extraction
    of the session adds nothing. An item whose quote was found in no single
    event is linked to its whole session, which counts as one observation.
    A write without source events is one direct observation.
    """
    if not source_event_ids:
        return 1
    added = len((set(source_event_ids) & present) - linked)
    if derivation.get("turn_index_by_event") == {}:
        return 0 if set(source_event_ids) & linked else min(1, added)
    return added


def _time(value: Any) -> datetime:
    return value if isinstance(value, datetime) else datetime.fromisoformat(str(value))


def merged_preference(
    stored: dict[str, Any], preference: dict[str, Any], *, observed_at: str, added: int
) -> dict[str, Any]:
    """Properties to write when ``preference`` is observed again, or first seen.

    An older statement, for example from a session processed again, adds its
    evidence but does not replace newer details. A statement newer than the
    last one makes a superseded preference active again; the conflict check
    then decides which one holds.
    """
    updates: dict[str, Any] = {
        "observation_count": max(1, int(stored.get("observation_count") or 0) + added)
    }
    first, last = stored.get("first_observed_at"), stored.get("last_confirmed_at")
    if first is None or _time(observed_at) < _time(first):
        updates["first_observed_at"] = observed_at
    if last is None or _time(observed_at) >= _time(last):
        updates |= {
            "category": preference.get("category", "domain"),
            "key": preference.get("key", ""),
            "polarity": preference.get("polarity", "neutral"),
            "strength": preference.get("strength", 0.5),
            "confidence": preference.get("confidence", 0.5),
            "source": preference.get("source", "inferred"),
            "context": preference.get("context"),
            "scope": preference.get("scope") or "global",
            "scope_id": preference.get("scope_id"),
            "last_confirmed_at": observed_at,
        }
        if last is None or _time(observed_at) > _time(last):
            updates["superseded_by"] = None
    if preference.get("superseded_by"):
        updates["superseded_by"] = preference["superseded_by"]
    return updates


def merged_skill_assessment(
    stored: dict[str, Any], skill: dict[str, Any], *, observed_at: str, now: str, added: int
) -> dict[str, Any]:
    """Properties of the HAS_SKILL link after this observation."""
    updates: dict[str, Any] = {
        "assessment_count": max(1, int(stored.get("assessment_count") or 0) + added),
        "updated_at": now,
    }
    last = stored.get("last_assessed_at")
    if last is None or _time(observed_at) >= _time(last):
        updates |= {
            "proficiency": skill.get("proficiency", 0.5),
            "confidence": skill.get("confidence", 0.5),
            "source": skill.get("source", "inferred"),
            "last_assessed_at": observed_at,
        }
    return updates
