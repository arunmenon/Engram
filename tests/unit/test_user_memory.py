"""One record per preference or skill, across sessions, retries and changes of mind (#213)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from context_graph.adapters.memory.graph import MemoryGraphStore
from context_graph.adapters.memory.log import MemoryEventLog
from context_graph.adapters.memory.subscription import MemorySubscription
from context_graph.domain.models import Event
from context_graph.domain.projection import event_to_node
from context_graph.domain.user_memory import new_observations, preference_identity, skill_identity
from context_graph.settings import OntologySettings, Settings
from context_graph.worker.extraction import ExtractionConsumer

USER = "user:alice"
START = datetime(2026, 12, 1, tzinfo=UTC)
BASE = {"category": "environment", "key": "editor_theme", "polarity": "positive"}


@pytest.mark.parametrize(
    "change", [{"key": "Editor Theme"}, {"key": "editor-theme"}, {"context": ""}, {"strength": 0.1}]
)
def test_same_statement_has_one_id(change: dict[str, Any]) -> None:
    assert preference_identity(USER, {**BASE, **change}) == preference_identity(USER, BASE)


@pytest.mark.parametrize(
    "change",
    [{"polarity": "negative"}, {"context": "at work"}, {"key": "font"}, {"about_entity": "vim"}],
)
def test_different_statements_have_different_ids(change: dict[str, Any]) -> None:
    assert preference_identity(USER, {**BASE, **change}) != preference_identity(USER, BASE)


def test_ids_belong_to_one_owner() -> None:
    assert preference_identity(USER, BASE) != preference_identity("user:bob", BASE)
    skill = {"name": "Python", "category": "programming_language"}
    assert skill_identity(USER, skill) == skill_identity(USER, {**skill, "name": "python"})
    assert skill_identity(USER, skill) != skill_identity("user:bob", skill)


def test_only_new_evidence_counts() -> None:
    assert new_observations(["a", "b"], {"a"}, {"a", "b"}, {}) == 1
    assert new_observations(["a"], {"a"}, {"a"}, {}) == 0
    assert new_observations([], set(), set(), {}) == 1
    whole_session: dict[str, Any] = {"turn_index_by_event": {}}
    assert new_observations(["a", "b"], set(), {"a", "b"}, whole_session) == 1
    assert new_observations(["a", "b"], {"a"}, {"a", "b"}, whole_session) == 0


def said(text: str, polarity: str = "positive", context: str | None = None) -> dict[str, Any]:
    return {
        **BASE,
        "polarity": polarity,
        "context": context,
        "strength": 0.8,
        "confidence": 0.9,
        "source": "explicit",
        "source_quote": text,
    }


class Sessions:
    """Runs sessions through the real worker; each has one message and its extraction."""

    async def open(self) -> Sessions:
        self.graph, self.ledger = MemoryGraphStore(), MemoryEventLog()
        subscription = MemorySubscription(self.ledger.stream, "extraction", "memory-test")
        await subscription.ensure_group()
        self.answer: dict[str, Any] = {}
        self.worker = ExtractionConsumer(
            subscription,
            self.ledger,
            self,  # type: ignore[arg-type]
            Settings(ontology=OntologySettings(builtin_packs=["user"])),
            graph_store=self.graph,
            user_store=self.graph,
        )
        return self

    async def extract_from_session(self, **_kwargs: Any) -> dict[str, Any]:
        return self.answer

    async def run(self, day: int, *preferences: dict[str, Any], skill: str = "") -> tuple[str, str]:
        text = ". ".join([p["source_quote"] for p in preferences] + ([skill] if skill else []))
        for index, kind in enumerate(("observation.input", "system.session_end")):
            event = Event.model_validate(
                {
                    "event_id": f"00000000-0000-0000-0000-{day:06d}{index:06d}",
                    "event_type": kind,
                    "occurred_at": START + timedelta(days=day, seconds=index),
                    "session_id": f"day-{day}",
                    "agent_id": "alice",
                    "trace_id": "t",
                    "payload_ref": f"p:{day}:{index}",
                },
                strict=False,
            )
            position = await self.ledger.append(event, {} if index else {"content": text})
            node = event_to_node(event.model_copy(update={"global_position": position}))
            await self.graph.merge_event_node(node)
        delivery = (position, str(event.event_id))
        self.answers = getattr(self, "answers", {})
        self.answers[delivery] = {
            "preferences": list(preferences),
            "skills": [
                {
                    "name": skill,
                    "category": "programming_language",
                    "proficiency": 0.7,
                    "confidence": 0.9,
                    "source": "declared",
                    "source_quote": skill,
                }
            ]
            if skill
            else [],
        }
        await self.process(delivery)
        return delivery

    async def process(self, delivery: tuple[str, str]) -> None:
        self.answer = self.answers[delivery]
        await self.worker.process_message(delivery[0], {"event_id": delivery[1]})

    async def active(self) -> list[tuple[str, str | None, int]]:
        rows = await self.graph.get_user_preferences(USER)
        return sorted((r["polarity"], r.get("context"), r["observation_count"]) for r in rows)


async def test_preference_stated_in_three_sessions_is_one_record_seen_three_times() -> None:
    sessions = await Sessions().open()
    for day in range(3):
        await sessions.run(day, said("I prefer dark mode"), skill="Python")
    assert await sessions.active() == [("positive", None, 3)]
    (preference,) = await sessions.graph.get_user_preferences(USER)
    assert preference["first_observed_at"].startswith("2026-12-01")
    assert preference["last_confirmed_at"].startswith("2026-12-03")
    assert len(await sessions.graph.get_user_skills(USER)) == 1
    (held,) = [props for key, props in sessions.graph.edges.items() if key[1] == "HAS_SKILL"]
    assert held["assessment_count"] == 3


async def test_processing_a_session_twice_changes_nothing() -> None:
    sessions = await Sessions().open()
    delivery = await sessions.run(0, said("I prefer dark mode"), skill="Python")
    nodes = {key for key in sessions.graph.nodes}
    await sessions.process(delivery)
    assert await sessions.active() == [("positive", None, 1)]
    assert {key for key in sessions.graph.nodes} == nodes
    (held,) = [props for key, props in sessions.graph.edges.items() if key[1] == "HAS_SKILL"]
    assert held["assessment_count"] == 1


async def test_changed_mind_replaces_every_earlier_statement() -> None:
    sessions = await Sessions().open()
    await sessions.run(0, said("I prefer dark mode"))
    await sessions.run(1, said("I prefer dark mode"))
    await sessions.run(2, said("I no longer like dark mode", "negative"))
    assert await sessions.active() == [("negative", None, 1)]
    await sessions.run(3, said("I prefer dark mode again"))
    assert await sessions.active() == [("positive", None, 3)]


async def test_contexts_are_independent() -> None:
    sessions = await Sessions().open()
    await sessions.run(0, said("I like dark mode at home", context="home"))
    await sessions.run(1, said("I hate dark mode at work", "negative", context="work"))
    assert await sessions.active() == [("negative", "work", 1), ("positive", "home", 1)]


async def test_old_session_processed_late_does_not_override_a_newer_statement() -> None:
    sessions = await Sessions().open()
    first = await sessions.run(1, said("I prefer dark mode"))
    await sessions.run(5, said("I no longer like dark mode", "negative"))
    await sessions.process(first)
    assert await sessions.active() == [("negative", None, 1)]
    await sessions.run(3, said("I prefer dark mode"))  # arrives after day 5
    assert await sessions.active() == [("negative", None, 1)]
