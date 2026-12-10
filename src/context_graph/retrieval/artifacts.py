"""Artifact retrieval over ontology pack types (ADR-0018 phase 2).

Today's ``RetrievalEngine`` answers questions about agent sessions from
Event seeds. ``ArtifactRetriever`` answers questions about the artifacts
packs add (PDLC: changes, tickets, requirements, decisions, incidents):

1. **Intent**: classified from the query with the keywords of the intents
   that weight pack edges (``trace``, ``completeness``, ``status``,
   ``impact``, ``preflight``, and ``why``/``who_is``); or given. The
   intents and edges of ``exclude_packs`` (packs whose evaluation set has
   not passed, decision 10) are not used, and the response lists them in
   ``meta.eval_pending``.
2. **Seeds**: node ids given by the caller, plus nodes of the packs'
   seed types matched by the query. Precise references come first: key-like
   tokens (``PAY-341``, ``refund/retry.py``, ``v1.4.0``) search text, key
   and list fields, and ``#812`` finds types keyed by a number. Words are
   used only when no precise reference found a node. Each word is weighted
   by its rarity among the candidates (inverse document frequency), and a
   word found only in a prose field counts half, so "added" or "support"
   in a long body does not make a seed.
   Caller-given seeds are always kept; found seeds are cut to the seed
   limit. A key token ranks a node first only when it is the node's most
   specific key value (``PAY-341``, not the repo a change is in); a token
   that names a node that way does not also seed nodes that only mention it
   (release ``v0.59.1``, not "chore: prepare release v0.59.1").
   Seeds are marked ``direct``; nodes the traversal reaches, ``proactive``
   (as ``RetrievalEngine`` marks them). With ``seed_mode="explicit"``, all
   selected ids must resolve and fit the node budget; text discovery is disabled.
   This does not constrain subsequent traversal or change given-seed admission.
   It does not apply to the generic ``/v1/query`` engine.
3. **Traversal**: level by level, bounded, following only the artifact
   edges the intent weights (edges between pack types; never provenance
   or session edges), in the intent's direction, to ``max_depth`` and
   ``max_nodes``. A node's relevance is the best product of normalised
   edge weights along a path from a seed; within a level, nodes are
   admitted in relevance order. Two steps drift from the question and are
   not taken: back out of a reached node through the edge type it was
   entered by, in the same role (its siblings: other changes in the same
   release), and from a reached node to a node of its own type (its
   family: a story's epic), unless from a seed or continuing such a chain.
   A query matching no intent keyword uses every artifact intent's edges in
   both directions; a tie prefers an
   intent with a plugin (a question about absence names it).
4. **Admission** (the packs' ``retrieval.admission`` rules):
   - superseded items (in a state their type's lifecycle lists in
     ``superseded_states``, or the target of a ``SUPERSEDES`` edge) are
     left out, except for the intents a rule lists, where they are kept
     and marked ``superseded``;
   - untrusted items are left out unless a trusted source linked a trusted
     item in the answer to them with a confirmed link, or the caller asks
     for untrusted items (they are then marked ``untrusted``);
   - proposed links are kept, marked with their confidence, and never
     counted as confirmed.
5. **Completeness** (intents with the ``missing_links`` plugin): a set
   difference, not a traversal. The query names a subject type and a
   related type ("requirements" ... "tests"). Each subject node in scope is
   reported as ``no_link``, ``proposed_only`` or ``confirmed`` for the
   pack edge that joins the two types (in either direction when the edge
   allows both). A link counts as confirmed only when it is confirmed, the
   node at its other end is trusted, and that node has the enum value the
   question names ("approving review": ``verdict: approved``). The scope:
   the subject nodes one artifact edge from the seeds; for seeds of the
   subject type, their descendants along subject-to-subject edges ("under
   PAY-300"), or the seeds themselves; with no seeds, every subject node
   in the lifecycle states the question names ("merged"), up to the scan
   limit. Superseded and untrusted subjects are left out as above.

Bounds: neighbour reads are paged (a call that fills the neighbour limit is
split by node and then by edge type), every request has a budget of graph
calls and of query terms, and ``truncated`` is set whenever a limit cut an
answer. The route applies the query timeout.

Provenance for each node comes from its ``DERIVED_FROM`` edge to the
newest event that observed it (an Event node is its own provenance). The
graph chooses that event among a record's first ``scan_limit`` source
events; a record with more sets ``truncated``, since a newer one may exist.
Uses ``PackGraph`` operations only.
"""

from __future__ import annotations

import math
import re
import time
from copy import copy
from dataclasses import dataclass, field
from datetime import datetime
from typing import TYPE_CHECKING, Any, Literal

import regex
import structlog

from context_graph.domain.models import (
    AtlasEdge,
    AtlasNode,
    AtlasResponse,
    NodeScores,
    Provenance,
    QueryCapacity,
    QueryMeta,
)
from context_graph.domain.ontology import OPEN_PACKS, PROVENANCE_EDGE, EnumSpec
from context_graph.domain.pack_expressions import MATCH_TIMEOUT_SECONDS
from context_graph.domain.pack_intents import RegistryIntents
from context_graph.domain.pack_projection import coerce
from context_graph.ports.pack_graph import GroupedLabelSearch, NodeRef

if TYPE_CHECKING:
    from collections.abc import AsyncIterator, Iterable

    from context_graph.domain.ontology import NodeType, OntologyRegistry
    from context_graph.ports.pack_graph import Direction, PackGraph

log = structlog.get_logger(__name__)

MISSING_LINKS_PLUGIN = "missing_links"
SUPERSEDES_EDGE = "SUPERSEDES"
LINK_REPORTS = ("no_link", "proposed_only", "confirmed")
DIRECTIONS: dict[str, Direction] = {"outbound": "out", "inbound": "in", "both": "both"}

_KEY_TOKEN = re.compile(
    r"[A-Z][A-Z0-9]+-\d+"  # tracker keys: PAY-341
    r"|[\w.\-]+/[\w.\-/]+"  # paths and repos: refund/retry.py, acme/app
    r"|\bv?\d+\.\d+(?:\.\d+)?\b"  # versions: v1.4.0
    r"|[\w\-]+\.\w{1,5}\b"  # file names: retry.py
)
_NUMBER_REF = re.compile(r"(?:#|\b(?:pr|pull request|change|mr)\s+#?)(\d+)\b", re.IGNORECASE)
_WORD = re.compile(r"[a-z0-9_]{3,}|\b[a-z][0-9]\b")  # words; "s3"
_STOP = frozenset(
    {
        "the", "and", "for", "with", "what", "which", "who", "why", "how", "when", "where",
        "does", "did", "have", "has", "had", "are", "was", "were", "this", "that", "these",
        "those", "any", "all", "our", "its", "from", "into", "about", "should", "there",
        "their", "them", "they", "been", "being", "would", "could", "can", "will", "not",
        "yet", "each", "other",
    }
)  # fmt: skip


class PendingIntentError(ValueError):
    """The requested intent needs a contribution from an unevaluated pack."""


class UnresolvedSeedsError(ValueError):
    """An explicit artifact query could not resolve its complete starting selection."""

    def __init__(
        self,
        unresolved: list[str],
        reason: Literal["empty", "unparseable", "missing", "budget", "over_capacity", "ambiguous"],
    ) -> None:
        self.unresolved = unresolved
        self.reason = reason
        explanations = {
            "ambiguous": (
                "Several records have this identifier. Supply a scope or complete record ID."
            ),
            "empty": "Choose at least one starting entity for this question.",
            "unparseable": "Some starting entities have invalid IDs or unknown types.",
            "missing": "Some starting entities do not exist with those IDs on this graph.",
            "budget": "The graph-call budget was exhausted before resolving starting entities.",
            "over_capacity": "The starting selection exceeds this query's node limit.",
        }
        detail = explanations[reason]
        super().__init__(detail + (" Entities: " + ", ".join(unresolved) if unresolved else ""))


