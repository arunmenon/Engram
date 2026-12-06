"""Join a hosted receipt to the predeclared controls and preserve observed failures."""
import argparse
import hashlib
import json
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "eight-domain"


def summarize(receipt, distractors):
    manifest = json.loads((ROOT / "manifest.json").read_text())
    controls = json.loads((ROOT / "topology-search-controls.json").read_text())
    events = json.loads((ROOT / "topology-control-events.json").read_text())
    assert receipt["bundle"] == manifest["bundle"]
    assert receipt["storage"]["backend"] == "spanner"
    assert receipt["storage"]["phase"] == "released" and receipt["storage"]["cleanup"] == "verified"
    forbidden = set()
    if distractors:
        forbidden = {str(uuid.uuid5(uuid.NAMESPACE_URL, "engram:taxonomy-near-miss:" + e["event_id"])) for e in events}
        assert forbidden <= {e["event_id"] for e in receipt["input"]}
    assert not receipt["pending"]
    results = []
    for control, observed in zip(controls, receipt["queries"], strict=True):
        assert control["pack"] == observed["pack"]
        missing = sorted(set(control["required_citations"]) - set(observed["citations"]))
        forbidden_hits = sorted(forbidden.intersection(observed["citations"]))
        found = control["expected_node"] in observed["nodes"]
        edge = any(e["edge_type"] == control["edge"] and e["target"] == control["expected_node"] for e in observed["edges"])
        results.append(dict(pack=control["pack"], required=control["required_citations"],
                            cited=observed["citations"], expected_target=control["expected_node"],
                            found=found, expected_edge=control["edge"], found_edge=edge,
                            missing=missing, forbidden_hits=forbidden_hits, truncated=observed["truncated"],
                            passed=observed["status"] == 200 and found and edge and not missing and not forbidden_hits and not observed["truncated"]))
    return {"bundle":receipt["bundle"], "input_count": len(receipt["input"]), "ingest": [
        {"accepted": b["accepted"], "rejected": b["rejected"]} for b in receipt["ingest_batches"]],
        "cleanup":receipt["storage"]["cleanup"], "run_id":receipt["storage"]["run_id"],
        "forbidden_event_ids":sorted(forbidden), "explicit_reads":receipt["independent_record_reads"], "results":results}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("receipt", type=Path)
    parser.add_argument("--distractors", action="store_true")
    args = parser.parse_args()
    raw = args.receipt.read_bytes()
    result = summarize(json.loads(raw), args.distractors)
    result["raw_receipt_sha256"] = hashlib.sha256(raw).hexdigest()
    print(json.dumps(result, indent=2))
