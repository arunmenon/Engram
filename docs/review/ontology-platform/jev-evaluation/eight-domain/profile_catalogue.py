"""Resolve the choices shown to each experimental detector from the engine registry."""
from context_graph.domain.ontology import OPEN_PACKS
from context_graph.domain.pack_intents import RegistryIntents

from decision_payloads import eligible_predicates


def profile_catalogue(registry, principal, pending, catalogue):
    if principal is None or pending is None:
        raise ValueError("Authenticated principal and known evaluation state are required")
    packs = {p.name for p in registry.packs}
    if principal.readable_packs is None:
        granted = packs
    else:
        granted = packs.intersection(principal.readable_packs)
    excluded = frozenset(packs - granted | set(pending))
    domains = sorted(packs - excluded - OPEN_PACKS)
    matcher = RegistryIntents.for_artifacts(registry, excluded)
    choices = eligible_predicates(catalogue, eligible_domains=domains, eligible_intents=matcher.names)
    return matcher, choices
