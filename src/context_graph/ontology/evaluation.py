"""Pack evaluation sets: the gate for retrieval weights (ADR-0018 decisions 8 and 10).

A pack that adds retrieval intents ships, or its operator writes, an
evaluation set ``<pack>.eval.yaml`` (in ``CG_ONTOLOGY_PACK_DIRS`` or next to
the built-in packs). The questions are about that deployment's data:

    pack: pdlc
    min_f1: 0.8                 # mean F1 the set must reach
    questions:
      - id: untested-requirements
        query: Which requirements have no tests?
        expected: ["Requirement:refunds|R2"]
        # optional: how an agent reads the answer
        answer: {node_type: Requirement, reasons: [no_link]}
        # optional: what the caller passes
        intent: completeness
        seed_node_ids: []
        seed_mode: discover   # explicit requires every selected starting entity to resolve

Each question runs through ``ArtifactRetriever`` on the graph under test.
The answer is the response's node ids, narrowed by ``answer`` when given,
and is scored by F1 against ``expected``. The set passes when the mean F1
reaches ``min_f1`` and no question has an execution error.

Quote questions that contain ``#``: YAML reads `` #`` and what follows as a
comment, so the loader refuses an unquoted one.

A blue/green rebuild (``python -m context_graph.ontology rebuild``) runs
the sets of every active pack with intents on the new graph before it is
switched to; a pack with intents and no set fails the gate.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    SerializerFunctionWrapHandler,
    ValidationError,
    model_serializer,
)

from context_graph.domain.ontology import OPEN_PACKS, OntologyError
from context_graph.domain.pack_intents import RegistryIntents
from context_graph.ontology.loader import find_eval_set, load_yaml
from context_graph.retrieval.artifacts import (
    ArtifactQuery,
    UnresolvedSeedsError,
    evaluation_reasons,
)

if TYPE_CHECKING:
    from pathlib import Path

    from context_graph.domain.models import AtlasResponse
    from context_graph.domain.ontology import OntologyRegistry
    from context_graph.retrieval.artifacts import ArtifactRetriever


DEFAULT_MIN_F1 = 0.8


class AnswerReading(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    node_type: str | None = None
    reasons: list[str] = Field(default_factory=list)


class EvalQuestion(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    id: str
    query: str = Field(min_length=1)
    expected: list[str]
    answer: AnswerReading = Field(default_factory=AnswerReading)
    intent: str | None = None
    # A curated task id, in place of ``intent``
    task: str | None = None
    seed_node_ids: list[str] = Field(default_factory=list)
    seed_mode: Literal["discover", "explicit"] = "discover"

    @model_serializer(mode="wrap")
    def _without_unset_task(self, handler: SerializerFunctionWrapHandler) -> dict[str, Any]:
        """A set that names no task keeps the digest recorded before tasks existed."""
        dumped: dict[str, Any] = handler(self)
        if dumped.get("task") is None:
            dumped.pop("task", None)
        return dumped


class EvalSet(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    pack: str
    min_f1: float = Field(default=DEFAULT_MIN_F1, ge=0.0, le=1.0)
    questions: list[EvalQuestion] = Field(min_length=1)


@dataclass
class QuestionResult:
    id: str
    f1: float
    found: list[str]
    expected: list[str]
    error: str | None = None
    source_events: list[str] = field(default_factory=list)


@dataclass
class EvalReport:
    pack: str
    min_f1: float
    mean_f1: float = 0.0
    results: list[QuestionResult] = field(default_factory=list)
    problem: str | None = None
    ontology_version: str | None = None
    definition_sha256: str | None = None
    max_nodes: int | None = None

    @property
    def passed(self) -> bool:
        return (
            bool(self.results)
            and self.problem is None
            and not any(result.error is not None for result in self.results)
            and self.mean_f1 >= self.min_f1
        )

    def as_dict(self) -> dict[str, Any]:
        return {
            "pack": self.pack,
            "passed": self.passed,
            "mean_f1": round(self.mean_f1, 4),
            "min_f1": self.min_f1,
            "problem": self.problem,
            "ontology_version": self.ontology_version,
            "definition_sha256": self.definition_sha256,
            "max_nodes": self.max_nodes,
            "below_default_threshold": 0 < self.min_f1 < DEFAULT_MIN_F1,
            "questions": [
                {
                    "id": r.id,
                    "f1": round(r.f1, 4),
                    "found": r.found,
                    "expected": r.expected,
                    "error": r.error,
                    "source_events": r.source_events,
                }
                for r in self.results
            ],
        }


def f1_score(found: set[str], expected: set[str]) -> float:
    """F1 of a found set against the expected one; two empty sets agree."""
    if not found and not expected:
        return 1.0
    hit = len(found & expected)
    if hit == 0:
        return 0.0
    precision, recall = hit / len(found), hit / len(expected)
    return 2 * precision * recall / (precision + recall)


# An unquoted question with " #" in it: YAML reads the rest as a comment
# ("What does PR #7 do?" loads as "What does PR"), so the set must quote it
_UNQUOTED_HASH = re.compile(r"^\s*(?:-\s+)?query:\s*[^\s\"'].*\s#", re.MULTILINE)


def load_eval_set(path: Path) -> EvalSet:
    text = path.read_text(encoding="utf-8")
    cut = [
        f"{path}:{text.count(chr(10), 0, m.start()) + 1}: quote this query; "
        "YAML reads ' #' and what follows as a comment"
        for m in _UNQUOTED_HASH.finditer(text)
    ]
    if cut:
        raise OntologyError(cut)
    data = load_yaml(text, str(path))
    try:
        return EvalSet.model_validate(data)
    except ValidationError as exc:
        raise OntologyError(
            [f"{path}: {'.'.join(str(p) for p in e['loc'])}: {e['msg']}" for e in exc.errors()]
        ) from exc


def packs_needing_eval(registry: OntologyRegistry) -> list[str]:
    """Active packs, beyond today's, that declare retrieval intents or active curated tasks."""
    return [
        p.name for p in registry.packs if p.name not in OPEN_PACKS and p.retrieval.offers_questions
    ]


