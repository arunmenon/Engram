"""Grade frozen answers for each route and compare them to the paired control."""
import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
load = lambda path: json.loads(path.read_text())
oracle = {q["query_turn_id"]: q for q in map(json.loads, (root/"generated/oracle.jsonl").read_text().splitlines())}
def grade(path):
    data = load(path)
    assert len(data["receipts"]) == 500 and not data["errors"] and not data["dead_letters"]
    assert data["storage"]["cleanup"] == "verified" and data["storage"]["phase"] == "released"
    assert len(data["answers"]) == 68
    grades = {}
    for answer in data["answers"]:
        question = oracle[answer["turn"]]
        body = answer["body"]
        nodes = body.get("nodes", {})
        received = [node["provenance"]["event_id"] for node in nodes.values() if node.get("provenance")]
        expected = set(question["expected_evidence_event_ids"])
        bad = set(question["forbidden_distractor_event_ids"])
        out_of_order = []
        for pair in question["expected_ranking_constraints"]:
            hi, lo = pair["higher_event_id"], pair["lower_event_id"]
            if hi not in received or (lo in received and received.index(lo) < received.index(hi)):
                out_of_order.append(pair)
        candidates = body.get("candidate_ids", [])
        missing_candidates = []
        for item in question["disambiguation_candidates"]:
            scope = item["session_id"]
            leaf = item["business_key"][len(scope) + 1:]
            if not any(ref.endswith(f":{scope}|{leaf}") for ref in candidates):
                missing_candidates.append(item["business_key"])
        grades[(answer["turn"], answer["route"])] = dict(
            expected_outcome=question["expected_outcome"], missing_candidates=missing_candidates,
            ambiguity_reason=body.get("reason"),
            candidates_truncated=body.get("candidates_truncated"),
            expected_candidate_count=len(question["disambiguation_candidates"]),
            status=answer["status"], missing=sorted(expected.difference(received)),
            forbidden=sorted(bad.intersection(received)), ordering=out_of_order,
            candidates=body.get("candidate_ids", []), request=answer["request"],
            elapsed_s=answer.get("elapsed_s"), graph_calls=answer.get("graph_calls"),
            seed=body.get("meta", {}).get("seed_nodes"), nodes=list(nodes))
    return data, grades

if __name__ == "__main__":
    before, after = [root / arg / "result.json" for arg in sys.argv[1:]]
    base, old = grade(before)
    cand, new = grade(after)
    assert sorted(base["links"]) == sorted(cand["links"])
    assert base["nodes_by_type"] == cand["nodes_by_type"] and old.keys() == new.keys()
    assert all(row["request"] == new[key]["request"] for key, row in old.items())
    print(json.dumps([dict(turn=key[0], route=key[1], before=old[key], after=new[key]) for key in new], indent=2))
