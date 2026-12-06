"""Summarize the focused timeout / restart / late employee run from database reads."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def result(receipt):
    cases = json.loads((ROOT / "grading-key.json").read_text())
    source = next(row for row in cases if row["tenant_alias"] == "A" and row["phase"] == "late-link")
    destination = next(row for row in cases if row["tenant_alias"] == "A" and row["case"] == "late destination")
    st, sk, rel, dt, dk = source["expected_business_edges"][0]
    node, employee = f"{st}:{sk}", f"{dt}:{dk}"
    states = {}
    for phase in ("after_timeout","after_restart_before_employee","after_employee","after_repeat"):
        snap = receipt[phase]
        events = [e[0] for e in snap["Events"]]
        nodes = {row[1] for row in snap["GraphNodes"]}
        edges = {tuple(row[:3]) for row in snap["GraphEdges"]}
        states[phase] = {
            "source_event_copies": events.count(source["event_id"]), "employee_event_copies": events.count(destination["event_id"]),
            "approval_present": node in nodes, "employee_present": employee in nodes,
            "approval_cites_source": (node,"DERIVED_FROM",source["event_id"]) in edges,
            "expected_signer_link_present": (node,rel,employee) in edges,
        }
    if not receipt["timeout_pending"] or states["after_timeout"]["source_event_copies"] != 1:
        raise ValueError("Injected timeout did not leave a durable pending event")
    if states["after_restart_before_employee"]["employee_present"] or not states["after_employee"]["employee_present"]:
        raise ValueError("Late destination order was not established")
    if receipt["lease"].get("cleanup") != "verified":
        raise ValueError("Unverified cleanup")
    return {"tenant":receipt["tenant"], "pending_after_timeout":len(receipt["timeout_pending"]),
            "states":states, "pending_at_end":len(receipt["final_pending"]),
            "replay_identical":receipt["after_repeat"] == receipt["after_employee"],
            "late_link_outcome":"recovered" if states["after_repeat"]["expected_signer_link_present"] else "missing",
            "cleanup":receipt["lease"]["cleanup"]}


if __name__ == "__main__":
    summary = result(json.loads((ROOT / "hosted-A-recovery.json").read_text()))
    (ROOT / "recovery-result.json").write_text(json.dumps(summary, indent=2)+"\n")
