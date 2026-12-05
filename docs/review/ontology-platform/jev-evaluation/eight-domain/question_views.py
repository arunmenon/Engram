"""Select only the question and previously supplied turns from synthetic author output."""

from decision_payloads import decision_input


def question_views(family):
    history = []
    for turn in family.get("prior_turns", []):
        if isinstance(turn, str):
            history.append(turn)
        elif isinstance(turn, dict) and set(turn) == {"role", "content"}:
            role, content = turn["role"], turn["content"]
            if role not in {"user", "assistant"} or not isinstance(content, str):
                raise ValueError("Invalid synthetic history turn")
            history.append(f"{role.capitalize()}: {content}")
        else:
            raise ValueError("Unexpected history shape")
    for variant in ("question", "paraphrase", "changed_task_variant"):
        for use_history in (False, True):
            yield (
                variant,
                use_history,
                decision_input(family[variant], history, include_history=use_history),
            )
