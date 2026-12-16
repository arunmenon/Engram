"""Explicit OpenAI probe. Only built-in synthetic fixtures and disposable memory graphs."""

import argparse
import asyncio
import json
import os
from pathlib import Path

from engram_workbench_dev import fixture_prompts

from context_graph.domain.prompt_revision import PromptRevision, StepGuidance
from context_graph.workbench.prompt_comparison import compare, fixture_suite
from context_graph.workbench.prompt_openai import MODEL, OpenAISandbox


async def run(output: Path, extraction_trial: bool) -> None:
    with output.open("x") as result:
        reports = []
        for fixture in fixture_prompts(openai=True)["local-operator"]:
            settings = fixture.settings()
            pack = settings.ontology.packs[0]
            if extraction_trial and pack != "pdlc":
                continue
            binding = fixture
            topic = "refund retries" if pack == "pdlc" else "supplier records"
            candidate = binding.with_prompt_revision(
                PromptRevision(
                    tenant_id=binding.tenant_id,
                    revision="exact-source-v1" if extraction_trial else "synthetic-v1",
                    steps=(
                        StepGuidance(
                            step="extraction",
                            pack="pdlc",
                            guidance=(
                                "Copy the decision statement verbatim from the source "
                                "body. Preserve punctuation exactly. Do not infer an "
                                "APPLIES_TO relationship from document containment "
                                "alone. Only report explicit links."
                            ),
                        ),
                    )
                    if extraction_trial
                    else (
                        StepGuidance(
                            step="intent",
                            guidance=f"Pay particular attention to questions about {topic}.",
                        ),
                    ),
                )
            )
            async with OpenAISandbox(os.environ["OPENAI_API_KEY"]) as provider:
                report = await compare(binding, candidate, fixture_suite(pack), provider=provider)
            reports.append(
                dict(
                    tenant=binding.tenant_id,
                    base=binding.bundle_digest,
                    candidate=candidate.bundle_digest,
                    engine=binding.engine_revision,
                    model=MODEL,
                    report=report,
                )
            )
            print(
                "SUMMARY",
                pack,
                [(arm["checks_passed"], len(arm["receipts"])) for arm in report["arms"]],
                flush=True,
            )
            if not provider.receipts:
                break
        json.dump(reports, result, indent=2)
        if len(reports) != (1 if extraction_trial else 2) or not all(
            a["checks_passed"] for r in reports for a in r["report"]["arms"]
        ):
            raise SystemExit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--run-openai",
        action="store_true",
        required=True,
        help="Send the synthetic fixtures to OpenAI (up to 15 paid calls)",
    )
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument(
        "--extraction-trial",
        action="store_true",
        help="Test PDLC extraction guidance only against unchanged control expectations",
    )
    args = parser.parse_args()
    asyncio.run(run(args.output, args.extraction_trial))
