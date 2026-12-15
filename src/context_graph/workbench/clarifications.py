"""Draft-local context for business choices, separate from the evaluation oracle."""

from __future__ import annotations

import re
from typing import Any

from context_graph.workbench.authoring import samples
from context_graph.workbench.engine import digest
from context_graph.workbench.models import Content, Decision, Proposal


def _basis(content: dict[str, Any]) -> dict[str, str]:
    return {s["id"]: digest([s["kind"], s["text"]]) for s in content["sources"]}


def _scope(content: dict[str, Any]) -> str:
    return str(content["scope"]).strip().rstrip(".").strip()


def record_answers(record: dict[str, Any], incoming: dict[str, Any]) -> None:
    """Retain prompt meaning across append-only edits, including late answers."""
    old = record["content"]
    history = record.setdefault("resolved_decisions", {})
    active = incoming["decisions"]
    sources = _basis(incoming)
    changed_domain = _scope(incoming) != _scope(old)
    previous = (record.get("proposal") or {}).get("decisions", [])
    basis = record.get("question_basis")
    if basis is None and not record.get("proposal_stale"):
        # Migration for drafts saved before question tracking existed.
        basis = _basis(old)
    safe = not changed_domain and basis is not None and basis.items() <= sources.items()
    if not safe:
        record["question_basis"] = None
        for d in previous:
            key = d["id"]
            if key in active and active[key] != old["decisions"].get(key):
                raise ValueError(
                    "Inputs changed. Update the proposal before answering."
                )
    elif previous:
        record["question_basis"] = basis
        for decision in previous:
            key = decision["id"]
            if key in active and key not in history:
                history[key] = {
                    "question": decision["question"],
                    "effect": decision["effect"],
                    "scope": incoming["scope"],
                    "sources": basis,
                    "revision": record["revision"] + 1,
                }

    for key, archived in record.get("withdrawn_answers", {}).items():
        if key in active and key not in history and archived["answer"] == active[key]:
            active.pop(key)
    for key, item in list(history.items()):
        if key not in active:
            del history[key]
            continue
        missing = [k for k, v in item["sources"].items() if sources.get(k) != v]
        if changed_domain or missing:
            # Never forward stale quotations. Keep local recovery separate
            # from the authoring payload and from active business decisions.
            record.setdefault("withdrawn_answers", {})[key] = {
                "answer": active.pop(key),
                "question": item["question"],
                "reason": "The business scope changed."
                if changed_domain
                else "A source used in that revision was removed or replaced.",
            }
            del history[key]
        else:
            item["scope"] = incoming["scope"]
            if active[key] != old["decisions"].get(key):
                item["revision"] = record["revision"] + 1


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
    # Preserve active/passive direction; owning and affecting are distinct.
    tokens = re.sub(r" is impacted by ", " is affected by ", tokens)
    tokens = re.sub(r"^(.+) is (.+) affecting$", r"\1 is affected by \2", tokens)
    affected = re.fullmatch(r"(.+) does (.+) (?:affect|impact)", tokens)
    owned = re.fullmatch(r"(.+) is (.+) owned by", tokens)
    if affected:
        tokens = f"{affected[1]} is affected by {affected[2]}"
    elif owned:
        tokens = f"{owned[1]} owns {owned[2]}"
    # Only singularize the object of this relation. Keep names and IDs intact.
    tokens = re.sub(r"^([a-z]{4,}[^s])s is affected by ", r"\1 is affected by ", tokens)
    return tuple(tokens.split())