class AmbiguousSeedError(UnresolvedSeedsError):
    """A discovery reference matches several scoped records."""

    def __init__(self, candidates: list[str], candidates_truncated: bool) -> None:
        self.candidates = candidates
        self.candidates_truncated = candidates_truncated
        super().__init__([], "ambiguous")


@dataclass(frozen=True)
class ArtifactQuery:
    query: str
    seed_node_ids: tuple[str, ...] = ()
    intent: str | None = None
    max_depth: int | None = None
    max_nodes: int = 100
    include_untrusted: bool = False
    # Packs whose intents and edge weights are not used (evaluation pending)
    exclude_packs: frozenset[str] = frozenset()
    # Artifact queries only. Explicit selects origins, not traversal/account boundaries.
    seed_mode: Literal["discover", "explicit"] = "discover"

    def __post_init__(self) -> None:
        if self.seed_mode not in {"discover", "explicit"}:
            raise ValueError("seed_mode must be discover or explicit")


@dataclass
class _Found:
    ref: NodeRef
    props: dict[str, Any]
    score: float
    depth: int
    reason: str = "direct"
    # How a seed was found: given, key (a key-like token), number, word
    origin: str = "traversal"
    # The edge type this node was first reached by, and its role in it
    # (source or target); None for seeds
    via: tuple[str, str] | None = None
    # Reached by an edge between two nodes of the same type (WorkItem -> WorkItem)
    peer_step: bool = False


@dataclass
class _Result:
    nodes: dict[str, _Found] = field(default_factory=dict)
    edges: dict[tuple[str, str, str], dict[str, Any]] = field(default_factory=dict)
    truncated: bool = False
    # Graph calls made for this request (bounded by the call budget)
    calls: int = 0


# Suffixes stripped so "retrying", "retried" and "retries" match "retry"
_SUFFIXES = (
    ("ying", "y"),
    ("ied", "y"),
    ("ies", "y"),
    ("ing", ""),
    ("ed", ""),
    ("es", ""),
    ("s", ""),
)
_MIN_STEM = 3
# A word found only in a prose field, relative to one in a name or key field
_PROSE_STRENGTH = 0.5


def _stem(word: str) -> str:
    for suffix, replacement in _SUFFIXES:
        if word.endswith(suffix) and len(word) - len(suffix) >= _MIN_STEM:
            return word[: len(word) - len(suffix)] + replacement
    return word


def _split_camel(name: str) -> str:
    return re.sub(r"(?<!^)(?=[A-Z])", " ", name).lower()


def artifact_admission_rules(registry: OntologyRegistry) -> dict[str, dict[str, Any]]:
    """The active packs' admission rules; a rule several packs declare is merged.

    Intents that keep superseded items are the union of what the packs
    list; for other settings the first pack (in load order) wins.
    """
    rules: dict[str, dict[str, Any]] = {}
    for pack in registry.packs:
        for name, rule in pack.retrieval.admission.items():
            declared = rule.model_dump()
            merged = rules.setdefault(name, declared)
            if merged is not declared:
                merged["include_for_intents"] = list(
                    dict.fromkeys(
                        [*merged["include_for_intents"], *declared["include_for_intents"]]
                    )
                )
                for setting, value in declared.items():
                    merged.setdefault(setting, value)
    return rules


def evaluation_reasons(registry: OntologyRegistry, intent_name: str | None) -> set[str]:
    """Result labels obtainable by an artifact evaluation (trusted admission)."""
    intents = (
        [registry.intents[intent_name]]
        if intent_name in registry.intents
        else list(registry.intents.values())
    )
    reasons = {"direct", "proactive"}
    if any(intent.definition.plugin == MISSING_LINKS_PLUGIN for intent in intents):
        reasons.update({"no_link", "proposed_only"})
    supersession = artifact_admission_rules(registry).get("superseded_or_reversed", {})
    if set(supersession.get("include_for_intents", [])) & {intent.name for intent in intents}:
        reasons.add(supersession.get("label_as") or "superseded")
    return reasons


