"""Render the revised domain trees from stable original IDs and explicit review amendments."""
import json
import re
from collections import defaultdict
from pathlib import Path

from verify_catalogue import ALIASES, ROOT, inventory

NAMES = {"finance":"Finance", "procure":"Procurement", "hr":"Human Resources",
         "security":"Security", "support":"Customer Support", "incops":"Incident Operations",
         "sales":"Sales", "pdlc":"Software Delivery"}


def revised_jobs():
    original = inventory()
    rows = {key:dict(row, source="Neon discovery") for key,row in original.items()}
    a = json.loads((ROOT / "reviews/neon-amendments.json").read_text())
    for add in a["additions"]:
        key = add["id"]
        assert key not in rows
        rows[key] = dict(id=key,pack=ALIASES[add["domain"]],capability=add["parent_capability"],
                         title=add["title"],question=add["question"],source="Fable review; Neon reconciliation")
    for split in a["splits"]:
        parent = rows.pop(split["parent_id"])
        for child in split["children"]:
            key = child["id"]
            assert key not in rows and key.startswith(parent["id"])
            rows[key] = dict(parent,id=key,parent=parent["id"],title=child["title"],
                             evidence_needed=child["proof"],source="Fable review; Neon reconciliation")
    for move in a["regroup"]:
        rows[move["id"]]["capability"] = move["business_capability"]
    rows["FIN-AP-11"]["capability"] = rows["FIN-AP-12c"]["capability"]
    rows["PRC-PO-12"]["capability"] = "Vendor governance · scope pending"
    for key in ("SEC-ACC-11a", "SEC-ACC-11b"):
        rows[key]["capability"] = "Access recertification"
    rows["INC-OPS-04"].update(title="Recorded mitigation options and actions taken",
                              question="Which mitigation options were recorded, and which action was taken?")
    rows["HR-EMP-12"].update(title="Audit late entries against HR effective dates",
                             question="Which HR changes were entered after their effective dates?")
    for correction in json.loads((ROOT / "final-review-jobs.json").read_text()):
        assert correction["id"] not in rows
        rows[correction["id"]] = correction
    for row in rows.values():
        row["capability"] = re.sub(r"^C\d+\. ", "", row["capability"])
    rows["HR-EMP-01"].update(title="Worker classification lookup",
                             question="What worker classification is recorded for this employee?")
    rows["SEC-ACC-05"]["question"] = "Can one person both approve a purchase and release its payment?"
    rows["HR-EMP-06"]["question"] = "When should access end for this worker, and which authorized source confirms the cutoff?"
    return rows


def render(rows):
    grouped = defaultdict(lambda: defaultdict(list))
    for key,row in sorted(rows.items()):
        capability = re.sub(r"^C\d+\. ","",row["capability"])
        grouped[row["pack"]][capability].append(row)
    text = ["# Revised business task trees", "",
            "These are candidate jobs for the synthetic tenant. Read each tree from domain to capability to task. Stable IDs trace each leaf to discovery, review and its evidence requirement. Owner sign-off is pending.", ""]
    for pack in NAMES:
        text += ["## "+NAMES[pack], ""]
        for capability, children in grouped[pack].items():
            text.append("- **"+capability+"**")
            for child in children:
                text.append("  - "+child["id"]+" · "+child["title"])
        text.append("")
    return "\n".join(text)


if __name__ == "__main__":
    print(render(revised_jobs()))