def reconcile(record: dict[str, Any], proposal: Proposal) -> None:
    """Resolve repeats before publishing a revision to readiness and the UI."""
    answers = record["content"]["decisions"]
    history = record.get("resolved_decisions", {})
    latest = {
        _meaning(history[k]["question"]): k
        for k in sorted(history, key=lambda k: history[k]["revision"])
    }
    record["question_basis"] = _basis(record["content"])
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
        if not prior and "linked" in meaning:
            # A generic link is only a safe restatement of a specific role
            # when the consequence agrees and there is exactly one match.
            candidates = [
                key
                for tokens, key in latest.items()
                if "affected" in tokens
                and tuple("linked" if w == "affected" else "to" if w == "by" else w for w in tokens)
                == meaning
                and history[key]["effect"] == decision.effect
            ]
            if len(candidates) == 1:
                prior = candidates[0]
        conflict = decision.conflict
        if decision.id in answers and decision.id not in history and not conflict:
            # A legacy answer with no surviving question has only its stable ID.
            # Do not mint another ID or overwrite that answer.
            continue
        if meaning in settled or (
            prior and (not conflict or conflict.source_id in history[prior]["sources"])
        ):
            if decision.id != prior or decision.id.startswith("retrieval-evidence-"):
                stats["repeats"] += 1
            repeated = decision.question
            continue
        if prior and conflict:
            name = next(
                s["name"] for s in record["content"]["sources"] if s["id"] == conflict.source_id
            )
            detail = (
                f"Earlier answer: {answers[prior][:120]}. "
                f"Conflicting evidence from {name}: “{conflict.quote[:160]}”. "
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
            f"Your answer is saved, but the agent could not apply it to “{repeated}”. "
            "Revise the saved answer, add supporting evidence or clarify the request "
            "before retrying."
        )
        proposal.summary = stats["blocker"]


def _suggestion(decision: Decision, events: list[dict[str, Any]]) -> dict[str, Any] | None:
    """Offer a concrete example only for an unambiguous pair of explicit IDs."""
    words = _meaning(decision.question)
    if any(w in words for w in ("not", "never", "exclude", "without")):
        return None
    if not set(words).intersection(
        {"linked", "belongs", "owns", "related", "associated", "connects"}
    ):
        return None
    candidates: dict[tuple[str, str], dict[str, Any]] = {}
    for event in events:
        payload = event["payload"]
        entity = (
            event["event_type"].split(".")[-2]
            if "." in event["event_type"]
            else event["event_type"]
        )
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


def track_progress(record: dict[str, Any], failure: str | None = None) -> None:
    """Bound repeated failures while allowing recovery of a previously working pack."""
    stats = record.setdefault("clarifications", {"rounds": 0, "repeats": 0})
    proposal = record.get("proposal") or {}
    valid = (record.get("validation") or {}).get("passed")
    if not failure and proposal.get("decisions"):
        state = digest([proposal.get("pack"), (record.get("validation") or {}).get("problems")])
        stats["pending_rounds"] = (
            stats.get("pending_rounds", 0) + 1 if stats.get("pending_state") == state else 1
        )
        stats["pending_state"] = state
        if stats["pending_rounds"] >= 4:
            stats["blocker"] = (
                "Four rounds of questions have left the model unchanged. Your answers are saved. "
                "Add a source or revise the request to clarify the remaining business decision."
            )
    else:
        stats.pop("pending_state", None)
    if failure:
        stats["rounds"] += 1
    elif valid or proposal.get("decisions"):
        stats.pop("last_failure", None)
        return
    fingerprint = digest(
        [
            record["content"],
            failure,
            (record.get("validation") or {}).get("problems"),
            proposal.get("pack"),
        ]
    )
    stats["unchanged_failures"] = (
        stats.get("unchanged_failures", 0) + 1 if fingerprint == stats.get("last_failure") else 1
    )
    # A previously validated pack remains usable through two failed replacements.
    limit = 3 if valid and failure else 2
    if stats["unchanged_failures"] >= limit and not stats.get("blocker"):
        stats["blocker"] = (
            "Repeated attempts left the same issue unresolved. Review the failed checks or missing "
            "evidence and add an example or clarify the request before retrying."
        )
    stats["last_failure"] = fingerprint
