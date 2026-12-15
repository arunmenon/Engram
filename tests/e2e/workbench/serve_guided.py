"""Loopback only. Scripted author and ephemeral draft database for browser checks."""

import runpy
import tempfile
from pathlib import Path

import uvicorn
from fastapi.staticfiles import StaticFiles

from context_graph.workbench.api import create_app
from context_graph.workbench.models import Proposal
from context_graph.workbench.store import Store

example = runpy.run_path("tests/unit/test_guided_onboarding.py")["example"]


async def author(c):
    if len(c.sources) == 1:
        quote = c.sources[0].text
        return Proposal.model_validate(
            dict(
                summary="Conceptual draft",
                facts=[
                    dict(
                        id="fact",
                        concept="Process",
                        explanation="A source describes the record.",
                        basis="source",
                        citations=[dict(source_id=c.sources[0].id, quote=quote)],
                    )
                ],
            )
        )
    target, entity = ("customer", "payment") if "Payment" in c.scope else ("account", "deal")
    question = dict(
        id="link",
        question=f"Which {target} is linked to the {entity}?",
        effect="Determines which record to retrieve.",
    )
    repeat = c.name.startswith("Repeat")
    if repeat and not c.decisions:
        return Proposal.model_validate(
            dict(
                summary="Review this reference",
                facts=[
                    dict(
                        id="fact",
                        concept="Process",
                        explanation="A source describes the record.",
                        basis="source",
                        citations=[dict(source_id=c.sources[0].id, quote=c.sources[0].text)],
                    )
                ],
                decisions=[question],
            )
        )
    result = (
        example("Payment", "Customer", False)[1]
        if "Payment" in c.scope
        else example("Deal", "Account", True)[1]
    )
    result.facts[0].citations[0].source_id = c.sources[0].id
    if c.name.startswith("Trust"):
        result.pack["types"]["nodes"]["Customer"]["properties"]["source_trust"] = "string"
        result.pack["retrieval"]["admission"] = {
            "untrusted_uncorroborated": {
                "default": "exclude_from_action_context",
                "available_via": "lookup_untrusted",
            }
        }
    if c.name.startswith("Groups"):
        return Proposal.model_validate(
            {
                **result.model_dump(),
                "groups": [
                    dict(
                        id=name,
                        name=name.title(),
                        entities=[name.title()],
                        source_ids=[c.sources[0].id, c.sources[i].id],
                        reason="The guide and event schema connect these records.",
                    )
                    for i, name in enumerate([entity, target], 1)
                ],
            }
        )
    if not repeat:
        return result
    return Proposal.model_validate(
        {**result.model_dump(), "decisions": [{**question, "id": "again"}]}
    )


async def explain(_):
    return {
        "kind": "supported",
        "claims": [{"text": "Inspect the input before deciding.", "evidence": ["guidance"]}],
    }


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as directory:
        app = create_app(
            database=Path(directory) / "web.db",
            operators={"fixture": "qa"},
            author=author,
            explainer=explain,
            model_label="local-scripted",
        )
        fixtures = runpy.run_path("tests/unit/test_workbench_story_inspection.py")
        record = fixtures["scenario"]()
        record["content"].update(
            name="Local story", data_policy="local_only", redaction_confirmed=False
        )
        record["journey_result"] = fixtures["result"](record, "failed")
        record["journey_result"]["limits"] = ["Synthetic check"]
        store = Store(Path(directory) / "web.db")
        draft = store.create("qa", record["content"])
        draft.update(record)
        store.put("qa", draft, 1, "fixture")
        app.mount("/", StaticFiles(directory="demo/frontend/dist-workbench", html=True))
        uvicorn.run(app, host="127.0.0.1", port=18303, log_level="warning")
