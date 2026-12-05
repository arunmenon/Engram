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
