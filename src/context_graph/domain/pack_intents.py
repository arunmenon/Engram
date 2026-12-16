"""Intent classification and weights from the ontology registry (ADR-0018 phase 2).

``RegistryIntents`` does what ``domain/intent.py`` does with its fixed
tables, from the active packs instead: keyword matching (0.4 per match,
capped at 1.0, normalised so the dominant intent is 1.0, the fallback
intent at 0.5 when nothing matches), per-edge weights scaled by intent
confidence, and the dominant intent's seed strategy. With only today's
packs (``core``, ``memory``, ``user``) the answers equal the fixed tables.

A subset of intents can be selected: event retrieval uses the intents of
today's packs; artifact retrieval uses the intents that weight a pack
edge. Intents generated from a pack's curated tasks (``retrieval.tasks``)
are listed apart in ``tasks``: a caller names one by id, and it is never
matched by keywords or added to the weights of a question with no intent.

Pure Python; no framework imports.
"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from context_graph.domain.ontology import OPEN_PACKS

if TYPE_CHECKING:
    from collections.abc import Iterable

    from context_graph.domain.ontology import OntologyRegistry

MATCH_SCORE = 0.4
FALLBACK_CONFIDENCE = 0.5
GENERAL_STRATEGY = "general"


class UnsupportedIntentError(ValueError):
    """The selected pack composition does not provide the requested intent."""


class EligibilityUnavailableError(RuntimeError):
    """No trustworthy pack evaluation state was available for this request."""


class RegistryIntents:
    """The intents of a registry (or a subset), with their keywords and weights."""

    def __init__(self, registry: OntologyRegistry, names: Iterable[str] | None = None) -> None:
        self._registry = registry
        # Intents generated from curated tasks are chosen by id, never classified
        declared = {name for name, intent in registry.intents.items() if not intent.task}
        selected = list(names) if names is not None else list(registry.intents)
        self.names = [name for name in selected if name in declared]
        self.tasks: list[str] = []
        self._weights = {name: registry.intents[name].weights for name in self.names}
        self._patterns = {
            name: [
                re.compile(r"\b" + re.escape(keyword.lower()) + r"\b")
                for keyword in registry.intents[name].keywords
            ]
            for name in self.names
        }
        fallback = registry.fallback_intent
        self.fallback = fallback if fallback in self.names else None

    @classmethod
    def for_events(cls, registry: OntologyRegistry) -> RegistryIntents:
        """Intents of today's packs (event retrieval)."""
        return cls(registry, [n for n, i in registry.intents.items() if i.pack in OPEN_PACKS])

    @classmethod
    def for_artifacts(
        cls, registry: OntologyRegistry, excluded: frozenset[str] = frozenset()
    ) -> RegistryIntents:
        """Build the candidate catalogue from eligible declarations and contributions."""
        pack_edges = {
            n
            for n, edge in registry.edge_types.items()
            if edge.pack not in OPEN_PACKS and edge.pack not in excluded
        }
        weights = cls._eligible_weights(registry, excluded)
        catalogue = cls(registry, [n for n, w in weights.items() if pack_edges.intersection(w)])
        catalogue._weights = weights
        catalogue.tasks = [
            name
            for name, intent in registry.intents.items()
            if intent.task and not excluded & registry.packs_of_task(name)
        ]
        return catalogue

    @staticmethod
    def _eligible_weights(
        registry: OntologyRegistry, excluded: frozenset[str]
    ) -> dict[str, dict[str, float]]:
        weights = {
            name: dict(intent.definition.weights)
            for name, intent in registry.intents.items()
            if intent.pack not in excluded
        }
        for pack in registry.packs:
            if pack.name in excluded:
                continue
            for name, additions in pack.retrieval.core_intent_weights.items():
                if name in weights:
                    weights[name].update(additions)
        return weights

    def classify(self, query: str) -> dict[str, float]:
        text = query.lower()
        scores: dict[str, float] = {}
        for name in self.names:
            matches = sum(1 for pattern in self._patterns[name] if pattern.search(text))
            if matches:
                scores[name] = min(1.0, matches * MATCH_SCORE)
        if not scores:
            return {self.fallback: FALLBACK_CONFIDENCE} if self.fallback else {}
        top = max(scores.values())
        return {name: score / top for name, score in scores.items()}

    async def classify_async(self, query: str) -> dict[str, float]:
        """``IntentClassifier`` protocol form."""
        return self.classify(query)

    def edge_weights(
        self, intents: dict[str, float], excluded: frozenset[str] = frozenset()
    ) -> dict[str, float]:
        contributions = (
            self._eligible_weights(self._registry, excluded) if excluded else self._weights
        )
        weights: dict[str, float] = {}
        for name, confidence in intents.items():
            for edge, weight in contributions.get(name, {}).items():
                if excluded and self._registry.edge_types[edge].pack in excluded:
                    continue
                weights[edge] = weights.get(edge, 0.0) + confidence * weight
        return weights

    def seed_strategy(self, intents: dict[str, float]) -> str:
        if not intents:
            return GENERAL_STRATEGY
        dominant = max(intents, key=lambda name: intents[name])
        intent = self._registry.intents.get(dominant)
        return (intent.seed_strategy if intent else None) or GENERAL_STRATEGY

    def dominant(self, intents: dict[str, float]) -> str | None:
        return max(intents, key=lambda name: intents[name]) if intents else None
