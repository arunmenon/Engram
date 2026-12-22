"""Compare ways of finding every ontology a question needs: ``out/ontology-set.json``.

Routing decides which ontologies' records an answer draws on, and from that
whether the question is single- or cross-ontology. Options compared:

  domain@t        the first routing request's domain scores, at threshold t
  needs_record@t  a reworded question per domain: does the answer need one of
                  its records, even if the request is mainly about another
  multi           one direct question: more than one domain? (single/cross only)
  links@t         one question per relationship; the ontologies at both ends
  capability      the ontologies of the record types the chosen capabilities
                  are bound to (no extra request)
  seeds           the ontologies of the records the unrouted search started
                  from, plus domain@0.7 (no extra request)
  combinations of the above

needs_record, multi and links share one extra request per question.

Run: ``python experiments/task_retrieval/explore_ontology_set.py --max-new-requests N``
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from statistics import median

from decision_payloads import decision_input

from pipeline import HERE
from route import Receipts, load_credential_file

PROVIDERS = ("jev", "openai")
DOMAINS = {
    "finance": "Finance: vendor invoices (amount, currency, supplier, settlement)",
    "procure": "Procurement: purchase orders and their approvals",
    "hr": "Human Resources: employees and their employment status",
    "security": "Security: access grants to systems and resources",
    "support": "Customer Support: support tickets from customer accounts",
    "incops": "Incident Operations: incidents, their updates, resolution and root cause",
    "sales": "Sales: deals, handoffs to engineering and sales commitments",
    "pdlc": "Software Delivery: code changes, reviews, deployments, releases and work items",
}
LINKS = {
    "invoice_order": ("a vendor invoice and the purchase order it bills", ("finance", "procure")),
    "approval_employee": ("an approval and the employee who signed it", ("procure", "hr")),
    "grant_employee": ("an access grant and the employee who holds it", ("security", "hr")),
    "ticket_incident": (
        "a support ticket and the incident it was raised to",
        ("support", "incops"),
    ),
    "incident_deployment": ("an incident and the deployment tied to it", ("incops", "pdlc")),
    "deal_change": ("a deal and the code change requested for it", ("sales", "pdlc")),
    "commitment_release": (
        "a sales commitment and the release that delivers it",
        ("sales", "pdlc"),
    ),
}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--max-new-requests", type=int, default=0)
    parser.add_argument("--credential-file", type=Path)
    args = parser.parse_args()
    if args.credential_file:
        load_credential_file(args.credential_file)
    questions = json.loads((HERE / "inputs" / "questions.json").read_text())
    key = json.loads((HERE / "inputs" / "answer-key.json").read_text())
    decisions = {
        (d["id"], d["provider"]): d
        for d in json.loads((HERE / "out" / "decisions.json").read_text())
    }
    candidates = json.loads((HERE / "out" / "candidates.json").read_text())["questions"]
    catalogue = json.loads((HERE / "out" / "catalogue.json").read_text())["capabilities"]
    packs_of_capability = {
        name: {ontology if ":" not in t else t.split(":")[0] for t in entry["start_types"]}
        for ontology, entries in catalogue.items()
        for name, entry in entries.items()
    }
    receipts = Receipts(HERE / "cache" / "provider-receipts.jsonl", args.max_new_requests)
    predicates = {
        **{f"needs_{name}": f"Does a complete answer need at least one record kept by this domain, even if the request is mainly about another domain? {text}" for name, text in DOMAINS.items()},
        "multi": "Does a complete answer need records from more than one of these domains: " + "; ".join(DOMAINS.values()) + "?",
        **{f"link_{name}": f"Does answering the request need the connection between {text}?" for name, (text, _ends) in LINKS.items()},
    }  # fmt: skip
    answerable = [q for q in questions if key[q["id"]]["expected_outcome"] == "answer"]
    report: dict = {"extra_request": {}, "options": {}}
    for provider in PROVIDERS:
        chosen: dict[str, dict[str, set[str] | bool]] = {}
        times = []
        for question in answerable:
            qid = question["id"]
            decision = decisions[(qid, provider)]
            if decision["state"] != "scored":
                continue
            text = decision_input(
                question["question"], question.get("prior_turns", []), include_history=True
            )
            receipt = receipts.score(provider, text, predicates, "ontology_set", qid)
            if "scores" not in receipt:
                continue
            times.append(receipt.get("elapsed_ms") or 0)
            scores = receipt["scores"]
            domain = decision["domain_scores"]
            top = max(domain, key=lambda name: domain[name])
            options: dict[str, set[str] | bool] = {}
            for t in (0.7, 0.5, 0.3):
                options[f"domain@{t}"] = {n for n, v in domain.items() if v >= t} | {top}
                options[f"needs_record@{t}"] = {n for n in DOMAINS if scores[f"needs_{n}"] >= t} | {
                    top
                }
                options[f"links@{t}"] = {
                    e for n, (_x, ends) in LINKS.items() if scores[f"link_{n}"] >= t for e in ends
                } | {top}
            options["multi"] = scores["multi"] >= 0.5
            capabilities = [
                name for score, name in decision["ranked_capabilities"] if score >= 0.7
            ] or [name for _s, name in decision["ranked_capabilities"][:1]]
            options["capability"] = {
                p for name in capabilities for p in packs_of_capability.get(name, ())
            } | {top}
            seeds = set(candidates[qid]["seeds"])
            options["seeds"] = {
                r["pack"] for r in candidates[qid]["records"] if r["id"] in seeds and r["pack"]
            } | options["domain@0.7"]
            options["capability+seeds"] = options["capability"] | options["seeds"]
            options["capability+links@0.5"] = options["capability"] | options["links@0.5"]
            options["capability+seeds+links@0.5"] = (
                options["capability+seeds"] | options["links@0.5"]
            )
            options["needs_record@0.5+capability+seeds"] = (
                options["needs_record@0.5"] | options["capability+seeds"]
            )
            chosen[qid] = options
        report["extra_request"][provider] = {
            "requests": len(times),
            "median_ms": round(median(times)) if times else None,
        }
        for split in ("development", "held_out"):
            ids = [q["id"] for q in answerable if q["split"] == split and q["id"] in chosen]
            for name in next(iter(chosen.values())):
                covers = exact = kind = extra = 0
                for qid in ids:
                    need = set(key[qid]["ontologies"])
                    got = chosen[qid][name]
                    if isinstance(got, bool):
                        kind += got == (len(need) > 1)
                        continue
                    covers += got >= need
                    exact += got == need
                    kind += (len(got) > 1) == (len(need) > 1)
                    extra += len(got - need)
                row = {"questions": len(ids), "single_or_cross_right": kind}
                if name != "multi":
                    row.update(
                        {
                            "covers_all_needed": covers,
                            "exactly_right": exact,
                            "extra_per_question": round(extra / len(ids), 2),
                        }
                    )
                # The same counts for questions the key says need one ontology, and several
                for scope, wanted in (("single_ontology", False), ("cross_ontology", True)):
                    members = [qid for qid in ids if (len(key[qid]["ontologies"]) > 1) == wanted]
                    got_sets = [(chosen[qid][name], set(key[qid]["ontologies"])) for qid in members]
                    row[scope] = {
                        "questions": len(members),
                        "single_or_cross_right": sum(
                            (got if isinstance(got, bool) else len(got) > 1) == wanted
                            for got, _need in got_sets
                        ),
                    }
                    if name != "multi":
                        row[scope]["covers_all_needed"] = sum(got >= need for got, need in got_sets)
                report["options"].setdefault(provider, {}).setdefault(name, {})[split] = row
    (HERE / "out" / "ontology-set.json").write_text(json.dumps(report, indent=1) + "\n")
    for provider in PROVIDERS:
        for name, rows in report["options"][provider].items():
            h = rows["held_out"]
            print(f"{provider:6} {name:36} held " + " | ".join(
                f"{scope[:6]} n={h[scope]['questions']} kind {h[scope]['single_or_cross_right']} covers {h[scope].get('covers_all_needed', '-')}"
                for scope in ("single_ontology", "cross_ontology")
            ))  # fmt: skip
    print(json.dumps({"new_requests": receipts.new_requests, **report["extra_request"]}))
    for provider in PROVIDERS:
        for name, rows in report["options"][provider].items():
            d, h = rows["development"], rows["held_out"]
            print(
                f"{provider:6} {name:36} dev covers {d.get('covers_all_needed', '-')}/{d['questions']} kind {d['single_or_cross_right']}/{d['questions']} | held covers {h.get('covers_all_needed', '-')}/{h['questions']} exact {h.get('exactly_right', '-')} kind {h['single_or_cross_right']}/{h['questions']} extra {h.get('extra_per_question', '-')}"
            )


if __name__ == "__main__":
    main()
