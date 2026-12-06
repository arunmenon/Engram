"""Separate domain choice, requested intents and next action on each scored view."""
from collections import Counter, defaultdict
from family_scoring import intent_error_counts


def routing_outcomes(observations):
    groups = defaultdict(Counter)
    by_domain = defaultdict(Counter)
    repeats = defaultdict(set)
    for row in observations:
        _, family, variant, mode, repeat, provider = row["slot"]
        gold = row["gold"]
        stratum = "everyday" if family.startswith("ED-") else "challenging"
        key = (provider, stratum, mode)
        counts = groups[key]
        counts["observations"] += 1
        pred = row["prediction"]
        domains = set(gold["domains"])
        errors = intent_error_counts(pred["intents"] if pred else None, gold["accepted_intent_sets"])
        predicted_domains = set(pred["domains"]) if pred else set()
        domain_ok = pred is not None and predicted_domains == domains
        action = pred["action"] if pred else "call_failed"
        counts["exact_domain_set"] += domain_ok
        counts["exact_intent_set"] += errors["exact"]
        counts["correct_domains_incomplete_or_wrong_intents"] += domain_ok and not errors["exact"]
        counts["all_domains_intents_action_correct"] += domain_ok and errors["exact"] and action == gold["action"]
        counts[f"action_{gold['action']}_predicted_{action}"] += 1
        counts["intents_missing_a_required_label"] += bool(errors["missing_required"])
        counts["intents_include_an_extra_label"] += bool(errors["extra"])
        for name in domains | predicted_domains:
            per_pack = by_domain[(*key, name)]
            per_pack["expected"] += name in domains
            per_pack["selected"] += name in predicted_domains
            per_pack["correctly_selected"] += name in domains and name in predicted_domains
        repeats[(*key, family, variant)].add((action, tuple(sorted(predicted_domains)),
                                               tuple(sorted(pred["intents"])) if pred else ()))
    for (provider, stratum, mode, family, variant), outcomes in repeats.items():
        counts = groups[provider, stratum, mode]
        counts["distinct_wordings_tested"] += 1
        counts["wordings_with_repeat_disagreement"] += len(outcomes) > 1
    return {"by_condition": [dict(provider=p, stratum=s, mode=m, **v)
                             for (p, s, m), v in sorted(groups.items())],
            "by_domain": [dict(provider=p, stratum=s, mode=m, domain=d, **v)
                          for (p, s, m, d), v in sorted(by_domain.items())]}
