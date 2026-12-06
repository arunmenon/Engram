"""Compare complete provider runs with the native full-profile matcher by family."""
import argparse
import hashlib
import json
import re
from collections import defaultdict
from pathlib import Path

from context_graph.domain.pack_intents import RegistryIntents
from context_graph.workbench.journey_runner import OntologyRegistry, frozen_registry, load_pack_file
from family_scoring import paired_effect
from observation_ledger import scored_receipts
from routing_outcomes import routing_outcomes
from provider_metrics import provider_metrics
from question_views import question_views
from study_inputs import ROOT, study_inputs


def compare(split, ledger):
    families, choices, manifest = study_inputs()
    families = {f["family_id"]: f for f in families if f["split"] == split}
    labels = {}
    for filename in ("everyday-adjudicated.json",
                     "dev-v5-adjudicated.json" if split == "dev" else "holdout-adjudicated.json"):
        for row in json.loads((ROOT / "labels" / filename).read_text()):
            if row["family_id"] in families:
                key = row["family_id"], row["variant"], row["history_mode"]
                if key in labels:
                    raise ValueError("Duplicate gold view")
                labels[key] = row
    registry = OntologyRegistry([p for p in frozen_registry().packs if p.name in {"core", "pdlc"}]
                                + [load_pack_file(p) for p in sorted(ROOT.glob("*.pack.yaml"))])
    matcher = RegistryIntents.for_artifacts(registry)
    keywords = {keyword.lower() for name in matcher.names for keyword in registry.intents[name].keywords}
    patterns = [re.compile(r"\b" + re.escape(word) + r"\b") for word in sorted(keywords)]
    keyword_counts = {}
    native = {}
    for family, row in families.items():
        for variant, history, query in question_views(row):
            key = family, variant, "with_history" if history else "question_only"
            native[key] = sorted(matcher.classify(query))
            keyword_counts[key] = sum(bool(pattern.search(query.lower())) for pattern in patterns)
    if labels.keys() != native.keys() or len(labels) != 240:
        raise ValueError("Native or gold views incomplete")
    groups = defaultdict(dict)
    outputs = []
    for obs in scored_receipts(ledger, manifest_digest=hashlib.sha256(manifest).hexdigest(),
                               eligible_choices=choices):
        partition, family, variant, mode, repeat, provider = obs["slot"]
        if partition != split:
            continue
        if obs["state"] == "unresolved":
            raise ValueError("Unresolved spend reservation")
        key = family, variant, mode
        pred = obs["prediction"]
        group = groups[families[family]["stratum"], mode, provider]
        group[family, variant, repeat] = (labels[key]["accepted_intent_sets"], native[key],
                                          pred["intents"] if pred else None)
        outputs.append(dict(obs, native_intents=native[key], gold=labels[key], matched_keyword_count=keyword_counts[key]))
    expected = {(f,v,r) for f,v,m in labels for r in range(3)}
    if len(groups) != 8:
        raise ValueError("Incomplete comparison groups")
    metrics = []
    for (stratum, mode, provider), group in sorted(groups.items()):
        if group.keys() != {k for k in expected if families[k[0]]["stratum"] == stratum}:
            raise ValueError("Incomplete scheduled observations")
        gold, base, candidate = ({k: row[i] for k, row in group.items()} for i in range(3))
        metrics.append(dict(stratum=stratum, mode=mode, provider=provider,
                            **paired_effect(gold, base, candidate)))
    return metrics, outputs


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("split", choices=("dev", "holdout"))
    parser.add_argument("ledger", type=Path)
    parser.add_argument("output_directory", type=Path)
    args = parser.parse_args()
    metrics, observations = compare(args.split, args.ledger)
    rates = json.loads((ROOT / "provider-budget.json").read_text())
    outcomes = routing_outcomes(observations)
    (args.output_directory / f"{args.split}-routing-outcomes.json").write_text(json.dumps(outcomes, indent=2) + "\n")
    costs = provider_metrics(observations, rates)
    (args.output_directory / f"{args.split}-provider-metrics.json").write_text(json.dumps(costs, indent=2) + "\n")
    (args.output_directory / f"{args.split}-paired-intent.json").write_text(json.dumps(metrics, indent=2) + "\n")
    (args.output_directory / f"{args.split}-observations.jsonl").write_text(
        "".join(json.dumps(row, separators=(",", ":")) + "\n" for row in observations))
