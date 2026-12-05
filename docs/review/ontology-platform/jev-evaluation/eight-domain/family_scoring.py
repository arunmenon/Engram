"""Paired exact-intent scoring for one frozen split, stratum and history mode."""
from collections import defaultdict
from random import Random
from statistics import mean


def exact_intents(prediction, accepted_sets):
    """Each alternative is a complete acceptable answer. None denotes a failed call."""
    if not accepted_sets:
        raise ValueError("Gold must explicitly include a complete set, even for abstention")
    return prediction is not None and any(set(prediction) == set(gold) for gold in accepted_sets)


def paired_effect(gold, baseline, candidate, *, seed=20261205, repetitions=10000):
    """Keys are (family, variant, repeat). Require every expected observation."""
    if not gold or gold.keys() != baseline.keys() or gold.keys() != candidate.keys():
        raise ValueError("Incomplete or unpaired observations")
    by_family = defaultdict(list)
    for key in sorted(gold):
        first = exact_intents(baseline[key], gold[key])
        second = exact_intents(candidate[key], gold[key])
        by_family[key[0]].append((int(first), int(second)))
    paired = [(mean(a for a, _ in rows), mean(b for _, b in rows)) for rows in by_family.values()]
    deltas = [b - a for a, b in paired]
    rng = Random(seed)
    samples = sorted(mean(rng.choices(deltas, k=len(deltas))) for _ in range(repetitions))
    return {
        "family_count": len(deltas), "observations": len(gold),
        "baseline_exact": mean(a for a, _ in paired), "candidate_exact": mean(b for _, b in paired),
        "paired_difference": mean(deltas),
        "percentile_95_interval": [samples[int((repetitions - 1) * p)] for p in (.025, .975)],
        "bootstrap_repetitions": repetitions, "bootstrap_seed": seed,
    }


def history_effect(gold, predictions):
    """Compare matched views and separate cases where prior turns change the required intent."""
    if gold.keys() != predictions.keys() or not gold:
        raise ValueError("Every view needs a prediction or an explicit failed call")
    pairs = {}
    for (family, variant, repeat, mode), accepted in gold.items():
        if mode not in {"question_only", "with_history"} or not accepted:
            raise ValueError("Invalid history mode or missing accepted intent sets")
        alternatives = {frozenset(labels) for labels in accepted}
        key = (family, variant, repeat)
        pairs.setdefault(key, {})[mode] = (
            alternatives, exact_intents(predictions[(*key, mode)], accepted)
        )
    counts = {}
    for views in pairs.values():
        if len(views) != 2:
            raise ValueError("Missing paired history view")
        before, after = views["question_only"], views["with_history"]
        group = "required_intents_changed" if before[0] != after[0] else "required_intents_same"
        bucket = counts.setdefault(group, {"pairs": 0, "both_correct": 0, "both_incorrect": 0,
                                           "history_correct_only": 0, "question_correct_only": 0})
        bucket["pairs"] += 1
        outcome = {(True, True): "both_correct", (False, False): "both_incorrect",
                   (False, True): "history_correct_only", (True, False): "question_correct_only"}
        bucket[outcome[before[1], after[1]]] += 1
    return counts


def intent_error_counts(prediction, accepted_sets):
    """Count unambiguous label errors while respecting interchangeable complete answers."""
    if not accepted_sets:
        raise ValueError("Missing accepted intent sets")
    alternatives = [set(a) for a in accepted_sets]
    required = set.intersection(*alternatives)
    permitted = set.union(*alternatives)
    if prediction is None:
        return {"failed": True, "exact": False, "missing_required": sorted(required),
                "extra": [], "correct_empty": False}
    chosen = set(prediction)
    return {"failed": False, "exact": chosen in alternatives,
            "missing_required": sorted(required - chosen), "extra": sorted(chosen - permitted),
            "correct_empty": not chosen and chosen in alternatives}
