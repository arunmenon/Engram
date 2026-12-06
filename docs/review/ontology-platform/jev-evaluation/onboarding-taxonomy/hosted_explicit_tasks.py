"""Exercise three pack task contracts with explicit seeds on the real artifact API."""
import asyncio
import json
import os
from pathlib import Path
import tempfile
import uuid
from unittest.mock import patch

import httpx
from hosted_additional_paths import SOURCE
from hosted_near_miss import FIXTURE, harness


async def main():
    events=json.loads((FIXTURE/"topology-control-events.json").read_text())
    steps={s["scenario"]:s for s in json.loads((SOURCE/"implementation.source.json").read_text())["steps"]}
    for name in ("IM06","IM07-approved","IM08-failure","IM09-change","IM10-change"):
        events.append(dict(steps[name]["request"],agent_id="decision-fixture"))
    incidents=[]
    for suffix in ("billing","shipping"):
        event_id=str(uuid.uuid5(uuid.NAMESPACE_URL,"taxonomy-incident-"+suffix))
        events.append(dict(events[0],event_id=event_id,event_type="pdlc.incident.detected",payload_ref="synthetic:"+suffix,
                           payload=dict(incident_id="issue-"+suffix,service=suffix,description=suffix+" outage",severity="high")))
        incidents.append(event_id)
    def node(name):
        return steps[name]["expected_node"]
    def ev(name):
        return steps[name]["request"]["event_id"]
    specs=[
        dict(intent="impact",q="What incident affects the billing component?",seeds=["Component:billing"],
             target="Incident:issue-billing",edge="AFFECTS",req=[incidents[0]],neg=[incidents[1]]),
        dict(intent="preflight",q="Before editing this change, which test run failed?",seeds=[node("IM06")],
             target=node("IM08-failure"),edge="RAN_AGAINST",req=[ev("IM08-failure")],neg=[ev("IM09-change")]),
        dict(intent="completeness",q="Which changes have no reviews?",seeds=[node("IM06"),node("IM10-change")],
             target=node("IM10-change"),edge=None,req=[ev("IM10-change")],neg=[ev("IM06"),ev("IM09-change")]),
    ]
    observed=[]
    cases={s["q"]:s for s in specs}
    class ProbeClient(httpx.AsyncClient):
        async def post(self,url,**kwargs):
            case=cases.get(kwargs.get("json",{}).get("query"))
            if not case:
                return await super().post(url,**kwargs)
            body=dict(kwargs["json"],intent=case["intent"],seed_mode="explicit",seed_node_ids=case["seeds"])
            response=await super().post(url,**dict(kwargs,json=body))
            observed.append(dict(expected=case,request=body,status=response.status_code,response=response.json()))
            return response
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp)
        for pattern in ("*.pack.yaml","*.eval.yaml","manifest.json"):
            for path in FIXTURE.glob(pattern):
                (folder/path.name).symlink_to(path)
        controls=[dict(pack="pdlc",query=s["q"],edge=s["edge"],expected_node=s["target"],required_citations=s["req"]) for s in specs]
        (folder/"topology-control-events.json").write_text(json.dumps(events))
        (folder/"topology-search-controls.json").write_text(json.dumps(controls))
        harness.root=folder
        with patch.object(httpx,"AsyncClient",ProbeClient):
            await harness.main()
    run=json.loads(Path(os.environ["ENGRAM_RECEIPT"]).read_text())
    assert len(observed)==3 and run["storage"]["cleanup"]=="verified"
    print(json.dumps(dict(run_id=run["storage"]["run_id"],bundle=run["bundle"],cleanup=run["storage"]["cleanup"],cases=observed)))

if __name__=="__main__":
    asyncio.run(main())
