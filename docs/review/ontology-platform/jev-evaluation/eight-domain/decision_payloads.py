"""Construct experiment requests from permitted text and the eligible predicate catalogue."""
import json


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
    raise ValueError("Unknown decision provider")
