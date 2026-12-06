"""Audit provenance, job coverage and retained intent bindings in both directions."""
import json
import re
from pathlib import Path

from inspect_packs import FIXTURE, SHARED, inspect

ROOT = Path(__file__).resolve().parent
ALIASES = {"FIN-AP": "finance", "PRC-PO": "procure", "HR-EMP": "hr", "SEC-ACC": "security",
           "SUP-TKT": "support", "INC-OPS": "incops", "SLS-DL": "sales", "SWD-REL": "pdlc"}


def inventory():
    jobs = {}
    capability = None
    for line in (ROOT / "reviews/neon-domain-inventory.md").read_text().splitlines():
        heading = re.match(r"^  - \*\*C\d+\. (.*?)\*\*", line)
        if heading:
            capability = heading[1]
        m = re.match(r"^    - `([A-Z]+-[A-Z]+-\d+)` — (.*) — \*[\"“](.*?)[\"”]\*", line)
        if m:
            key, title, question = m.groups()
            assert capability and key not in jobs
            jobs[key] = {"id": key, "pack": ALIASES[key.rsplit("-", 1)[0]], "capability": capability,
                         "title": title.split(" `")[0], "question": question}
    declared_ids = re.findall(r"^    - `([A-Z]+-[A-Z]+-\d+)`", (ROOT / "reviews/neon-domain-inventory.md").read_text(), re.M)
    assert len(jobs) == len(declared_ids) == 99, set(declared_ids) - set(jobs)
    return jobs


def check_bindings(jobs):
    manifest = json.loads((FIXTURE / "manifest.json").read_text())
    packs = {}
    for name, expected in manifest["file_sha256"].items():
        path = FIXTURE / name
        packs[name.split(".")[0]] = inspect(path if path.is_file() else SHARED / name, expected)
    bindings = json.loads((ROOT / "declared-routes.json").read_text())
    expected = {f"{pack}:{task}" for pack, schema in packs.items() if pack != "core" for task in schema["intents"]}
    assert set(bindings) == expected
    for route, binding in bindings.items():
        pack, intent = route.split(":")
        schema = packs[pack]
        assert (binding["pack_version"], binding["pack_sha256"]) == (schema["version"], schema["sha256"])
        assert all(jobs[j]["pack"] == pack for j in binding["discovery_jobs"])
        assert binding["required"] and binding["forbidden"]
        if "source" in binding:
            assert binding["source"] in schema["seed_types"]
            source = schema["nodes"][binding["source"]]
            assert binding["seed_key"] == source["key"] and binding["source_writers"] == source["upserts"]
        if "edge" in binding:
            edge = schema["edges"][binding["edge"]]
            assert edge["writers"] and binding["source"] in edge["definition"]["from"]
            target_pack, target_type = binding["endpoint"].split(":")
            assert binding["endpoint"] in edge["definition"]["to"] and packs[target_pack]["nodes"][target_type]["key"]
            assert binding["edge_writers"] == edge["writers"]
            assert binding["target_key"] == packs[target_pack]["nodes"][target_type]["key"]
            assert binding["target_pack_sha256"] == packs[target_pack]["sha256"]
            assert binding["edge"] in schema["intents"][intent]["weights"]
        for setting in ("plugin", "direction"):
            if setting in binding:
                assert binding[setting] == schema["intents"][intent][setting]
    return bindings


if __name__ == "__main__":
    jobs = inventory()
    routes = check_bindings(jobs)
    print(f"{len(jobs)} inventory jobs, {len(routes)} declared routes; pinned source hashes and forward bindings checked.")
