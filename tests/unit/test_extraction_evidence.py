"""Each extracted memory links to the events that support it, with its quote (#212)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any
from unittest.mock import AsyncMock
from uuid import UUID

import orjson
import pytest

from context_graph.adapters.llm.client import LLMExtractionClient
from context_graph.adapters.memory.graph import MemoryGraphStore
from context_graph.adapters.memory.log import MemoryEventLog
from context_graph.adapters.memory.subscription import MemorySubscription
from context_graph.domain.extraction import locate_evidence, turns_naming
from context_graph.domain.models import Event
from context_graph.domain.projection import event_to_node
from context_graph.settings import OntologySettings, Settings
from context_graph.worker.extraction import ExtractionConsumer

TURNS = [
    "Good morning, can you open the Kafka console?",
    "I prefer dark mode in my editor",
    "We stream orders through kafka and I know Python well",
]


def test_exact_quote_selects_every_turn_that_holds_it() -> None:
    assert locate_evidence("i prefer  DARK mode", TURNS) == [1]
    assert locate_evidence("kafka", TURNS) == [0, 2]


def test_reworded_quote_selects_the_closest_turn() -> None:
    assert locate_evidence("user prefers dark mode for the editor", TURNS) == [1]


@pytest.mark.parametrize("quote", ["", "   ", "completely unrelated statement", "Goo", "a b"])
def test_quote_without_support_selects_nothing(quote: str) -> None:
    assert locate_evidence(quote, TURNS) == []


def test_names_match_whole_words_and_short_names_match_case() -> None:
    assert turns_naming("Kafka", TURNS) == [0, 2]
    assert turns_naming("Go", ["Good, go ahead", "We write Go services"]) == [1]
    assert turns_naming("C++", ["We use C++ here", "We use C here"]) == [0]


ANSWER: dict[str, Any] = {
    "entities": [
        {
            "name": "Kafka",
            "entity_type": "tool",
            "confidence": 0.9,
            "source_quote": "open the Kafka console",
        }
    ],
    "preferences": [
        {
            "category": "environment",
            "key": "editor_theme",
            "polarity": "positive",
            "strength": 0.8,
            "confidence": 0.9,
            "source": "explicit",
            "source_quote": "I prefer dark mode in my editor",
        }
    ],
    "skills": [
        {
            "name": "Python",
            "category": "programming_language",
            "proficiency": 0.8,
            "confidence": 0.9,
            "source": "declared",
            "source_quote": "I know Python well",
        }
    ],
    "interests": [
        {
            "entity_name": "Stream processing",
            "entity_type": "concept",
            "weight": 0.6,
            "source": "explicit",
            "source_quote": "We stream orders through kafka",
        }
    ],
}


async def _extract(answer: dict[str, Any]) -> tuple[MemoryGraphStore, list[str]]:
    """Run one session through the real client and worker with a fixed model answer."""
    graph, ledger = MemoryGraphStore(), MemoryEventLog()
    settings = Settings(ontology=OntologySettings(builtin_packs=["user"]))
    subscription = MemorySubscription(ledger.stream, "extraction", "evidence-test")
    await subscription.ensure_group()
    client = LLMExtractionClient(model_id="test-model", prompt_version="test-prompt")
    client._call_llm = AsyncMock(return_value=orjson.dumps(answer).decode())  # type: ignore[method-assign]
    worker = ExtractionConsumer(
        subscription, ledger, client, settings, graph_store=graph, user_store=graph
    )
    ids = []
    for index, text in enumerate([*TURNS, ""]):
        event = Event(
            event_id=UUID(int=7000 + index),
            event_type="observation.input" if text else "system.session_end",
            occurred_at=datetime(2026, 12, 17, tzinfo=UTC) + timedelta(seconds=index),
            session_id="evidence-session",
            agent_id="alice",
            trace_id="evidence",
            payload_ref=f"evidence:{index}",
        )
        position = await ledger.append(event, {"content": text} if text else {})
        await graph.merge_event_node(
            event_to_node(event.model_copy(update={"global_position": position}))
        )
        ids.append(str(event.event_id))
    await worker.process_message(position, {"event_id": ids[-1]})
    return graph, ids


def _links(graph: MemoryGraphStore, edge_type: str, label: str) -> dict[str, dict[str, Any]]:
    """Event id -> link properties, for links between ``label`` nodes and events."""
    found = {}
    for (source, kind, target), props in graph.edges.items():
        if kind == edge_type and label in (source[0], target[0]):
            found[source[1] if source[0] == "Event" else target[1]] = props
    return found


async def test_preference_and_skill_link_to_the_event_that_states_them() -> None:
    graph, ids = await _extract(ANSWER)

    preference = _links(graph, "DERIVED_FROM", "Preference")
    assert set(preference) == {ids[1]}
    link = preference[ids[1]]
    assert link["evidence_quote"] == "I prefer dark mode in my editor"
    assert link["model_id"] == "test-model"
    assert link["prompt_version"] == "test-prompt"
    assert link["source_turn_index"] == 1

    skill = _links(graph, "DERIVED_FROM", "Skill")
    assert set(skill) == {ids[2]}
    assert skill[ids[2]]["evidence_quote"] == "I know Python well"


async def test_entity_links_to_every_event_that_mentions_it() -> None:
    graph, ids = await _extract(ANSWER)
    mentions = {
        s[1] for s, kind, t in graph.edges if kind == "REFERENCES" and t[1] == "entity:Kafka"
    }
    assert mentions == {ids[0], ids[2]}


async def test_session_with_an_interest_completes_and_links_its_evidence() -> None:
    graph, ids = await _extract(ANSWER)
    target = "entity:Stream processing"
    assert (("Entity", "user:alice"), "INTERESTED_IN", ("Entity", target)) in graph.edges
    assert {s[1] for s, kind, t in graph.edges if kind == "REFERENCES" and t[1] == target} == {
        ids[2]
    }


async def test_quote_spanning_turns_keeps_the_session_without_a_turn_index() -> None:
    quote = "Good morning console prefer editor stream orders"
    preference = {**ANSWER["preferences"][0], "source_quote": quote}
    graph, ids = await _extract({"preferences": [preference]})
    links = _links(graph, "DERIVED_FROM", "Preference")
    assert set(links) == set(ids)
    assert {link.get("source_turn_index") for link in links.values()} == {None}
    assert {link["evidence_quote"] for link in links.values()} == {quote}
