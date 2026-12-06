"""Repeat supported routing outcomes against the same live graph for each candidate."""
import json
from pathlib import Path

from observation_ledger import scored_receipts
from question_views import question_views
from routed_artifact_request import artifact_request
from study_inputs import ROOT, study_inputs


async def replay(client, split, cases, expected, ledger):
    config = json.loads((ROOT / "hosted-routed-sample.json").read_text())
    group = split if split.startswith("everyday_") else "challenging_" + split
    selected = config["families"][group]
    stage = group.split("_")[-1]
    pin = json.loads((ROOT / "primary-schedule-receipt.json").read_text())
    _, choices, _ = study_inputs()
    permitted = {s.removeprefix("intent_") for s in choices if s.startswith("intent_")}
    rows = {}
    for r in scored_receipts(Path(ledger), manifest_digest=pin["manifest_sha256"], eligible_choices=choices):
        s, f, v, m, rep, provider = r["slot"]
        if (s,v,m,rep)==(stage,config["variant"],config["mode"],config["repeat"]) and f in selected:
            rows[f,provider]=r
    if len(rows)!=2*len(selected):
        raise ValueError("Missing scheduled provider observations for hosted replay")
    results = []
    for case in cases:
        f = case["id"]
        if f not in selected:
            continue
        text = next(text for variant, history, text in question_views(case)
                    if variant == config["variant"] and history)
        for provider in ("engram","jev","openai"):
            if provider == "engram":
                disposition, body = "native_discovery", {"query": text}
            else:
                disposition, body = artifact_request(text, rows[f,provider]["prediction"], permitted)
            record = {"family": f, "provider": provider, "operation": disposition, "request": body}
            record["required"] = sorted(expected[f]["required"])
            record["forbidden"] = sorted(expected[f]["forbidden"])
            if body is not None:
                response = await client.post("/v1/query/artifacts", json=body)
                data = response.json()
                citations = {node["provenance"]["event_id"] for node in data.get("nodes", {}).values()
                             if (node.get("provenance") or {}).get("event_id")}
                record.update(status=response.status_code, citations=sorted(citations),
                              missing=sorted(set(expected[f]["required"])-citations),
                              forbidden_hits=sorted(set(expected[f]["forbidden"])&citations),
                              truncated=data.get("meta",{}).get("truncated"))
            results.append(record)
    if len(results) != 3*len(selected):
        raise ValueError("Incomplete hosted sample")
    return results
