"""Draft-local context for business choices, separate from the evaluation oracle."""

from __future__ import annotations

import re
from typing import Any

from context_graph.workbench.authoring import samples
from context_graph.workbench.engine import digest
from context_graph.workbench.models import Content, Decision, Proposal


def record_answers(record: dict[str, Any], incoming: dict[str, Any]) -> None:
    """Keep a question's meaning beyond the one proposal in which it appeared.

    The operator's answer stays in content.decisions. Never retain the old
    proposal as a shortcut: it may contain excerpts from deleted documents.
    """
    old = record["content"]
    history = record.setdefault("resolved_decisions", {})
    active = incoming["decisions"]
    sources = {s["id"]: digest(s) for s in incoming["sources"]}
    changed_domain = any(old[k] != incoming[k] for k in ("scope", "roots", "existing_packs"))
    for key, item in list(history.items()):
        if key in active and active[key] != old["decisions"].get(key):
            item["revision"] = record["revision"] + 1
        if (
            key not in active
            or changed_domain
            or item["scope"] != incoming["scope"]
            or any(sources.get(k) != v for k, v in item["sources"].items())
        ):
            if key in active:
                # Keep the operator's own words locally for recovery, but never
                # attach an orphaned yes/no to a new domain or deleted source.
                record.setdefault("withdrawn_answers", {})[key] = active.pop(key)
            del history[key]
    if record.get("proposal_stale") or changed_domain:
        return
    # A question may paraphrase any source in the proposal. Only send it
    # when all of that revision's sources remain, including after an append.
    basis = {s["id"]: digest(s) for s in old["sources"]}
    if not basis.items() <= sources.items():
        return
    for decision in (record.get("proposal") or {}).get("decisions", []):
        key = decision["id"]
        if key in active and old["decisions"].get(key) != active[key]:
            history[key] = {
                "question": decision["question"],
                "effect": decision["effect"],
                "scope": old["scope"],
                "sources": basis,
                "revision": record["revision"] + 1,
            }


def author_context(record: dict[str, Any]) -> dict[str, Any] | None:
    previous = record.get("authoring_context")
    history = record.get("resolved_decisions")
    if not history:
        return previous
    return {**(previous or {}), "resolved_decisions": history}


def _meaning(question: str) -> tuple[str, ...]:
    """Conservative phrasing normalization. Keep role, direction, numbers and negation."""
    words = re.findall(r"\w+", question.casefold())
    if words and words[0] in {"what", "which"}:
        words = words[1:]
    tokens = " ".join(
        w for i, w in enumerate(words) if i == len(words) - 1 or w not in {"a", "an", "the", "this"}
    )
    # "Which Y does X affect?" and "What Y is linked to X?"
    # Keep the ordered pair, unlike token-set or fuzzy similarity.
    affected = re.fullmatch(r"(.+) does (.+) affect", tokens)
    if affected:
        tokens = f"{affected[1]} is linked to {affected[2]}"
    return tuple(tokens.split())


def reconcile(record: dict[str, Any], proposal: Proposal) -> None:
    """Resolve repeats before publishing a revision to readiness and the UI."""
    answers = record["content"]["decisions"]
    history = record.get("resolved_decisions", {})
    latest = {
        _meaning(history[k]["question"]): k
        for k in sorted(history, key=lambda k: history[k]["revision"])
    }
    settled: set[tuple[str, ...]] = set()
    stats = record.setdefault("clarifications", {"rounds": 0, "repeats": 0})
    stats["rounds"] += 1
    repeats_before = stats["repeats"]
    repeated = ""
    pending: list[Decision] = []
    used = set(answers) | {d.id for d in proposal.decisions}
    for decision in proposal.decisions:
        meaning = _meaning(decision.question)
        prior = latest.get(meaning)
        conflict = decision.conflict
        if meaning in settled or (
            prior and (not conflict or conflict.source_id in history[prior]["sources"])
        ):
            stats["repeats"] += 1
            repeated = decision.question
            continue
        if prior and conflict:
            detail = (
                f"Earlier answer: {answers[prior][:120]}. "
                f"Conflicting evidence from {conflict.source_id}: “{conflict.quote[:160]}”. "
            )
            decision = decision.model_copy(
                update={"effect": detail + decision.effect[: 1500 - len(detail)]}
            )
        if decision.id in answers:
            # A reused ID must never silently bind a different question to
            # an earlier answer or overwrite the operator's original decision.
            key = "choice-" + digest([decision.question, decision.effect])[:16]
            while key in used:
                key += "-new"
            used.add(key)
            decision = decision.model_copy(update={"id": key})
        pending.append(decision)
        settled.add(meaning)
    proposal.decisions = pending
    events = samples(Content.model_validate(record["content"]))
    stats["suggestions"] = {
        decision.id: candidate
        for decision in pending
        if not decision.conflict and (candidate := _suggestion(decision, events))
    }

    if proposal.pack or pending:
        return
    if stats["repeats"] > repeats_before:
        stats["blocker"] = (
            f"Your answer is saved, but the agent could not apply it to “{repeated}” "
            "Add a source showing the link, revise the instruction, or edit the test question "
            "before retrying."
        )
        proposal.summary = stats["blocker"]


def _suggestion(decision: Decision, events: list[dict[str, Any]]) -> dict[str, Any] | None:
    """Offer a concrete example only for an unambiguous pair of explicit IDs."""
    words = _meaning(decision.question)
    if not set(words).intersection(
        {"linked", "belongs", "owns", "related", "associated", "connects"}
    ):
        return None
    candidates: dict[tuple[str, str], dict[str, Any]] = {}
    for event in events:
        payload = event["payload"]
        entity = event["event_type"].split(".")[0]
        left = entity + "_id"
        if entity not in words or left not in payload:
            continue
        for field, value in payload.items():
            target = field.removesuffix("_id")
            if field == left or target not in words or not field.endswith("_id"):
                continue
            if not all(
                type(x) in (str, int) and str(x).strip() and len(str(x)) <= 80
                for x in (payload[left], value)
            ):
                continue
            candidates.setdefault(
                (left, field),
                {
                    "source_id": event["_source_id"],
                    "record": event["_index"] + 1,
                    "example": f"{entity} {payload[left]} links to {target} {value}.",
                    "answer": (
                        f"Use {field} to link {entity} to {target} "
                        f"when present in {event['event_type']}."
                    ),
                },
            )
    return next(iter(candidates.values())) if len(candidates) == 1 else None
