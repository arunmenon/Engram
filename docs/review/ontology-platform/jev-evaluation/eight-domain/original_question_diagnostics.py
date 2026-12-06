"""Summarize one scored decision per family using original wording, history, and repeat zero."""
import json
import sys
from collections import Counter
from pathlib import Path
from study_inputs import study_inputs


def diagnosis(prediction, alternatives):
    if prediction is None:
        return "call failed"
    selected = set(prediction["intents"])
    allowed = [set(labels) for labels in alternatives]
    if selected in allowed:
        return "correct"
    if not selected:
        return "no intent selected"
    if any(a < selected for a in allowed):
        return "added intent"
    if any(selected < a for a in allowed):
        return "omitted intent"
    return "different combination"


def summarize(path):
    families = {r["family_id"]: r for r in study_inputs()[0]}
    counts = {}
    cases = []
    for line in path.read_text().splitlines():
        r = json.loads(line)
        _, f, variant, mode, repeat, provider = r["slot"]
        if (variant, mode, repeat) != ("question", "with_history", 0):
            continue
        label = diagnosis(r["prediction"], r["gold"]["accepted_intent_sets"])
        counts.setdefault(provider, Counter())[label] += 1
        if label == "correct":
            continue
        scores = r["receipt"].get("scores", {})
        relevant = set(sum(r["gold"]["accepted_intent_sets"], []))
        relevant.update((r["prediction"] or {}).get("intents", []))
        cases.append(dict(provider=provider, family=f, question=families[f]["question"],
                          prior_turns=families[f].get("prior_turns", []), outcome=label,
                          expected=r["gold"]["accepted_intent_sets"], prediction=r["prediction"],
                          rationale=r["gold"]["rationale"],
                          relevant_intent_scores={k:scores.get("intent_"+k) for k in sorted(relevant)}))
    if sorted(sum(c.values()) for c in counts.values()) != [40,40]:
        raise ValueError("Expected forty original questions for each provider")
    return {"counts":counts, "misses":cases}


if __name__ == "__main__":
    print(json.dumps(summarize(Path(sys.argv[1])), indent=2))
