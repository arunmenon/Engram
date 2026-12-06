"""Verify the frozen schedule, saved provider comparisons and hosted replay coverage."""
import hashlib
import json
import subprocess
from pathlib import Path
from study_inputs import study_inputs
from verify_hosted_replay import BASELINES, verify

ROOT = Path(__file__).resolve().parent


def load(name):
    return json.loads((ROOT/name).read_text())


def audit():
    families, _, manifest = study_inputs()
    pin = load("primary-schedule-receipt.json")["manifest_sha256"]
    assert hashlib.sha256(manifest).hexdigest() == pin
    packs = load("manifest.json")["file_sha256"]
    for filename, digest in packs.items():
        if filename in {"core.pack.yaml", "pdlc.pack.yaml"}:
            spec = f"1506f17b:src/context_graph/workbench/fixtures/pdlc/{filename}"
            content = subprocess.check_output(["git", "show", spec], cwd=ROOT)
        else:
            content = (ROOT/filename).read_bytes()
        assert hashlib.sha256(content).hexdigest() == digest
    planned = {tuple(r["slot"]):r["request_sha256"] for r in json.loads(manifest)["rows"]
               if r["slot"][-1] in {"openai","jev"}}
    actual = {}
    for split in ("dev","holdout"):
        with (ROOT/f"{split}-observations.jsonl").open() as inp:
            for r in map(json.loads,inp):
                slot = tuple(r["slot"])
                assert slot[0]==split and slot not in actual
                actual[slot]=r["receipt"]["request_sha256"]
    assert len(actual)==2880 and actual==planned
    assert len(families)==len({r["family_id"] for r in families})==80
    iso = load("hosted-equal-bundle-isolation.json")
    assert iso["a_cleanup"]["cleanup"]==iso["b_cleanup"]=="verified"
    assert load("hosted-reduced-bundle.json")["storage"]["cleanup"]=="verified"
    assert load("../feasibility/hosted-reader-check.json")["cleanup"]=="verified"
    for probe in BASELINES:
        result = verify(probe,load(f"hosted-routed-{probe}-receipt.json"))
        assert result==load(f"hosted-routed-{probe}-summary.json")
    print("Matched all 2880 paid primary observations to frozen requests; verified pack hashes, 80 families, four Spanner replay samples and cleanup.")


if __name__ == "__main__":
    audit()
