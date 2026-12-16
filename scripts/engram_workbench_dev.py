"""Start the operator workbench backend locally; optional dedicated Spanner sandbox allowlist.

Usage: ENGRAM_WORKBENCH_TOKEN=... python scripts/engram_workbench_dev.py
Use --fixture-author only for synthetic UI tests; the UI clearly labels the author.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

import uvicorn

from context_graph.workbench.api import create_app
from context_graph.workbench.models import Proposal
from context_graph.workbench.pool_config import configured_execution
from context_graph.workbench.prompt_comparison import fixture_suite
from context_graph.workbench.prompt_openai import MODEL, OpenAISandbox


def fixture_prompts(*, openai: bool = False):
    """Only synthetic binding metadata. No credentials, store opening or provider calls."""
    from context_graph.settings import Settings
    from context_graph.tenancy import TenantBinding
    from context_graph.workbench.engine import engine_revision

    bindings = []
    for tenant, pack in (("demo-delivery", "pdlc"), ("demo-purchasing", "procurement_ops")):
        settings = Settings()
        for port in ("event_log", "subscription", "graph", "keyword_index", "vector_index"):
            setattr(settings.storage, port, "spanner")
        settings.archive.enabled = False
        settings.spanner.project = "engram-fiction"
        settings.spanner.instance = "offline"
        settings.spanner.database = tenant
        settings.spanner.emulator_host = None
        settings.spanner.check_schema = True
        settings.spanner.create_if_missing = False
        settings.spanner.allow_create_on_instance = False
        settings.ontology.packs = [pack]
        settings.ontology.builtin_packs = []
        settings.ontology.pack_dirs = [
            str(Path(__file__).resolve().parents[1] / "docs/examples/procurement")
        ]
        settings.llm.prompt_manifest_digest = None
        settings.llm.model_id = "Preview fixture"
        settings.intent.use_llm = True
        settings.hyde.enabled = False
        if openai:
            settings.llm.model_id = MODEL
            settings.llm.max_tokens = 1024
            settings.llm.max_retries = 0
            settings.hyde.enabled = True
            settings.hyde.hot_path_timeout_seconds = 30
            settings.intent.timeout_seconds = 30
            settings.query.default_timeout_ms = 70000
        bindings.append(
            TenantBinding.from_settings(
                tenant, tenant, 1, settings, engine_revision=engine_revision()
            )
        )
    return {"local-operator": bindings}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--fixture-prompts",
        action="store_true",
        help="Synthetic tenant grants with scripted comparison suites",
    )
    parser.add_argument(
        "--openai-prompts",
        action="store_true",
        help="Enable explicitly confirmed paid OpenAI comparisons on synthetic prompt fixtures",
    )
    parser.add_argument("--fixture-author", action="store_true")
    parser.add_argument(
        "--spanner-pool", type=Path, help="Server-owned registered sandbox allowlist JSON"
    )
    args = parser.parse_args()
    execution = configured_execution(args.spanner_pool) if args.spanner_pool else None
    if args.openai_prompts and (
        not args.fixture_prompts or not os.environ.get("OPENAI_API_KEY", "").strip()
    ):
        parser.error("--openai-prompts requires --fixture-prompts and OPENAI_API_KEY")
    grants = fixture_prompts(openai=args.openai_prompts) if args.fixture_prompts else None
    providers = (
        {
            ("local-operator", b.tenant_id): lambda: OpenAISandbox(os.environ["OPENAI_API_KEY"])
            for b in grants["local-operator"]
        }
        if args.openai_prompts and grants
        else None
    )
    suites = (
        {
            "demo-delivery": fixture_suite("pdlc"),
            "demo-purchasing": fixture_suite("procurement_ops"),
        }
        if grants
        else None
    )
    if args.fixture_author:
        fixture = Path(__file__).resolve().parents[1] / "tests/fixtures/workbench/incident.json"
        proposal = json.loads(fixture.read_text())["proposal"]

        async def fixture_author(content):
            result = Proposal.model_validate(proposal)
            for fact in result.facts:
                for citation in fact.citations:
                    source = next((s for s in content.sources if citation.quote in s.text), None)
                    if source is not None:
                        citation.source_id = source.id
            return result

        app = create_app(
            prompt_grants=grants,
            prompt_providers=providers,
            prompt_suites=suites,
            author=fixture_author,
            model_label="TEST FIXTURE — no model calls",
            execution=execution,
        )
    else:
        app = create_app(
            execution=execution,
            prompt_grants=grants,
            prompt_providers=providers,
            prompt_suites=suites,
        )
    uvicorn.run(app, host="127.0.0.1", port=8101, access_log=False)


if __name__ == "__main__":
    main()
