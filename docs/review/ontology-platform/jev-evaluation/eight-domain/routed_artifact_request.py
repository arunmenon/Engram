"""Translate a research decision into the existing artifact route's supported operation."""


def artifact_request(text, decision, eligible_intents):
    if decision is None:
        return "provider_unavailable", None
    action = decision["action"]
    if action in {"clarify", "unsupported", "cross_domain"}:
        return action, None
    if action != "search" or len(decision["domains"]) != 1:
        raise ValueError("Inconsistent search decision")
    intents = decision["intents"]
    if len(intents) > 1:
        return "multiple_intents_routing_only", None
    if not intents:
        return "domain_only_routing_only", None
    if intents[0] not in eligible_intents:
        raise ValueError("Intent outside eligible catalogue")
    return "single_intent_override", {"query": text, "intent": intents[0]}
