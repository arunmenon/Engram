"""Interpret independently scored predicates using the published pilot thresholds."""


def route_decision(scores, eligible_choices, *, high=0.70, uncertain=0.30):
    if scores.keys() != set(eligible_choices):
        raise ValueError("Incomplete or ineligible decision")
    domains = sorted(
        k.removeprefix("domain_")
        for k, v in scores.items()
        if k.startswith("domain_") and v >= high
    )
    intents = sorted(
        k.removeprefix("intent_")
        for k, v in scores.items()
        if k.startswith("intent_") and v >= high
    )
    if len(domains) > 1:
        action = "cross_domain"
    elif domains:
        action = "search"
    elif scores.get("needs_clarification", 0) >= high or any(
        v >= uncertain for k, v in scores.items() if k.startswith("domain_")
    ):
        action = "clarify"
    else:
        action = "unsupported"
    return {"domains": domains, "intents": intents, "action": action}
