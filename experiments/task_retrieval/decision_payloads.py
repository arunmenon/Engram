"""Construct experiment requests from permitted text and the eligible predicate catalogue."""

import json
import re

GEMINI_QUESTION_KEY = re.compile(r"[A-Za-z0-9_-]{1,64}")


def decision_input(question: str, prior_turns: list[str], *, include_history: bool) -> str:
    if not question.strip() or any(not isinstance(turn, str) for turn in prior_turns):
        raise ValueError("Invalid question or history")
    if not include_history or not prior_turns:
        return question
    return json.dumps(
        {"prior_turns": prior_turns, "current_question": question}, ensure_ascii=False
    )


def provider_payload(provider: str, model: str, text: str, predicates: dict[str, str]) -> dict:
    if not predicates:
        raise ValueError("An eligible predicate catalogue is required")
    if provider == "jev":
        return {
            "model": model,
            "state": text,
            "questions": {
                key: {"type": "noul", "instructions": value} for key, value in predicates.items()
            },
        }
    if provider == "openai":
        return {
            "model": model,
            "input": text,
            "questions": [
                {"type": "predicate", "name": key, "instructions": value}
                for key, value in predicates.items()
            ],
        }
    if provider == "gemini":
        if any(not GEMINI_QUESTION_KEY.fullmatch(key) for key in predicates):
            raise ValueError("Question key outside the Gemini Decisions key rule")
        return {
            "model": model,
            "input": text,
            "questions": {
                key: {"type": "noul", "instructions": value} for key, value in predicates.items()
            },
        }
    raise ValueError("Unknown decision provider")


def eligible_predicates(catalogue, *, eligible_domains, eligible_intents):
    """Construct outbound choices from server-resolved domain and intent sets."""
    if not set(eligible_domains) <= catalogue["domains"].keys():
        raise ValueError("Unknown eligible domain")
    if not set(eligible_intents) <= catalogue["intents"].keys():
        raise ValueError("Unknown eligible intent")
    selected = {"needs_clarification"}
    selected.update("domain_" + name for name in eligible_domains)
    selected.update("intent_" + name for name in eligible_intents)
    return {name: catalogue["questions"][name] for name in sorted(selected)}


def read_probabilities(
    provider: str, body: dict, *, model: str, predicates: dict[str, str]
) -> dict:
    """Require a complete, version-matched decision before applying thresholds."""
    import math

    # The Gemini Decisions page documents only ``answers`` and ``usage`` in the reply,
    # so a reply without a model name is accepted for that provider alone
    if body.get("model") != model and not (provider == "gemini" and "model" not in body):
        raise ValueError("Unexpected model in decision receipt")
    answers = body["answers"]
    if provider == "gemini" and any(item.get("type") != "noul" for item in answers.values()):
        raise ValueError("Unexpected answer type")
    if provider in ("jev", "gemini"):
        scores = {key: item["noul"] for key, item in answers.items()}
    elif provider == "openai":
        if any(a.get("type") not in ("predicate", "refusal") for a in answers):
            raise ValueError("Unexpected answer type")
        # A refused predicate counts as not selected; ``refused_predicates`` names them
        scores = {a["name"]: a["probability"] if a["type"] == "predicate" else 0.0 for a in answers}
        if len(scores) != len(answers):
            raise ValueError("Duplicate decision answer")
    else:
        raise ValueError("Unknown decision provider")
    if scores.keys() != predicates.keys():
        raise ValueError("Decision answers differ from eligible choices")
    for value in scores.values():
        if type(value) not in (int, float) or not math.isfinite(value) or not 0 <= value <= 1:
            raise ValueError("Invalid decision probability")
    return scores
