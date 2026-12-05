"""Check channel outcome semantics on actual frozen generic API responses."""
from collections import Counter
import json
from pathlib import Path
import sys

def verify(path):
    results = json.loads(path.read_text())
    turns = [answer for answer in results["answers"] if answer["route"] == "subgraph"]
    assert len(turns) == 28
    counts = Counter()
    for answer in turns:
        assert answer["status"] == 200
        response = answer["body"]
        meta = response["meta"]
        old, outcomes = meta["retrieval_channels"], meta["channel_outcomes"]
        assert old.keys() == outcomes.keys() == {"graph", "bm25", "vector"}
        for name, outcome in outcomes.items():
            status = outcome["status"]
            assert outcome["count"] == old[name]
            assert 0 <= outcome["count"] <= outcome["limit"]
            assert (status == "success") == (outcome["count"] > 0)
            assert (outcome["reason"] is not None) == (status in {"failed", "disabled"})
            counts[name, status] += 1
        assert meta["partial"] == (bool(response["nodes"]) and any(o["status"] == "failed" for o in outcomes.values()))
    return {"generic_turns": len(turns), "observed": {f"{n}.{s}": c for (n, s), c in sorted(counts.items())}}

if __name__ == "__main__":
    print(json.dumps(verify(Path(sys.argv[1])), indent=2))
