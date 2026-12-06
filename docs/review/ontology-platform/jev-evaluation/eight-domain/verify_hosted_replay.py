"""Verify the hosted replay against its independent discovery dataset and saved decisions."""
import argparse
import json
from pathlib import Path
from routed_artifact_request import artifact_request
from routed_citations import summarize_routed

ROOT = Path(__file__).resolve().parent
BASELINES = {"dev":"hosted-dev-v5-discovery.json", "holdout":"hosted-holdout-discovery.json",
             "everyday_dev":"hosted-everyday-dev.json", "everyday_holdout":"hosted-everyday-holdout.json"}


def verify(probe, receipt):
    original = json.loads((ROOT / BASELINES[probe]).read_text())
    if receipt["storage"]["backend"] != "spanner" or receipt["storage"]["cleanup"] != "verified":
        raise ValueError("Missing hosted execution or cleanup proof")
    pins = ["event_id_type_time_sha256", "declared_business_records_sha256", "business_links_sha256"]
    for key in pins:
        if len({doc[moment][key] for doc in (receipt, original)
                for moment in ("before_repeat_ingest", "after_repeat_ingest")}) != 1:
            raise ValueError(f"Graph inputs differ on {key}")
    sample = json.loads((ROOT / "hosted-routed-sample.json").read_text())
    group = probe if probe.startswith("everyday") else "challenging_"+probe
    rows = receipt["routed_replay"]
    expected = {r["id"]:r for r in original[probe+"_discovery"]}
    stage = group.split("_")[-1]
    with (ROOT / f"{stage}-observations.jsonl").open() as inp:
        observations = {tuple(r["slot"]): r for r in map(json.loads, inp)}
    intents = set(json.loads((ROOT / "full-profile-catalogue.json").read_text())["intents"])
    questions = {row["family"]:row["request"]["query"] for row in rows if row["provider"]=="engram"}
    for row in rows:
        if row["provider"] != "engram":
            slot = (stage, row["family"], sample["variant"], sample["mode"], sample["repeat"], row["provider"])
            expected_request = artifact_request(questions[row["family"]], observations[slot]["prediction"], intents)
            if (row["operation"],row["request"]) != expected_request:
                raise ValueError("Executed operation differs from saved decision")
        for k in ("required","forbidden"):
            if set(row[k]) != set(expected[row["family"]][k]):
                raise ValueError("Citation key differs from native discovery")
    summary = summarize_routed(rows, sample["families"][group])
    for k in ("resource","run_id","pool_id"):
        receipt["storage"].pop(k, None)
    return dict(group=group, input_hashes={k:receipt["after_repeat_ingest"][k] for k in pins},
                candidates=summary)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("probe", choices=BASELINES)
    parser.add_argument("receipt", type=Path)
    args = parser.parse_args()
    document = json.loads(args.receipt.read_text())
    result = verify(args.probe, document)
    for name, value in (("receipt",document), ("summary",result)):
        (ROOT / f"hosted-routed-{args.probe}-{name}.json").write_text(json.dumps(value, indent=2)+"\n")
