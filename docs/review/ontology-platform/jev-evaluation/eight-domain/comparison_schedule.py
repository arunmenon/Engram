"""Build a deterministic, paired schedule from adjudicated scenario families."""
from collections import Counter
from random import Random


def comparison_schedule(families, *, shuffle_seed=20261205):
    ids = [row["family_id"] for row in families]
    if len(ids) != len(set(ids)):
        raise ValueError("Scenario families must have unique IDs across all splits")
    counts = Counter((row["stratum"], row["split"]) for row in families)
    expected = {(g, s): 20 for g in ("everyday", "challenging") for s in ("dev", "holdout")}
    if counts != expected:
        raise ValueError("Each stratum needs 20 development and 20 holdout families")
    variants = ("question", "paraphrase", "changed_task_variant")
    providers = ("engram", "jev", "openai")
    result = []
    for split in ("dev", "holdout"):
        for repetition in range(3):
            batch = []
            for row in families:
                if row["split"] != split:
                    continue
                if any(not isinstance(row.get(v), str) or not row[v].strip() for v in variants):
                    raise ValueError("Every family needs three non-empty variant texts")
                for variant in variants:
                    for mode in ("question_only", "with_history"):
                        batch.append((row["family_id"], variant, mode))
            rng = Random(f"{shuffle_seed}/{split}/{repetition}")
            rng.shuffle(batch)
            for family, variant, mode in batch:
                order = list(providers)
                rng.shuffle(order)
                for provider in order:
                    result.append((split, family, variant, mode, repetition, provider))
    return result
