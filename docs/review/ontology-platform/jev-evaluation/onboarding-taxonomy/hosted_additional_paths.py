"""Use the normal discovery API for a deal handoff, requirement trace and design history."""
import asyncio
import json
import os
from pathlib import Path
import tempfile
import uuid

from hosted_near_miss import FIXTURE, harness

SOURCE = FIXTURE.parents[4] / "src/context_graph/workbench/fixtures/pdlc"


async def main():
    events = json.loads((FIXTURE / "topology-control-events.json").read_text())
    by_scenario = {s["scenario"]:s for s in json.loads((SOURCE / "planning.source.json").read_text())["steps"]}
    names = ["PL01","PL02-expiry","PL03","PL06","PL10-requirement","PL10-design"]
    for name in names:
        events.append(dict(by_scenario[name]["request"], agent_id="decision-fixture"))
    scope = "taxonomy"
    for suffix in ("target", "other"):
        deal = "DEAL-610" if suffix == "target" else "DEAL-6100"
        repo = "taxonomy/" + suffix
        items = [
            ("deal","sales.deal.created",dict(scope=scope, deal_key=deal, account=suffix)),
            ("change","pdlc.change.created",dict(repo=repo,number=7,title=suffix+" connector")),
            ("handoff","generic.handoff.logged",dict(scope=scope,handoff_key=suffix,deal_scope=scope,deal_key=deal,repo=repo,number=7)),
        ]
        for kind, event_type, payload in items:
            key = f"taxonomy-{suffix}-{kind}"
            events.append(dict(events[0],event_type=event_type,payload=payload,
                               event_id=str(uuid.uuid5(uuid.NAMESPACE_URL,key)),payload_ref="synthetic:"+key))
    def event(kind):
        return str(uuid.uuid5(uuid.NAMESPACE_URL,"taxonomy-target-"+kind))
    def source(s):
        return by_scenario[s]["request"]["event_id"]
    cases = [
        ("sales:dealchange","Which software change was linked to DEAL-610?", "Change:taxonomy/target|7","LINKED_CHANGE",
         [event("deal"),event("change")],[str(uuid.uuid5(uuid.NAMESPACE_URL,"taxonomy-other-"+k)) for k in ("deal","change")]),
        ("pdlc:trace","Trace the password reset expiry requirement to its spec.",
         by_scenario["PL01"]["expected_node"],"REFINES",[source("PL01"),source("PL02-expiry")],[source("PL10-requirement")]),
        ("pdlc:status","What replaced the first password reset token design?",
         by_scenario["PL03"]["expected_node"],"SUPERSEDES",[source("PL03"),source("PL06")],[source("PL10-design")]),
    ]
    controls=[dict(pack=r,query=q,expected_node=n,edge=e,required_citations=req) for r,q,n,e,req,neg in cases]
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        for pattern in ("*.pack.yaml","*.eval.yaml","manifest.json"):
            for path in FIXTURE.glob(pattern):
                (folder/path.name).symlink_to(path)
        (folder/"topology-control-events.json").write_text(json.dumps(events))
        (folder/"topology-search-controls.json").write_text(json.dumps(controls))
        harness.root=folder
        await harness.main()
    receipt=json.loads(Path(os.environ["ENGRAM_RECEIPT"]).read_text())
    for case,result in zip(cases,receipt["queries"],strict=True):
        name,q,n,e,req,neg=case
        print(json.dumps(dict(route=name,question=q,required=req,forbidden=neg,observed=result,
                              forbidden_hits=sorted(set(neg)&set(result["citations"])),cleanup=receipt["storage"]["cleanup"])))

if __name__=="__main__":
    asyncio.run(main())
