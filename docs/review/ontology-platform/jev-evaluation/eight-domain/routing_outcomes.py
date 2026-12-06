"""Separate domain choice, requested intents and next action on each scored view."""
from collections import Counter, defaultdict
from family_scoring import history_effect, intent_error_counts


def routing_outcomes(observations):
    groups = defaultdict(Counter)
    by_domain = defaultdict(Counter)
    repeats = defaultdict(set)
    history_groups = defaultdict(dict)
    keyword_rows = {}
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
        history_key = family, variant, repeat, mode
        for candidate, intents in ((provider, pred["intents"] if pred else None),
                                  ("engram", row["native_intents"])):
            matches = row["matched_keyword_count"]
            bucket = "0" if matches == 0 else "1" if matches == 1 else "2+"
            keyword_rows[candidate, stratum, mode, bucket, family, variant, repeat] = intent_error_counts(
                intents, gold["accepted_intent_sets"])["exact"]
            history_groups[candidate, stratum][history_key] = (gold["accepted_intent_sets"], intents)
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
    label_counts = defaultdict(Counter)
    for (candidate, stratum), rows in history_groups.items():
        for (_, _, _, mode), (accepted, predicted) in rows.items():
            counts = label_counts[candidate, stratum, mode]
            alternatives = [set(labels) for labels in accepted]
            if len({frozenset(a) for a in alternatives}) != 1:
                counts["interchangeable_gold_views_excluded_from_label_metrics"] += 1
                continue
            desired = alternatives[0]
            chosen = set(predicted or [])
            counts["true_positive_labels"] += len(desired & chosen)
            counts["missed_labels"] += len(desired - chosen)
            counts["extra_labels"] += len(chosen - desired)
            counts["expected_empty"] += not desired
            counts["correct_empty"] += not desired and predicted is not None and not chosen
    label_metrics = []
    for (candidate, stratum, mode), counts in sorted(label_counts.items()):
        tp = counts["true_positive_labels"]
        selected = tp + counts["extra_labels"]
        required = tp + counts["missed_labels"]
        label_metrics.append(dict(candidate=candidate, stratum=stratum, mode=mode, **counts,
                                  positive_precision=tp / selected if selected else None,
                                  positive_recall=tp / required if required else None))
    history = []
    for (candidate, stratum), rows in sorted(history_groups.items()):
        gold_views = {k: pair[0] for k, pair in rows.items()}
        predicted_views = {k: pair[1] for k, pair in rows.items()}
        history.append(dict(candidate=candidate, stratum=stratum,
                            groups=history_effect(gold_views, predicted_views)))
    by_keywords = defaultdict(Counter)
    for (candidate, stratum, mode, bucket, family, variant, repeat), exact in keyword_rows.items():
        group = by_keywords[candidate, stratum, mode, bucket]
        group["observations"] += 1
        group["exact_intents"] += exact
    return {"unambiguous_positive_labels_and_abstentions": label_metrics, "by_distinct_matching_keywords": [
                dict(candidate=c, stratum=s, mode=m, distinct_keywords=b, **counts)
                for (c,s,m,b), counts in sorted(by_keywords.items())], "effect_of_prior_turns": history, "by_condition": [dict(provider=p, stratum=s, mode=m, **v)
                             for (p, s, m), v in sorted(groups.items())],
            "by_domain": [dict(provider=p, stratum=s, mode=m, domain=d, **v)
                          for (p, s, m, d), v in sorted(by_domain.items())]}
