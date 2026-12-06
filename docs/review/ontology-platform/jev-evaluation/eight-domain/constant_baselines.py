"""Compare two constant choices with the same frozen views used by the providers."""
from collections import Counter, defaultdict
from pathlib import Path
import json
from family_scoring import exact_intents

root = Path(__file__).resolve().parent
views = []
for split in ("dev","holdout"):
    for line in (root / f"{split}-observations.jsonl").open():
        row = json.loads(line)
        _, family, variant, mode, repeat, provider = row["slot"]
        if repeat == 0 and provider == "jev":
            views.append((split, family, mode, row["gold"]["accepted_intent_sets"]))
# Train once. A label receives one vote per development view when all acceptable
# alternatives require it. Lexical order breaks equal counts deterministically.
frequency = Counter()
for split, _, _, accepted in views:
    if split == "dev":
        frequency.update(set.intersection(*(set(a) for a in accepted)))
most_frequent = min(frequency, key=lambda label: (-frequency[label], label))
groups = defaultdict(Counter)
for split, family, mode, accepted in views:
    group = groups[split, "everyday" if family.startswith("ED-") else "challenging", mode]
    group["views"] += 1
    group["always_empty_correct"] += exact_intents([], accepted)
    group["always_most_frequent_named_correct"] += exact_intents([most_frequent], accepted)
print(json.dumps(dict(development_most_frequent_named=most_frequent,
                      scores=[dict(split=s,stratum=t,mode=m,**c) for (s,t,m),c in sorted(groups.items())]),indent=2))