def _reading(response: AtlasResponse, reading: AnswerReading) -> set[str]:
    return {
        key
        for key, node in response.nodes.items()
        if (reading.node_type is None or node.node_type == reading.node_type)
        and (not reading.reasons or node.retrieval_reason in reading.reasons)
    }


def _selector_error(question: EvalQuestion, registry: OntologyRegistry) -> str | None:
    if question.task is not None and question.intent is not None:
        return "give an intent or a task, not both"
    catalogue = RegistryIntents.for_artifacts(registry)
    if question.intent and question.intent not in catalogue.names:
        return f"Unsupported artifact intent: {question.intent}"
    if question.task is not None and question.task not in catalogue.tasks:
        return f"Unsupported task: {question.task}"
    reading = question.answer
    if reading.node_type is not None and reading.node_type not in registry.node_types:
        return f"Unknown answer node type: {reading.node_type}"
    reasons = evaluation_reasons(registry, question.task or question.intent)
    unknown = sorted(set(reading.reasons) - reasons)
    return f"Unknown answer reasons: {', '.join(unknown)}" if unknown else None


async def run_eval_set(
    eval_set: EvalSet, retriever: ArtifactRetriever, *, max_nodes: int
) -> EvalReport:
    report = EvalReport(eval_set.pack, eval_set.min_f1)
    definition = json.dumps(eval_set.model_dump(mode="json"), sort_keys=True, separators=(",", ":"))
    report.definition_sha256 = hashlib.sha256(definition.encode()).hexdigest()
    report.ontology_version = retriever.registry.version
    report.max_nodes = max_nodes
    if eval_set.pack not in {p.name for p in retriever.registry.packs}:
        report.problem = f"Pack outside the evaluated composition: {eval_set.pack}"
        return report
    if eval_set.min_f1 == 0:
        report.problem = "Weak evaluation threshold: zero accepts completely wrong answers"
    for question in eval_set.questions:
        if problem := _selector_error(question, retriever.registry):
            report.results.append(
                QuestionResult(question.id, 0.0, [], sorted(question.expected), error=problem)
            )
            continue
        try:
            response = await retriever.retrieve(
                ArtifactQuery(
                    question.query,
                    seed_node_ids=tuple(question.seed_node_ids),
                    seed_mode=question.seed_mode,
                    intent=question.intent,
                    task=question.task,
                    max_nodes=max_nodes,
                )
            )
        except UnresolvedSeedsError as exc:
            report.results.append(
                QuestionResult(question.id, 0.0, [], sorted(question.expected), error=str(exc))
            )
            continue
        found = _reading(response, question.answer)
        source_events = sorted(
            {node.provenance.event_id for node in response.nodes.values() if node.provenance}
        )
        report.results.append(
            QuestionResult(
                question.id,
                f1_score(found, set(question.expected)),
                sorted(found),
                sorted(question.expected),
                source_events=source_events,
                error="Incomplete retrieval result"
                if response.meta.truncated or response.pagination.has_more
                else None,
            )
        )
    report.mean_f1 = sum(r.f1 for r in report.results) / len(report.results)
    return report


def check_eval_sets(registry: OntologyRegistry, search_dirs: list[Path]) -> None:
    """Every pack that needs an evaluation set has one that loads; else OntologyError."""
    problems = []
    for name in packs_needing_eval(registry):
        path = find_eval_set(name, search_dirs)
        if path is None:
            problems.append(f"no evaluation set {name}.eval.yaml")
            continue
        try:
            eval_set = load_eval_set(path)
        except OntologyError as exc:
            problems.extend(exc.problems)
            continue
        if eval_set.min_f1 == 0:
            problems.append(f"{path}: zero pass threshold provides no evidence")
        for question in eval_set.questions:
            if problem := _selector_error(question, registry):
                problems.append(f"{path}: {question.id}: {problem}")
        if eval_set.pack != name:
            problems.append(f"{path} is for pack {eval_set.pack}")
    if problems:
        raise OntologyError(problems)


async def run_gate(
    registry: OntologyRegistry,
    retriever: ArtifactRetriever,
    search_dirs: list[Path],
    *,
    max_nodes: int,
) -> list[EvalReport]:
    """The evaluation set of every pack that needs one; a missing set is a failed report."""
    reports = []
    for name in packs_needing_eval(registry):
        path = find_eval_set(name, search_dirs)
        if path is None:
            reports.append(EvalReport(name, 1.0, problem=f"no evaluation set {name}.eval.yaml"))
            continue
        try:
            eval_set = load_eval_set(path)
        except OntologyError as exc:
            reports.append(EvalReport(name, 1.0, problem="; ".join(exc.problems)))
            continue
        if eval_set.pack != name:
            reports.append(EvalReport(name, 1.0, problem=f"{path} is for pack {eval_set.pack}"))
            continue
        reports.append(await run_eval_set(eval_set, retriever, max_nodes=max_nodes))
    return reports