class ArtifactRetriever:
    """Questions about pack artifacts, answered from the graph through ``PackGraph``."""

    def __init__(
        self,
        graph: PackGraph,
        registry: OntologyRegistry,
        *,
        default_max_depth: int,
        seed_limit: int,
        neighbor_limit: int,
        provenance_source: str,
        seed_min_ratio: float = 0.5,
        max_terms: int = 16,
        max_graph_calls: int = 400,
        scan_limit: int = 5000,
        word_scan_limit: int = 500,
    ) -> None:
        self._graph = graph
        self._registry = registry
        self._default_depth = default_max_depth
        self._seed_limit = seed_limit
        self._neighbor_limit = neighbor_limit
        self._provenance_source = provenance_source
        self._seed_min_ratio = seed_min_ratio
        self._max_terms = max_terms
        self._max_calls = max_graph_calls
        self._scan_limit = scan_limit
        self._word_scan_limit = word_scan_limit
        self._readable_packs: frozenset[str] | None = None
        self._artifact_edges = self._edges_between_pack_types()
        self._configure_catalogue(frozenset())

    def for_reader(self, packs: frozenset[str]) -> ArtifactRetriever:
        """A request-local business-record catalogue for an authenticated reader."""
        scoped = copy(self)
        scoped._readable_packs = packs
        scoped._reader_labels = frozenset(
            name for name in self._registry.node_types if scoped._readable_type(name)
        )
        scoped._reader_events = frozenset(
            name for name, event in self._registry.event_types.items() if event.pack in packs
        )
        scoped._artifact_edges = {
            name
            for name in self._artifact_edges
            if self._registry.edge_types[name].pack in packs
            and any(
                scoped._readable_type(a)
                and scoped._readable_type(b)
                and self._registry.allows(name, a, b)
                for a in self._registry.node_types
                for b in self._registry.node_types
            )
        }
        scoped._configure_catalogue(frozenset())
        return scoped

    def _readable_type(self, label: str) -> bool:
        if self._readable_packs is None:
            return True
        node = self._registry.node_types.get(label)
        return (
            node is not None and node.pack in self._readable_packs and node.pack not in OPEN_PACKS
        )

    def _configure_catalogue(self, excluded: frozenset[str]) -> None:
        if self._readable_packs is not None:
            excluded = excluded.union(
                p.name for p in self._registry.packs if p.name not in self._readable_packs
            )
        packs = [pack for pack in self._registry.packs if pack.name not in excluded]
        self._intents = RegistryIntents.for_artifacts(self._registry, excluded)
        self._seed_types = [
            name
            for pack in packs
            if pack.name not in OPEN_PACKS
            for name in pack.retrieval.seed_types
            if self._readable_type(name)
        ]
        # Pack-declared key patterns: (type, compiled pattern)
        self._key_patterns = [
            (type_name, regex.compile(pattern))
            for pack in packs
            for type_name, pattern in pack.retrieval.key_patterns.items()
            if self._readable_type(type_name)
        ]
        self._type_words = self._type_vocabulary(excluded)

    @property
    def registry(self) -> OntologyRegistry:
        """The composition whose record types and admission labels this retriever uses."""
        return self._registry

    @property
    def intents(self) -> list[str]:
        return list(self._intents.names)

    # -- public ------------------------------------------------------------------------

    async def retrieve(self, query: ArtifactQuery) -> AtlasResponse:
        if query.exclude_packs:
            # Request-local selection: simultaneous eligible queries share only read-only data.
            scoped = copy(self)
            scoped._configure_catalogue(query.exclude_packs)
            if query.intent in self.intents and query.intent not in scoped.intents:
                raise PendingIntentError(
                    f"Artifact intent unavailable while evaluation is pending: {query.intent}"
                )
            return await scoped._retrieve(query)
        return await self._retrieve(query)

    async def _retrieve(self, query: ArtifactQuery) -> AtlasResponse:
        started = time.monotonic()
        excluded = query.exclude_packs
        if query.intent is not None:
            if query.intent not in self._intents.names:
                raise ValueError(f"Unsupported artifact intent: {query.intent}")
            intents = {query.intent: 1.0}
        else:
            intents = self._intents.classify(query.query)
        dominant = self._dominant(intents)
        intent = self._registry.intents[dominant] if dominant else None
        if intents:
            weights = self._intents.edge_weights(intents)
        else:
            # No intent named: every artifact intent's edges, both directions
            weights = self._intents.edge_weights(dict.fromkeys(self._intents.names, 1.0))
        weights = {
            e: w
            for e, w in weights.items()
            if w > 0
            and e in self._artifact_edges
            and self._registry.edge_types[e].pack not in excluded
        }
        depth = query.max_depth
        if depth is None:
            depth = (intent.definition.max_depth if intent else None) or self._default_depth
        direction = DIRECTIONS[intent.definition.direction] if intent else "both"

        result = _Result()
        seeds = await self._seeds(query, intent.definition.prefer_types if intent else [], result)
        completeness = intent is not None and intent.definition.plugin == MISSING_LINKS_PLUGIN
        if completeness:
            # Scope comes from precise references only, not from loose word matches
            seeds = [s for s in seeds if s.origin != "word"]
        if len(seeds) > query.max_nodes:
            result.truncated = True
        for seed in seeds[: query.max_nodes]:
            result.nodes[self._node_key(seed.ref)] = seed

        named = re.search(
            r"\bexact\s+[\w -]+?\s+named\s+"
            r"""(?:"([^"]+)"|'([^']+)'|([\w-]+(?:\.[\w-]+)*))(?=\s|[?.!,]|$)""",
            query.query,
            re.I,
        )
        latest_targets: set[str] = set()
        traversal_limit = query.max_nodes
        second_hop = None
        if (
            not completeness
            and depth > 0
            and query.intent is None
            and len(seeds) == 1
            and seeds[0].origin in {"given", "number", "key"}
            and re.search(r"\b(?:latest|most recent)\b", query.query, re.I)
        ):
            # Resolve explicitly named record types using this bundle's declared
            # retrieval edges. A shared word such as "test" is insufficient.
            latest_targets = {
                label
                for label in self._type_words
                if label != seeds[0].ref.label
                and re.search(r"\b" + re.escape(_split_camel(label)) + r"s?\b", query.query, re.I)
            }
            declared = self._intents.edge_weights(dict.fromkeys(self._intents.names, 1.0))
            anchor = seeds[0].ref.label
            links = {
                edge: weight
                for edge, weight in declared.items()
                if weight > 0
                and edge in self._artifact_edges
                and self._registry.edge_types[edge].pack not in excluded
                and any(
                    self._registry.allows(edge, anchor, target)
                    or self._registry.allows(edge, target, anchor)
                    for target in latest_targets
                )
            }
            if links:
                # A named check can be one hop beyond the requested run.
                weights, depth = links, 1
                if named:
                    second_hop = {
                        edge: weight
                        for edge, weight in declared.items()
                        if weight > 0
                        and edge in self._artifact_edges
                        and self._registry.edge_types[edge].pack not in excluded
                        and any(
                            self._registry.allows(edge, target, other)
                            or self._registry.allows(edge, other, target)
                            for target in latest_targets
                            for other in self._type_words
                        )
                    }
                    depth = min(query.max_depth or 2, 2)
                direction = "both"
                traversal_limit = max(query.max_nodes, self._neighbor_limit)
            else:
                latest_targets.clear()

        reports: dict[str, int] = {}
        if completeness:
            # The completeness edge comes from that intent's own weights, not a tie's
            assert intent is not None
            own = {
                e: w
                for e, w in self._intents.edge_weights({intent.name: 1.0}).items()
                if w > 0 and e in weights
            }
            reports = await self._missing_links(query, own, result, depth)
        else:
            await self._traverse(result, weights, direction, depth, traversal_limit, second_hop)
            await self._admit(result, dominant, query.include_untrusted)
        if named and not completeness and len(seeds) == 1:
            name = next(value for value in named.groups() if value is not None)
            self._retain_named_paths(result, seeds[0], name)
        await self._attach_provenance(result)
        if latest_targets and len(result.nodes) > query.max_nodes:
            # Consider eligible evidence before applying the response size limit.
            seed_key = self._node_key(seeds[0].ref)
            keep = {seed_key}
            candidates = sorted(
                (key for key, row in result.nodes.items() if row.ref.label in latest_targets),
                key=lambda key: (-self._event_time(result.nodes[key]), key),
            )
            # Reserve a slot for the newest eligible answer of each requested type.
            newest_by_type = {}
            for key in candidates:
                newest_by_type.setdefault(result.nodes[key].ref.label, key)
            first = set(newest_by_type.values())
            for key in sorted(candidates, key=lambda key: key not in first):
                path = {key}
                if named:
                    path.update(
                        end
                        for a, b, _ in result.edges
                        if key in (a, b)
                        for end in (a, b)
                        if result.nodes[end].depth == 2
                    )
                if len(keep | path) <= query.max_nodes:
                    keep.update(path)
            self._keep_nodes(result, keep)
            result.truncated = True
        return self._atlas(result, intents, seeds, query, depth, reports, started, latest_targets)

    def _retain_named_paths(self, result: _Result, seed: _Found, name: str) -> None:
        """Keep the seed and paths leading to a record with the requested exact key or name."""
        keep = {self._node_key(seed.ref)}
        for key, node in result.nodes.items():
            kind = self._registry.node_types.get(node.ref.label)
            if kind and any(
                str(node.props.get(field, "")).casefold() == name.casefold()
                for field in (kind.key[-1], "name")
            ):
                keep.add(key)
        # Walk toward the seed, preserving alternate paths of equal length.
        parents: dict[str, set[str]] = {}
        for src, dst, _ in result.edges:
            a, b = result.nodes[src], result.nodes[dst]
            if a.depth + 1 == b.depth:
                parents.setdefault(dst, set()).add(src)
            elif b.depth + 1 == a.depth:
                parents.setdefault(src, set()).add(dst)
        pending = list(keep)
        while pending:
            for parent in parents.get(pending.pop(), ()):
                if parent not in keep:
                    keep.add(parent)
                    pending.append(parent)
        self._keep_nodes(result, keep)

    @staticmethod
    def _keep_nodes(result: _Result, keep: set[str]) -> None:
        result.nodes = {key: node for key, node in result.nodes.items() if key in keep}
        result.edges = {
            edge: value
            for edge, value in result.edges.items()
            if edge[0] in keep and edge[1] in keep
        }

    def _dominant(self, intents: dict[str, float]) -> str | None:
        """The strongest intent; a tie prefers one with a plugin, then the first declared."""
        if not intents:
            return None
        top = max(intents.values())
        tied = [name for name in self._intents.names if intents.get(name) == top]
        tied += [name for name in intents if intents[name] == top and name not in tied]
        with_plugin = [
            name
            for name in tied
            if name in self._registry.intents and self._registry.intents[name].definition.plugin
        ]
        return (with_plugin or tied)[0]

    # -- graph reads -------------------------------------------------------------------

    def _spend(self, result: _Result) -> bool:
        """Count one graph call; False (and truncated) once the budget is spent."""
        if result.calls >= self._max_calls:
            result.truncated = True
            return False
        result.calls += 1
        return True

    def _valid_neighbor(
        self,
        row: dict[str, Any],
        refs: list[NodeRef],
        edges: list[str],
        direction: Direction,
    ) -> bool:
        if self._readable_packs is not None:
            source, target = row.get("source_label", ""), row.get("target_label", "")
            if row.get("edge_type") == PROVENANCE_EDGE:
                event = self._registry.event_types.get((row.get("node") or {}).get("event_type"))
                if (
                    not self._readable_type(source)
                    or target != "Event"
                    or event is None
                    or event.pack not in self._readable_packs
                ):
                    return False
            else:
                edge = self._registry.edge_types.get(row.get("edge_type"))
                if (
                    edge is None
                    or edge.pack not in self._readable_packs
                    or not all(self._readable_type(label) for label in (source, target))
                ):
                    return False
        if row.get("edge_type") not in edges or not self._registry.allows(
            row.get("edge_type", ""),
            row.get("source_label", ""),
            row.get("target_label", ""),
        ):
            return False
        if row.get("properties", {}).get("link_status", "confirmed") == "rejected":
            return False
        if "source_key" not in row or "target_key" not in row:
            return False
        source, target = self._row_ends(row)
        far = self._ref(row.get("node_label", ""), row.get("node", {}))
        return (direction in ("out", "both") and source in refs and far == target) or (
            direction in ("in", "both") and target in refs and far == source
        )

    async def _neighbors_all(
        self,
        refs: list[NodeRef],
        edge_types: list[str],
        direction: Direction,
        result: _Result,
        *,
        mark_truncated: bool = True,
    ) -> list[dict[str, Any]]:
        """Every edge row at ``refs``, paging past the neighbour limit.

        A call that fills the limit is split in half by node, and for one
        node by edge type (in the order given, strongest first); one node
        and one edge type that still fill it are cut, which sets truncated.
        """
        rows: list[dict[str, Any]] = []
        if self._readable_packs is not None:
            edge_types = [
                e for e in edge_types if e == PROVENANCE_EDGE or e in self._artifact_edges
            ]
        pending: list[tuple[list[NodeRef], list[str]]] = [(refs, edge_types)]
        while pending:
            batch, edges = pending.pop(0)
            if not batch or not edges or not self._spend(result):
                continue
            if self._readable_packs is None:
                found = await self._graph.neighbors(batch, edges, direction, self._neighbor_limit)
            else:
                found = await self._graph.neighbors(
                    batch,
                    edges,
                    direction,
                    self._neighbor_limit,
                    readable_labels=self._reader_labels,
                    readable_events=self._reader_events,
                )
            valid = [row for row in found if self._valid_neighbor(row, batch, edges, direction)]
            if len(found) < self._neighbor_limit:
                rows.extend(valid)
            elif len(batch) > 1:
                middle = len(batch) // 2
                pending += [(batch[:middle], edges), (batch[middle:], edges)]
            elif len(edges) > 1:
                pending += [(batch, [edge]) for edge in edges]
            else:
                rows.extend(valid)
                if mark_truncated:
                    result.truncated = True
        return rows

    # -- seeds ----------------------------------------------------------------------------

    def _type_vocabulary(self, excluded: frozenset[str]) -> dict[str, list[str]]:
        """Words that name each pack type ("requirements", "tests", "pull request")."""
        synonyms: dict[str, list[str]] = {}
        for pack in self._registry.packs:
            if pack.name in excluded:
                continue
            for name, words in pack.mappings.get("synonyms", {}).items():
                synonyms.setdefault(name, []).extend(str(w).lower() for w in words)
        vocabulary: dict[str, list[str]] = {}
        for name, node_type in self._registry.node_types.items():
            if node_type.pack in OPEN_PACKS or node_type.pack in excluded:
                continue
            phrase = _split_camel(name)
            words = {phrase, phrase.split()[0], *synonyms.get(name, [])}
            vocabulary[name] = sorted(words, key=len, reverse=True)
        return vocabulary

    def _edges_between_pack_types(self) -> set[str]:
        """Edge types that can join two pack types (never provenance or session edges)."""
        pack_types = [n for n, t in self._registry.node_types.items() if t.pack not in OPEN_PACKS]
        return {
            name
            for name in self._registry.edge_types
            if name != PROVENANCE_EDGE
            and any(self._registry.allows(name, a, b) for a in pack_types for b in pack_types)
        }

    def mentioned_types(self, text: str) -> list[str]:
        """Pack types the text names, in order of first mention.

        A type word matches with a plural or verb ending and an ``un``
        prefix: "tests", "untested", "unreviewed".
        """
        lowered = text.lower()
        positions: dict[str, int] = {}
        for name, words in self._type_words.items():
            for word in words:
                pattern = r"\b(?:un)?" + re.escape(word) + r"(?:s|es|ed|ing)?\b"
                match = re.search(pattern, lowered)
                if match and (name not in positions or match.start() < positions[name]):
                    positions[name] = match.start()
        return sorted(positions, key=lambda n: positions[n])

    def _search_fields(self, node_type: NodeType) -> list[str]:
        definition = node_type.definition
        fields = [*definition.key, *definition.text_fields]
        fields += [
            prop
            for prop, spec in node_type.properties.items()
            if isinstance(spec, str) and spec in ("list<string>", "string")
        ]
        return list(dict.fromkeys(fields))

    def _ref(self, label: str, props: dict[str, Any]) -> NodeRef | None:
        node_type = self._registry.node_types.get(label)
        if node_type is None:
            return None
        key = props.get(node_type.key_property)
        return None if key is None else NodeRef(label, str(key), node_type.key_property)

    def _parse_node_id(self, node_id: str) -> NodeRef | None:
        label, _, rest = node_id.partition(":")
        node_type = self._registry.node_types.get(label)
        if node_type is None or not rest or not self._readable_type(label):
            return None
        if node_type.definition.id_property:
            return NodeRef(label, rest, node_type.key_property)
        return NodeRef(label, node_id)

    async def _explicit_seeds(self, query: ArtifactQuery, result: _Result) -> list[_Found]:
        selected = list(dict.fromkeys(query.seed_node_ids))
        if not selected:
            raise UnresolvedSeedsError([], "empty")
        parsed = {node_id: self._parse_node_id(node_id) for node_id in selected}
        invalid = [node_id for node_id, ref in parsed.items() if ref is None]
        if invalid:
            raise UnresolvedSeedsError(invalid, "unparseable")
        refs = list(dict.fromkeys(ref for ref in parsed.values() if ref is not None))
        if len(refs) > query.max_nodes:
            raise UnresolvedSeedsError(selected, "over_capacity")
        if not self._spend(result):
            raise UnresolvedSeedsError(selected, "budget")
        nodes = await self._graph.get_nodes(refs)
        missing = [
            node_id
            for node_id, ref in parsed.items()
            if ref not in nodes or ref is None or self._ref(ref.label, nodes[ref]) != ref
        ]
        if missing:
            raise UnresolvedSeedsError(missing, "missing")
        # Backends may return rows in storage order; preserve the caller's selection order.
        return [_Found(ref, nodes[ref], 1.0, 0, origin="given") for ref in refs]

    async def _seeds(
        self, query: ArtifactQuery, prefer: list[str], result: _Result
    ) -> list[_Found]:
        if query.seed_mode == "explicit":
            return await self._explicit_seeds(query, result)
        given: list[_Found] = []
        refs = list(dict.fromkeys(r for r in map(self._parse_node_id, query.seed_node_ids) if r))
        if refs and self._spend(result):
            for ref, props in (await self._graph.get_nodes(refs)).items():
                if ref in refs and self._ref(ref.label, props) == ref:
                    given.append(_Found(ref, props, 1.0, 0, origin="given"))
        given_refs = {f.ref for f in given}

        found: dict[NodeRef, _Found] = {}
        text = query.query
        # A resolved composite ID already names an exact seed. Parsing its repo
        # or path again as loose text can introduce unrelated sibling artifacts.
        # Preserve independently mentioned references and unresolved-ID fallback.
        resolved_literals = {
            literal for literal in query.seed_node_ids if self._parse_node_id(literal) in given_refs
        }
        for literal in sorted(resolved_literals, key=len, reverse=True):
            text = re.sub(
                r"(?<![\w:|/.-])" + re.escape(literal) + r"(?![\w:|/-]|\.(?=\w))",
                " ",
                text,
            )
        key_terms = list(dict.fromkeys(_KEY_TOKEN.findall(text)))
        numbers = list(dict.fromkeys(int(n) for n in _NUMBER_REF.findall(text)))
        referenced = {str(n) for n in numbers}
        words = [w for w in _WORD.findall(text.lower()) if w not in _STOP and w not in referenced]
        mentioned = set(self.mentioned_types(text))
        words = [
            w
            for w in words
            if not any(_stem(w) in map(_stem, self._type_words[t]) for t in mentioned)
        ]
        words = list(dict.fromkeys(_stem(w) for w in words))
        if len(key_terms) > self._max_terms or len(words) > self._max_terms:
            result.truncated = True
        key_terms, words = key_terms[: self._max_terms], words[: self._max_terms]
        if len(numbers) > self._max_terms:
            result.truncated = True
            numbers = numbers[: self._max_terms]
        await self._pattern_seeds(text, found, given_refs, result)
        folded_terms = {term.casefold() for term in key_terms}
        for number in numbers:
            for label in self._seed_types:
                node_type = self._registry.node_types[label]
                key_field = node_type.key[-1]
                if node_type.properties.get(key_field) != "int" or not self._spend(result):
                    continue
                rows = await self._graph.find_nodes(
                    label, {key_field: number}, self._seed_limit + 1
                )
                if len(rows) > self._seed_limit:
                    result.truncated = True
                for props in rows:
                    number_ref = self._ref(label, props)
                    if number_ref is None or number_ref in given_refs:
                        continue
                    # Its own key; more so when the question also names its other key values
                    others = [str(props.get(k, "")).lower() for k in node_type.key[:-1]]
                    score = 2.0 + (
                        0.5 if others and all(o in folded_terms for o in others) else 0.0
                    )
                    if number_ref not in found or found[number_ref].score < score:
                        found[number_ref] = _Found(number_ref, props, score, 0, origin="number")
        # Resolve business identifiers before repository/path terms. When the
        # latter names an anchor's key scope, it qualifies that anchor and must
        # not independently seed every record in the repository.
        identifiers = [term for term in key_terms if "/" not in term]
        paths = [term for term in key_terms if "/" in term]
        if identifiers:
            await self._key_seeds(identifiers, found, given_refs, result)
        anchor_scopes = {
            str(anchor.props[field]).casefold()
            for anchor in [*given, *found.values()]
            for field in self._registry.node_types[anchor.ref.label].key[:-1]
            if anchor.props.get(field) is not None
        }
        remaining = [term for term in paths if term.casefold() not in anchor_scopes]
        if remaining:
            await self._key_seeds(remaining, found, given_refs, result)
        # A composite identity is scoped by its leading key fields. A supplied
        # scope must match a complete field value; substring overlap is insufficient.
        pattern_labels = {label for label, _ in self._key_patterns}
        exact_groups: dict[tuple[str, str], list[NodeRef]] = {}
        for ref, candidate in found.items():
            keys = self._registry.node_types[ref.label].key
            leaf = str(candidate.props.get(keys[-1], ""))
            if len(keys) < 2 or candidate.origin not in {"key", "number"}:
                continue
            if ref.label not in pattern_labels and candidate.origin != "number":
                continue
            if leaf and re.search(r"(?<![\w])" + re.escape(leaf) + r"(?![\w])", text, re.I):
                exact_groups.setdefault((ref.label, leaf), []).append(ref)
        resolved_given_group = False
        for (label, leaf), refs in exact_groups.items():
            node = self._registry.node_types[label]
            key = node.key[-1]
            if any(f.ref.label == label and str(f.props.get(key)) == leaf for f in given):
                resolved_given_group = True
                for ref in refs:
                    del found[ref]
                continue
            if len(refs) < 2:
                continue
            leading = node.key[:-1]
            scoped = [
                ref
                for ref in refs
                if all(
                    (value := found[ref].props.get(field)) is not None
                    and str(value)
                    and re.search(
                        r"(?<![\w/-])" + re.escape(str(value)) + r"(?![\w/-])", text, re.I
                    )
                    for field in leading
                )
            ]
            if len(leading) == 1 and len(refs) > self._seed_limit:
                # Look up complete keys before deciding that a requested scope is
                # absent. The unqualified sample can end before that scope.
                tokens = list(dict.fromkeys(re.findall(r"[\w./-]+", text)))[: self._max_terms]
                predicates = [
                    {leading[0]: scope, key: found[refs[0]].props[key]}
                    for token in tokens
                    if token.casefold() != leaf.casefold()
                    and (scope := coerce(token, node.properties.get(leading[0]))) is not None
                ]
                if predicates and self._spend(result):
                    for rows in await self._graph.find_nodes_matching(label, predicates, 1):
                        for props in rows:
                            ref = self._ref(label, props)
                            if ref and ref not in scoped:
                                found[ref] = _Found(ref, props, 2.5, 0, origin="key")
                                scoped.append(ref)
            if scoped:
                for ref in refs:
                    if ref not in scoped:
                        del found[ref]
            else:
                raise AmbiguousSeedError(
                    [self._node_key(ref) for ref in refs], len(refs) > self._seed_limit
                )
        if words and not found and not resolved_given_group:
            # Precise references found nothing: match words, the rarer the stronger
            await self._word_seeds(words, found, given_refs, result)
        # Word matches far weaker than the best one are noise
        best_word = max((f.score for f in found.values() if f.origin == "word"), default=0.0)
        kept = [
            f
            for f in found.values()
            if f.origin != "word" or f.score >= best_word * self._seed_min_ratio
        ]
        ranked = sorted(
            kept, key=lambda f: (f.ref.label not in prefer, -f.score, f.ref.label, f.ref.key)
        )
        # Caller-given seeds are always kept, first
        return [*given, *ranked[: self._seed_limit]]

    def _texts(
        self, node_type: NodeType, props: dict[str, Any], fields: list[str] | None = None
    ) -> list[str]:
        texts: list[str] = []
        for field_name in self._search_fields(node_type) if fields is None else fields:
            value = props.get(field_name)
            if isinstance(value, str):
                texts.append(value.lower())
            elif isinstance(value, list):
                texts.extend(item.lower() for item in value if isinstance(item, str))
        return texts

    async def _label_searches(
        self, terms: list[str], limit: int, result: _Result
    ) -> AsyncIterator[tuple[str, list[tuple[dict[str, Any], int]]]]:
        # Some stores can read several label ranges in one round trip. Count
        # each label against the same logical budget as the sequential path.
        bulk = self._graph if isinstance(self._graph, GroupedLabelSearch) else None
        labels = list(self._seed_types)
        for start in range(0, len(labels), 4):
            group = labels[start : start + 4]
            fields = {
                label: self._search_fields(self._registry.node_types[label]) for label in group
            }
            prefetched = {}
            # Key matching may spend one additional read per label.
            if bulk is not None and self._max_calls - result.calls >= 2 * len(group):
                prefetched = await bulk.search_node_labels(fields, terms, limit)
            for label in group:
                if not self._spend(result):
                    return
                rows = (
                    prefetched[label]
                    if label in prefetched
                    else await self._graph.search_nodes(label, fields[label], terms, limit)
                )
                yield label, rows

    async def _key_seeds(
        self,
        terms: list[str],
        found: dict[NodeRef, _Found],
        given_refs: set[NodeRef],
        result: _Result,
    ) -> None:
        """Nodes matched by key-like tokens.

        A token that is some node's own most specific key (``v0.59.1`` for a
        release) names that node: other nodes that only mention it ("chore:
        prepare release v0.59.1") are not seeds for it.
        """
        # Per matched node: the terms its text holds, and whether one is its own key
        folded = [term.lower() for term in terms]
        matched: dict[NodeRef, tuple[set[str], bool]] = {}
        named: set[str] = set()
        async for label, rows in self._label_searches(folded, self._seed_limit + 1, result):
            node_type = self._registry.node_types[label]
            key = node_type.key[-1]
            exact_queries = [
                {key: value}
                for term in terms
                if (value := coerce(term, node_type.properties.get(key))) is not None
            ]
            crowded = len(rows) > self._seed_limit
            if crowded:
                result.truncated = True
            # A complete text search includes every exact string-key match. Read
            # the label again only if loose hits hide rows or keys are non-text.
            values = [condition[key] for condition in exact_queries]
            if crowded or any(not isinstance(value, str) for value in values):
                if values and self._spend(result):
                    groups = await self._graph.find_nodes_matching(
                        label, exact_queries, self._seed_limit + 1
                    )
                    exact_rows = [props for group in groups for props in group]
                else:
                    exact_rows = []
            else:
                exact_rows = [props for props, _ in rows if props.get(key) in values]
            for props in exact_rows:
                ref = self._ref(label, props)
                if ref:
                    named.add(str(props[key]).lower())
                    if ref not in given_refs:
                        found[ref] = _Found(ref, props, 2.0, 0, origin="key")
            for props, _hits in rows[: self._seed_limit]:
                match_ref = self._ref(label, props)
                if match_ref is None or match_ref in found or match_ref in given_refs:
                    continue
                own_key = str(props.get(node_type.key[-1], "")).lower()
                is_named = own_key in folded
                if is_named:
                    named.add(own_key)
                texts = self._texts(node_type, props)
                term_hits = {
                    term
                    for term in folded
                    if any(
                        re.search(r"(?<![\w])" + re.escape(term) + r"(?![\w])", text)
                        for text in texts
                    )
                }
                if not term_hits:
                    continue
                score = len(term_hits) / len(terms) + float(is_named)
                matched[match_ref] = (term_hits, is_named)
                found[match_ref] = _Found(match_ref, props, score, 0, origin="key")
        for match_ref, (terms_hit, is_named) in matched.items():
            if not is_named and terms_hit and terms_hit <= named:
                del found[match_ref]

    async def _pattern_seeds(
        self,
        text: str,
        found: dict[NodeRef, _Found],
        given_refs: set[NodeRef],
        result: _Result,
    ) -> None:
        """Nodes the question names by a pack's key pattern (``D-1``), looked up exactly."""
        for label, pattern in self._key_patterns:
            try:
                matches = list(pattern.finditer(text, timeout=MATCH_TIMEOUT_SECONDS))
            except TimeoutError:
                log.warning("key_pattern_timeout", type=label, pattern=pattern.pattern)
                continue
            tokens = list(dict.fromkeys(m.group(1) if m.groups() else m.group(0) for m in matches))
            if len(tokens) > self._max_terms:
                result.truncated = True
            node_type = self._registry.node_types[label]
            key_field = node_type.key[-1]
            for token in tokens[: self._max_terms]:
                value = coerce(token, node_type.properties.get(key_field))
                if value is None or not self._spend(result):
                    continue
                rows = await self._graph.find_nodes(label, {key_field: value}, self._seed_limit + 1)
                if len(rows) > self._seed_limit:
                    result.truncated = True
                for props in rows:
                    ref = self._ref(label, props)
                    if ref is not None and ref not in given_refs:
                        found[ref] = _Found(ref, props, 2.0, 0, origin="key")

    async def _word_seeds(
        self,
        words: list[str],
        found: dict[NodeRef, _Found],
        given_refs: set[NodeRef],
        result: _Result,
    ) -> None:
        """Nodes matched by words, each word weighted by its rarity.

        A word that most candidates of a type contain ("added", "support")
        says little; one few contain ("restoration") says much. Weights are
        inverse document frequencies over the candidates the searches return
        (up to the word scan limit per seed type), so a node's score is the
        share of the question's information it matches. In a type with a title among its
        text fields, a word found only in a prose field (``text``: a change's
        body) counts half as much as one in its title, key or list fields: a
        long body mentions much that the change is not about.
        """
        # Every candidate of every seed type, with how strongly it holds each word
        strengths: list[tuple[NodeRef, dict[str, Any], dict[str, float]]] = []
        async for label, rows in self._label_searches(words, self._word_scan_limit, result):
            node_type = self._registry.node_types[label]
            fields = self._search_fields(node_type)
            prose = [f for f in fields if node_type.properties.get(f) == "text"]
            named = [f for f in fields if f not in prose]
            # Only a type with a name among its text fields (a change's title) has
            # prose to discount; a decision's statement is all it has
            titled = any(
                node_type.properties.get(f) != "text" for f in node_type.definition.text_fields
            )
            prose_strength = _PROSE_STRENGTH if titled else 1.0
            if len(rows) >= self._word_scan_limit:
                result.truncated = True
            for props, _hits in rows:
                match_ref = self._ref(label, props)
                if match_ref is None or match_ref in found or match_ref in given_refs:
                    continue
                names = self._texts(node_type, props, named)
                bodies = self._texts(node_type, props, prose)
                strength: dict[str, float] = {}
                for word in words:
                    if any(word in x for x in names):
                        strength[word] = 1.0
                    elif any(word in x for x in bodies):
                        strength[word] = prose_strength
                if strength:
                    strengths.append((match_ref, props, strength))
        # Rarity over all candidates, so scores compare across types
        frequency = {w: sum(1 for _r, _p, hit in strengths if w in hit) for w in words}
        weight = {w: math.log(1 + (len(strengths) + 1) / (frequency[w] + 1)) for w in words}
        total = sum(weight.values())
        for match_ref, props, hit in strengths:
            score = sum(weight[w] * hit[w] for w in hit) / total
            found[match_ref] = _Found(match_ref, props, score, 0, origin="word")

    # -- traversal ------------------------------------------------------------------------

    def _node_key(self, ref: NodeRef) -> str:
        return ref.key if ref.key_property == "node_id" else f"{ref.label}:{ref.key}"

    def _row_ends(self, row: dict[str, Any]) -> tuple[NodeRef, NodeRef]:
        source = NodeRef(
            row["source_label"], str(row["source_key"]), self._key_prop(row["source_label"])
        )
        target = NodeRef(
            row["target_label"], str(row["target_key"]), self._key_prop(row["target_label"])
        )
        return source, target

    async def _traverse(
        self,
        result: _Result,
        weights: dict[str, float],
        direction: Direction,
        depth: int,
        max_nodes: int,
        second_hop: dict[str, float] | None = None,
    ) -> None:
        if not weights:
            return
        frontier = list(result.nodes.values())
        for level in range(1, depth + 1):
            if not frontier:
                break
            if level == 2 and second_hop is not None:
                weights = second_hop
            if not weights:
                break
            top = max(weights.values())
            edge_order = sorted(weights, key=lambda e: (-weights[e], e))
            rows = await self._neighbors_all(
                [f.ref for f in frontier], edge_order, direction, result
            )
            parents = {(f.ref.label, f.ref.key): f for f in frontier}
            reached: list[tuple[float, str, _Found, NodeRef, dict[str, Any], dict[str, Any]]] = []
            deferred_edges: list[dict[str, Any]] = []
            for row in rows:
                source, target = self._row_ends(row)
                near, far = (
                    (source, target) if (source.label, source.key) in parents else (target, source)
                )
                parent = parents.get((near.label, near.key))
                other = self._ref(far.label, row["node"])
                if parent is None or other is None:
                    continue
                if self._drifts(parent, row["edge_type"], near == source, far.label):
                    deferred_edges.append(row)
                    continue
                score = parent.score * weights.get(row["edge_type"], 0.0) / top
                reached.append((score, self._node_key(other), parent, other, row, row["node"]))
            next_frontier: list[_Found] = []
            # Most relevant first, so max_nodes keeps the best paths
            for score, key, _parent, other, row, props in sorted(
                reached, key=lambda item: (-item[0], item[1])
            ):
                existing = result.nodes.get(key)
                if existing is None:
                    if len(result.nodes) >= max_nodes:
                        result.truncated = True
                        continue
                    came_from_source = self._row_ends(row)[0] != other
                    existing = result.nodes[key] = _Found(
                        other,
                        props,
                        score,
                        level,
                        reason="proactive",
                        via=(row["edge_type"], "target" if came_from_source else "source"),
                        peer_step=other.label == _parent.ref.label,
                    )
                    next_frontier.append(existing)
                elif score > existing.score:
                    existing.score = score
                source, target = self._row_ends(row)
                edge_key = (self._node_key(source), self._node_key(target), row["edge_type"])
                result.edges[edge_key] = row["properties"]
            # Drift limits expansion, not topology among nodes already selected.
            # Attach after selection so same-level candidates are order independent.
            for row in deferred_edges:
                source, target = self._row_ends(row)
                source_key, target_key = self._node_key(source), self._node_key(target)
                if source_key in result.nodes and target_key in result.nodes:
                    result.edges[(source_key, target_key, row["edge_type"])] = row["properties"]
            frontier = next_frontier

    @staticmethod
    def _drifts(parent: _Found, edge_type: str, parent_is_source: bool, far_label: str) -> bool:
        """Whether a step from ``parent`` leaves the question for its neighbourhood.

        - Siblings: leaving a reached node through the edge type it was
          entered by, in the same role, reaches its co-members (PR #7 ->
          release -> PR #8; sharing a release says nothing about #7's ticket).
        - Peers: a step to a node of the same type (a story's epic, a
          decision's predecessor) is taken only from a seed, or to continue
          a chain of such steps; from a node merely reached on the way, it
          widens the answer to that node's family (PR #7 -> PAY-341 -> epic).
        """
        role = "source" if parent_is_source else "target"
        if parent.via == (edge_type, role):
            return True
        return parent.depth > 0 and far_label == parent.ref.label and not parent.peer_step

    def _key_prop(self, label: str) -> str:
        node_type = self._registry.node_types.get(label)
        return node_type.key_property if node_type else "node_id"

    # -- admission ---------------------------------------------------------------------------

    def _superseded_state(self, found: _Found) -> bool:
        """Whether the node's status is one its type's lifecycle calls superseded."""
        node_type = self._registry.node_types.get(found.ref.label)
        lifecycle = node_type.lifecycle if node_type else None
        return lifecycle is not None and found.props.get("status") in lifecycle.superseded_states

    async def _superseded(self, result: _Result, found: Iterable[_Found]) -> set[str]:
        """Of ``found``, the nodes in a superseded state, or that a node SUPERSEDES."""
        found = list(found)
        rows = await self._neighbors_all(
            [f.ref for f in found], [SUPERSEDES_EDGE], "in", result, mark_truncated=False
        )
        replaced = {self._node_key(self._row_ends(r)[1]) for r in rows}
        return replaced | {self._node_key(f.ref) for f in found if self._superseded_state(f)}

    @staticmethod
    def _untrusted(props: dict[str, Any]) -> bool:
        return props.get("source_trust") == "untrusted"

    @staticmethod
    def _corroborates(properties: dict[str, Any]) -> bool:
        """A link a trusted source declared (edges from before edge trust count as trusted)."""
        return (
            properties.get("source_trust") != "untrusted"
            and properties.get("link_status", "confirmed") == "confirmed"
        )

    async def _admit(self, result: _Result, intent: str | None, include_untrusted: bool) -> None:
        rules = artifact_admission_rules(self._registry)
        superseded_rule = rules.get("superseded_or_reversed")
        if superseded_rule is not None:
            keep_for = set(superseded_rule.get("include_for_intents") or [])
            label = superseded_rule.get("label_as") or "superseded"
            superseded = await self._superseded(result, result.nodes.values())
            for key, found in list(result.nodes.items()):
                if key in superseded:
                    if intent in keep_for:
                        found.reason = label
                    else:
                        del result.nodes[key]
        if "untrusted_uncorroborated" in rules:
            trusted = {k for k, f in result.nodes.items() if not self._untrusted(f.props)}
            corroborated = {
                end
                for (source, target, _type), props in result.edges.items()
                if self._corroborates(props)
                for end, other in ((source, target), (target, source))
                if other in trusted
            }
            for key, found in list(result.nodes.items()):
                if not self._untrusted(found.props) or key in corroborated:
                    continue
                if include_untrusted:
                    found.reason = "untrusted"
                elif found.origin != "given":
                    del result.nodes[key]
        result.edges = {
            k: v for k, v in result.edges.items() if k[0] in result.nodes and k[1] in result.nodes
        }

    # -- completeness --------------------------------------------------------------------------

    async def _missing_links(
        self,
        query: ArtifactQuery,
        weights: dict[str, float],
        result: _Result,
        depth: int,
    ) -> dict[str, int]:
        mentioned = self.mentioned_types(query.query)
        if not mentioned:
            return {}
        subject = mentioned[0]
        link = self._completeness_edge(subject, mentioned[1:], weights)
        if link is None:
            return {}
        edge_type, direction, related = link
        candidates = await self._completeness_scope(query, subject, edge_type, result, depth)

        # Admission: superseded and untrusted subjects are not reported
        superseded = await self._superseded(result, candidates)
        candidates = [
            c
            for c in candidates
            if self._node_key(c.ref) not in superseded
            and (query.include_untrusted or not self._untrusted(c.props))
        ]
        wanted = self._named_enum_values(query.query, related)
        rows = await self._neighbors_all(
            [c.ref for c in candidates], [edge_type], direction, result
        )
        status: dict[tuple[str, str], str] = {}
        candidate_keys = {(c.ref.label, c.ref.key) for c in candidates}
        for row in rows:
            source, target = self._row_ends(row)
            ends = [(source.label, source.key), (target.label, target.key)]
            for end, far in ((ends[0], ends[1]), (ends[1], ends[0])):
                if end not in candidate_keys or far == end:
                    continue
                if far[0] not in related:
                    continue
                link_status = row["properties"].get("link_status", "confirmed")
                if link_status == "rejected":
                    continue
                node = row["node"]
                if any(node.get(prop) not in values for prop, values in wanted.items()):
                    continue  # not the kind of item the question asks about
                confirmed = link_status == "confirmed" and not self._untrusted(node)
                if confirmed:
                    status[end] = "confirmed"
                else:
                    status.setdefault(end, "proposed_only")
        reports = dict.fromkeys(LINK_REPORTS, 0)
        result.nodes = {}
        result.edges = {}
        for candidate in candidates:
            report = status.get((candidate.ref.label, candidate.ref.key), "no_link")
            reports[report] += 1
            if report == "confirmed":
                continue
            if len(result.nodes) >= query.max_nodes:
                result.truncated = True
                continue
            candidate.reason = report
            result.nodes[self._node_key(candidate.ref)] = candidate
        return {f"completeness.{edge_type}.{k}": v for k, v in reports.items()}

    async def _completeness_scope(
        self, query: ArtifactQuery, subject: str, edge_type: str, result: _Result, depth: int
    ) -> list[_Found]:
        """The subject nodes the question is about."""
        seeds = list(result.nodes.values())
        of_subject = [f for f in seeds if f.ref.label == subject]
        others = [f for f in seeds if f.ref.label != subject]
        scope: dict[str, _Found] = {}
        if of_subject:
            # "under PAY-300": the seeds' descendants of the same type, else the seeds
            inner = [
                e
                for e in self._artifact_edges
                if e != edge_type and self._registry.allows(e, subject, subject)
            ]
            frontier = of_subject
            for _level in range(depth):
                rows = await self._neighbors_all([f.ref for f in frontier], inner, "out", result)
                frontier = []
                for row in rows:
                    child = self._ref(row["node_label"], row["node"])
                    key = self._node_key(child) if child else None
                    if child and child.label == subject and key not in scope:
                        scope[key] = _Found(child, row["node"], 1.0, _level + 1)  # type: ignore[index]
                        frontier.append(scope[key])  # type: ignore[index]
                if not frontier:
                    break
            if not scope:
                scope = {self._node_key(f.ref): f for f in of_subject}
        if others:
            # Subjects one artifact edge from the other seeds ("tickets shipped in #9")
            joins = [
                e
                for e in self._artifact_edges
                if e != edge_type
                and any(
                    self._registry.allows(e, f.ref.label, subject)
                    or self._registry.allows(e, subject, f.ref.label)
                    for f in others
                )
            ]
            rows = await self._neighbors_all([f.ref for f in others], joins, "both", result)
            for row in rows:
                node = self._ref(row["node_label"], row["node"])
                if node is not None and node.label == subject:
                    scope.setdefault(self._node_key(node), _Found(node, row["node"], 1.0, 1))
        if seeds:
            candidates = list(scope.values())
        elif query.seed_mode == "explicit":
            # Defense in depth: an explicit query must never become a global scan.
            candidates = []
        else:
            candidates = await self._all_of(subject, query.query, result)
        return self._in_named_states(subject, query.query, candidates)

    async def _all_of(self, subject: str, text: str, result: _Result) -> list[_Found]:
        """Every node of the subject type (in the named states), up to the scan limit."""
        states = self._named_states(subject, text)
        filters: list[dict[str, Any]] = [{"status": s} for s in states] or [{}]
        found: list[_Found] = []
        for equals in filters:
            if not self._spend(result):
                break
            rows = await self._graph.find_nodes(subject, equals, self._scan_limit)
            if len(rows) >= self._scan_limit:
                result.truncated = True
            found += [
                _Found(ref, props, 1.0, 0) for props in rows if (ref := self._ref(subject, props))
            ]
        return found

    def _named_states(self, subject: str, text: str) -> list[str]:
        lifecycle = self._registry.node_type(subject).lifecycle
        if lifecycle is None:
            return []
        lowered = text.lower()
        return [
            state
            for state in lifecycle.states
            if re.search(r"\b" + re.escape(state.replace("_", " ")) + r"\b", lowered)
        ]

    def _in_named_states(self, subject: str, text: str, found: list[_Found]) -> list[_Found]:
        """States the question names ("merged changes") narrow the subjects."""
        states = self._named_states(subject, text)
        return [f for f in found if f.props.get("status") in states] if states else found

    def _named_enum_values(self, text: str, related: set[str]) -> dict[str, set[str]]:
        """Enum values of the related types the question names ("approving" -> approved)."""
        stems = {_stem(w) for w in _WORD.findall(text.lower())}
        wanted: dict[str, set[str]] = {}
        for type_name in related:
            for prop, spec in self._registry.node_type(type_name).properties.items():
                if not isinstance(spec, EnumSpec):
                    continue
                named = {value for value in spec.enum if _stem(value.lower()) in stems}
                if named:
                    wanted.setdefault(prop, set()).update(named)
        return wanted

    def _completeness_edge(
        self, subject: str, related: list[str], weights: dict[str, float]
    ) -> tuple[str, Direction, set[str]] | None:
        """The strongest weighted edge joining the subject type to a related type.

        Returns the edge, the direction to read it from the subject (both
        when the edge allows either), and the types at its other end.
        """
        options: list[tuple[float, int, str, Direction, set[str]]] = []
        for edge_type, weight in weights.items():
            edge = self._registry.edge_type(edge_type)
            candidates = related or sorted(edge.from_types | edge.to_types)
            for rank, other in enumerate(candidates):
                inbound = self._registry.allows(edge_type, other, subject)
                outbound = self._registry.allows(edge_type, subject, other)
                if not (inbound or outbound):
                    continue
                direction: Direction = (
                    "both" if inbound and outbound else ("in" if inbound else "out")
                )
                ends = {
                    t
                    for t in (related or self._registry.node_types)
                    if self._registry.allows(edge_type, t, subject)
                    or self._registry.allows(edge_type, subject, t)
                }
                options.append((weight, -rank if related else 0, edge_type, direction, ends))
                break
        if not options:
            return None
        _weight, _rank, edge_type, direction, ends = max(options, key=lambda o: (o[0], o[1], o[2]))
        return edge_type, direction, ends

    # -- output --------------------------------------------------------------------------------

    async def _attach_provenance(self, result: _Result) -> None:
        refs = [f.ref for f in result.nodes.values()]
        if not refs:
            return
        # One read, and the graph picks the newest event: a record's source events
        # are keyed by event id, so the first few in key order say nothing about time.
        sourced = [
            ref for ref in refs if self._registry.allows(PROVENANCE_EDGE, ref.label, "Event")
        ]
        newest: dict[tuple[str, str], dict[str, Any]] = {}
        if sourced and self._spend(result):
            for row in await self._graph.newest_neighbors(
                sourced, PROVENANCE_EDGE, "out", "Event", "occurred_at", self._scan_limit
            ):
                if row["node"] is not None:
                    newest[(row["source_label"], str(row["source_key"]))] = row["node"]
                if not row["complete"]:
                    # More source events than were compared: a newer one may exist.
                    result.truncated = True
        for found in result.nodes.values():
            if found.ref.label == "Event":
                newest.setdefault((found.ref.label, found.ref.key), found.props)
            event = newest.get((found.ref.label, found.ref.key))
            if event is not None:
                found.props = {**found.props, "_provenance": event}

    def _provenance(self, event: dict[str, Any]) -> Provenance | None:
        try:
            occurred = event.get("occurred_at")
            return Provenance(
                event_id=str(event["event_id"]),
                global_position=str(event.get("global_position", "")),
                source=self._provenance_source,
                occurred_at=occurred
                if isinstance(occurred, datetime)
                else datetime.fromisoformat(str(occurred).replace("Z", "+00:00")),
                session_id=str(event.get("session_id", "")),
                agent_id=str(event.get("agent_id", "")),
                trace_id=str(event.get("trace_id", "")),
            )
        except (KeyError, ValueError):
            return None

    def _event_time(self, found: _Found) -> float:
        event = found.props.get("_provenance")
        provenance = self._provenance(event) if isinstance(event, dict) else None
        return provenance.occurred_at.timestamp() if provenance else float("-inf")

    def _atlas(
        self,
        result: _Result,
        intents: dict[str, float],
        seeds: list[_Found],
        query: ArtifactQuery,
        depth: int,
        reports: dict[str, int],
        started: float,
        latest_targets: set[str],
    ) -> AtlasResponse:
        nodes: dict[str, AtlasNode] = {}
        temporal = re.search(r"\b(?:latest|most recent|after)\b", query.query, re.I)

        def output_order(item: tuple[str, _Found]) -> tuple[float, float, float]:
            _, found = item
            if latest_targets:
                if not found.depth:
                    return 0, 0, -found.score
                if found.ref.label in latest_targets:
                    return 1, -self._event_time(found), -found.score
                return 2, -found.score, 0
            timestamp = self._event_time(found) if temporal and found.depth else float("-inf")
            return -found.score, int(bool(temporal) and found.depth > 0), -timestamp

        for key, found in sorted(result.nodes.items(), key=output_order):
            attributes = {
                k: v for k, v in found.props.items() if k not in ("embedding", "_provenance")
            }
            event = found.props.get("_provenance")
            nodes[key] = AtlasNode(
                node_id=key,
                node_type=found.ref.label,
                attributes=attributes,
                provenance=self._provenance(event) if isinstance(event, dict) else None,
                scores=NodeScores(relevance_score=round(found.score, 4)),
                retrieval_reason=found.reason,
            )
        edges = [
            AtlasEdge(source=source, target=target, edge_type=edge_type, properties=props)
            for (source, target, edge_type), props in sorted(result.edges.items())
        ]
        return AtlasResponse(
            nodes=nodes,
            edges=edges,
            meta=QueryMeta(
                query_ms=int((time.monotonic() - started) * 1000),
                nodes_returned=len(nodes),
                truncated=result.truncated,
                inferred_intents=intents,
                intent_override=query.intent,
                seed_nodes=[self._node_key(s.ref) for s in seeds],
                seed_strategy="explicit_seeds"
                if query.seed_mode == "explicit"
                else "artifact_seeds",
                retrieval_channels=reports,
                capacity=QueryCapacity(
                    max_nodes=query.max_nodes, used_nodes=len(nodes), max_depth=depth
                ),
                eval_pending=sorted(query.exclude_packs),
            ),
        )
