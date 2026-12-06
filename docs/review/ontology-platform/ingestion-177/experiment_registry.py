"""Construct the two frozen pack configurations used by the ingestion experiment."""

from pathlib import Path

from context_graph.domain.ontology import OntologyRegistry, Pack
from context_graph.ontology.loader import load_pack_file
from context_graph.workbench.journey_runner import frozen_registry

PACKS = Path(__file__).resolve().parents[1] / "jev-evaluation/eight-domain"
PROPOSALS = {
    "procure": {
        "Approval": "An explicitly completed purchase order approval, including its stated identifiers and date.",
        "APPROVED_BY": "The employee explicitly identified as signing the purchase order approval.",
    },
    "finance": {
        "VendorInvoice": "A vendor invoice identified in the source, with its stated supplier, amount, currency and settlement date.",
    },
}


def experiment_registry(*, configured: bool) -> OntologyRegistry:
    packs = [p for p in frozen_registry().packs if p.name in {"core", "pdlc"}]
    for path in sorted(PACKS.glob("*.pack.yaml")):
        pack = load_pack_file(path)
        if configured and pack.name in PROPOSALS:
            data = pack.model_dump()
            data["pack"]["version"] = "1.1.1"
            if pack.name == "procure":
                data["events"]["application.notification"] = {
                    "handling": "processed",
                    "payload_contract": {
                        "version": 1,
                        "properties": {"text": {"type": "string", "required": True}},
                        "additional_fields": "preserve",
                    },
                }
            sources = ["core:agent.invoke", "core:observation.input", "core:tool.execute"]
            sources.append("application.notification" if pack.name == "procure" else "procure:application.notification")
            data["extraction"] = {
                "sources": sources,
                "propose": {name: {"description": description} for name, description in PROPOSALS[pack.name].items()},
            }
            pack = Pack.model_validate(data)
        packs.append(pack)
    return OntologyRegistry(packs)
