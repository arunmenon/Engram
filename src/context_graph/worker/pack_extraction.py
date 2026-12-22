"""Pack extraction consumer: LLM proposals from prose events (ADR-0018 phase 3).

For each event a pack names as an extraction source, this consumer:

1. takes the prose from the payload (``event_text``);
2. finds existing items the text may link to: the nodes the pack's
   projection rules make from this same event, and nodes of the proposable
   links' target types that share words with the text;
3. asks the model with the pack's generated prompt;
4. checks the answer against the profile (``ExtractionProfile.plan``) and
   writes what passes through the ``PackGraph`` port.

Its own consumer group (``CG_CONSUMER_GROUP_PACK_EXTRACTION``), so model
latency never holds back projection. A failed model call raises, so the
event is retried and, after ``CG_CONSUMER_MAX_RETRIES``, dead-lettered. An
answer that is not JSON is logged and acknowledged: asking again would
cost a model call for the same answer.

Known limits: links to nodes the projection consumer has not written yet
are dropped by ``upsert_edges`` (both endpoints must exist), and a proposal
never fills in a node that already exists, stubs included.

Backend-neutral: uses only the ``EventLog``, ``Subscription`` and
``PackGraph`` ports.
"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Any

import structlog

from context_graph.domain.models import Event
from context_graph.domain.pack_extraction import (
    ExtractionAnswerError,
    KnownItem,
    event_text,
    parse_answer,
)
from context_graph.ports.errors import RuntimeFencedError
from context_graph.ports.event_log import AcceptedRecordReader
from context_graph.ports.pack_graph import AtomicExtraction
from context_graph.prompt_audit import (
    PromptAuthority,
    PromptDispatch,
    PromptOutcome,
    dispatch_scope,
)
from context_graph.worker.consumer import BaseConsumer
from context_graph.worker.pack_projection import apply_plan

if TYPE_CHECKING:
    from collections.abc import Callable, Collection

    from context_graph.domain.pack_extraction import ExtractionProfile, ExtractionResult
    from context_graph.domain.pack_projection import PackProjector
    from context_graph.domain.prompt_revision import PromptRevision
    from context_graph.domain.source_trust import VerifiedSourceProvenance
    from context_graph.ports.event_log import EventLog
    from context_graph.ports.extraction import TextGenerator
    from context_graph.ports.pack_graph import PackGraph
    from context_graph.ports.subscription import Subscription
    from context_graph.settings import Settings

log = structlog.get_logger(__name__)

WORD = re.compile(r"[a-z0-9][a-z0-9_.\-/]{3,}")
# Properties shown as a known item's label, first present wins
LABEL_FIELDS = ("title", "statement", "name", "catalog_name", "display_name", "body")


class ModelUnavailableError(RuntimeError):
    """The model returned nothing; the event is retried."""


def search_terms(text: str, limit: int) -> list[str]:
    """Distinct words of the text, longest first (the most specific), at most ``limit``."""
    words = sorted(set(WORD.findall(text.lower())), key=lambda w: (-len(w), w))
    return words[:limit]


def _label(node: dict[str, Any], length: int) -> str:
    for name in LABEL_FIELDS:
        value = node.get(name)
        if isinstance(value, str) and value.strip():
            return value.strip().replace("\n", " ")[:length]
    return ""


def _proposal_reason(result: ExtractionResult) -> str:
    if result.rejected:
        return "rejected_proposals"
    return "applied" if result.accepted_nodes or result.accepted_links else "no_proposals"


class PackExtractionConsumer(BaseConsumer):
    def __init__(
        self,
        subscription: Subscription,
        event_log: EventLog,
        graph: PackGraph,
        profiles: list[ExtractionProfile],
        projector: PackProjector,
        model: TextGenerator,
        settings: Settings,
        *,
        prompt_revision: PromptRevision | None = None,
        prompt_digest: str | None = None,
        prompt_authority: PromptAuthority | None = None,
        pack_selector: Callable[[Event], Collection[str] | None] | None = None,
    ) -> None:
        super().__init__(
            subscription,
            block_timeout_ms=settings.consumer.block_timeout_ms,
            max_retries=settings.consumer.max_retries,
        )
        self._event_log = event_log
        self._graph = graph
        self._profiles = profiles
        self._projector = projector
        self._model = model
        self._prompt_revision = prompt_revision
        self._prompt_digest = prompt_digest
        self._prompt_authority = prompt_authority
        self._atomic = (
            prompt_authority is not None
            and prompt_revision is not None
            and any(step.step == "extraction" for step in prompt_revision.steps)
        )
        if self._atomic and not isinstance(graph, AtomicExtraction):
            raise RuntimeFencedError("Bound extraction requires atomic graph writes")
        # Names of the packs worth asking about an event, or None for all of
        # them. Without a selector every pack that lists the event type is asked.
        self._pack_selector = pack_selector
        if (
            getattr(event_log, "requires_source_provenance", False) is True
            and projector.requires_provenance is not True
        ):
            raise RuntimeFencedError("Bound ledger requires authenticated extraction policy")
        if projector.requires_provenance is True and not isinstance(
            event_log, AcceptedRecordReader
        ):
            raise RuntimeFencedError("Bound extraction requires an accepted-record reader")
        self._known_limit = settings.ontology.extraction_known_limit
        self._search_terms = settings.ontology.extraction_search_terms
        self._lookup_limit = settings.ontology.lookup_limit
        self._label_chars = settings.ontology.extraction_label_chars
        self._context_events = settings.ontology.extraction_context_events
        self._context_chars = settings.ontology.extraction_context_chars
        self._context_event_chars = settings.ontology.extraction_context_event_chars
        self._require_stated = settings.ontology.extraction_require_stated

    async def process_message(self, entry_id: str, data: dict[str, str]) -> None:
        event_id = data.get("event_id")
        if event_id is None:
            return
        provenance = None
        document: dict[str, Any] | None
        if self._projector.requires_provenance is True:
            assert isinstance(self._event_log, AcceptedRecordReader)
            records = await self._event_log.get_accepted_records([event_id])
            if len(records) != 1 or records[0].document is None:
                raise RuntimeFencedError("Expected one accepted extraction record")
            document, provenance = records[0].document, records[0].provenance
            if str(document.get("event_id")) != event_id:
                raise RuntimeFencedError("Extraction record does not match delivery")
        else:
            (document,) = await self._event_log.get_documents([event_id])
        if document is None:
            log.warning("pack_extraction_event_missing", event_id=event_id, entry_id=entry_id)
            return
        event = Event.model_validate(document, strict=False)
        self._projector.source_trusted(event, document, provenance)
        handling = [profile for profile in self._profiles if profile.handles(event.event_type)]
        selected = self._pack_selector(event) if self._pack_selector is not None else None
        applicable = [
            profile for profile in handling if selected is None or profile.pack_name in selected
        ]
        if not applicable:
            reason = "no_profile" if not handling else "not_selected"
            PromptOutcome("extraction", "skipped", reason, self._prompt_digest).emit()
        context = await self._exchange_context(event) if applicable else ""
        answered = await self._answered_text(event) if applicable else ""
        if not self._atomic:
            for profile in applicable:
                await self._extract(profile, event, document, provenance, context, answered)
            return
        assert isinstance(self._graph, AtomicExtraction) and self._prompt_authority is not None
        pending: list[tuple[str, ExtractionResult]] = []
        try:
            for profile in applicable:
                result = await self._extract(
                    profile, event, document, provenance, context, answered
                )
                if result is not None:
                    pending.append((profile.pack_name, result))
            if not pending:
                return
            await self._prompt_authority.require(PromptDispatch("extraction", self._prompt_digest))
        except Exception:
            for pack, _ in pending:
                PromptOutcome(
                    "extraction", "error", "batch_aborted", self._prompt_digest, pack
                ).emit()
            raise
        try:
            counts = await self._graph.apply_extraction(
                [node for _, result in pending for node in result.plan.nodes],
                [edge for _, result in pending for edge in result.plan.edges],
            )
        except Exception:
            for pack, _ in pending:
                PromptOutcome(
                    "extraction", "error", "write_failed", self._prompt_digest, pack
                ).emit()
            raise
        for pack, result in pending:
            PromptOutcome(
                "extraction", "generated", _proposal_reason(result), self._prompt_digest, pack
            ).emit()
        log.info("pack_extraction_committed", event_id=event_id, **counts)

    async def _answered_text(self, event: Event) -> str:
        """The text of the event this one answers (its parent): a result's call."""
        if (
            not self._require_stated
            or self._context_events <= 0
            or event.parent_event_id is None
            or self._projector.requires_provenance is True
        ):
            return ""
        (parent,) = await self._event_log.get_documents([str(event.parent_event_id)])
        return event_text(parent, self._context_event_chars) if parent is not None else ""

    async def _exchange_context(self, event: Event) -> str:
        """The text of the earlier events of this event's exchange, oldest first.

        The exchange starts at the event this one descends from by
        ``parent_event_id``; an event without a parent has no context. Read from
        the ledger only, so the same ledger always gives the same prompt.
        """
        if (
            self._context_events <= 0
            or event.parent_event_id is None
            or self._projector.requires_provenance is True
        ):
            # TODO: read context through the accepted-record reader for bound ledgers
            return ""
        session_ids = await self._event_log.read_session_ids(event.session_id)
        event_id = str(event.event_id)
        if event_id not in session_ids:
            return ""
        index = session_ids.index(event_id)
        window = session_ids[max(0, index - self._context_events) : index]
        documents = [
            document
            for document in await self._event_log.get_documents(window)
            if document is not None
        ]
        parent_of = {str(d.get("event_id")): d.get("parent_event_id") for d in documents}
        root = str(event.parent_event_id)
        while parent_of.get(root) is not None and str(parent_of[root]) in parent_of:
            root = str(parent_of[root])
        if root not in parent_of:
            return ""
        start = next(i for i, d in enumerate(documents) if str(d.get("event_id")) == root)
        parts = [
            text
            for document in documents[start:]
            if (text := event_text(document, self._context_event_chars))
        ]
        # keep the most recent events when the exchange is longer than the budget
        kept: list[str] = []
        total = 0
        for part in reversed(parts):
            if total + len(part) > self._context_chars:
                break
            kept.append(part)
            total += len(part)
        return "\n---\n".join(reversed(kept))

    async def _extract(
        self,
        profile: ExtractionProfile,
        event: Event,
        document: dict[str, Any],
        provenance: VerifiedSourceProvenance | None = None,
        context: str = "",
        answered: str = "",
    ) -> ExtractionResult | None:
        text = event_text(document, profile.max_text_chars)
        if not text:
            PromptOutcome(
                "extraction", "skipped", "no_text", self._prompt_digest, profile.pack_name
            ).emit()
            return None
        known = await self._known_items(profile, event, document, text, provenance)
        prompt = profile.prompt(text, known, context)
        if self._prompt_revision is not None:
            prompt = self._prompt_revision.render("extraction", prompt, pack=profile.pack_name)
        dispatch = PromptDispatch("extraction", self._prompt_digest, profile.pack_name)
        if self._prompt_authority:
            await self._prompt_authority.require(dispatch)
        try:
            with dispatch_scope(dispatch):
                answer = await self._model.generate_text(prompt)
        except Exception:
            PromptOutcome(
                "extraction", "error", "request_failed", self._prompt_digest, profile.pack_name
            ).emit()
            raise
        if self._prompt_authority:
            await self._prompt_authority.require(dispatch)
        if answer is None:
            PromptOutcome(
                "extraction", "error", "no_response", self._prompt_digest, profile.pack_name
            ).emit()
            raise ModelUnavailableError(f"no answer for event {event.event_id}")
        try:
            raw = parse_answer(answer)
        except ExtractionAnswerError:
            PromptOutcome(
                "extraction", "error", "invalid_response", self._prompt_digest, profile.pack_name
            ).emit()
            log.warning(
                "pack_extraction_answer_invalid",
                event_id=str(event.event_id),
                pack=profile.pack_name,
            )
            if self._atomic:
                raise ExtractionAnswerError("Invalid extraction response") from None
            return None
        result = profile.plan(
            raw,
            event,
            trusted=self._projector.source_trusted(event, document, provenance),
            known=known,
            text=f"{context}\n{text}",
            # a result and the call it answers state one thing between them
            stated_in=f"{answered}\n{text}" if self._require_stated else None,
        )
        if self._atomic:
            if result.rejected or result.plan.states or result.plan.lookups:
                PromptOutcome(
                    "extraction",
                    "error",
                    "rejected_proposals",
                    self._prompt_digest,
                    profile.pack_name,
                ).emit()
                raise ExtractionAnswerError("Extraction proposal rejected")
            return result
        if self._prompt_authority:
            await self._prompt_authority.require(dispatch)
        try:
            written = await apply_plan(self._graph, result.plan, self._lookup_limit)
        except Exception:
            PromptOutcome(
                "extraction", "error", "write_failed", self._prompt_digest, profile.pack_name
            ).emit()
            raise
        PromptOutcome(
            "extraction",
            "error" if result.rejected else "generated",
            _proposal_reason(result),
            self._prompt_digest,
            profile.pack_name,
        ).emit()
        log.info(
            "pack_extraction_applied",
            event_id=str(event.event_id),
            pack=profile.pack_name,
            nodes=result.accepted_nodes,
            links=result.accepted_links,
            edges_written=written,
            rejected_count=len(result.rejected),
        )
        return None

    async def _known_items(
        self,
        profile: ExtractionProfile,
        event: Event,
        document: dict[str, Any],
        text: str,
        provenance: VerifiedSourceProvenance | None = None,
    ) -> list[KnownItem]:
        """Items the text may link to: this event's own nodes, then word matches."""
        known: dict[str, KnownItem] = {}
        own = self._projector.plan(event, document, provenance=provenance).nodes
        refs = [write.ref for write in own if write.ref.key_property == "node_id"]
        found = await self._graph.get_nodes(refs) if refs else {}
        for ref, node in found.items():
            known.setdefault(
                ref.key, KnownItem(ref.key, ref.label, _label(node, self._label_chars))
            )
        terms = search_terms(text, self._search_terms)
        targets = set().union(*profile.link_targets().values()) if profile.edges else set()
        registry = self._projector.registry
        # A link-only override can require both endpoints from the graph.
        # Keep inherited prompts on the original target-only search.
        if self._prompt_revision and any(
            step.step == "extraction" and step.pack == profile.pack_name
            for step in self._prompt_revision.steps
        ):
            for edge, ends in profile.link_targets().items():
                targets.update(
                    label
                    for label in registry.node_types
                    if any(registry.allows(edge, label, end) for end in ends)
                )
        for label in sorted(targets):
            if len(known) >= self._known_limit or not terms:
                break
            node_type = registry.node_types[label]
            if node_type.key_property != "node_id" or label in profile.nodes:
                continue  # today's types and the proposable types are not offered by search
            fields = node_type.definition.text_fields or [
                name for name in node_type.key if name in node_type.properties
            ]
            rows = await self._graph.search_nodes(
                label, fields, terms, self._known_limit - len(known)
            )
            for node, _matched in rows:
                node_id = node.get("node_id")
                if isinstance(node_id, str):
                    known.setdefault(
                        node_id, KnownItem(node_id, label, _label(node, self._label_chars))
                    )
        return list(known.values())[: self._known_limit]
