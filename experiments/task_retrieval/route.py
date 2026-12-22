"""Ask each decision model to narrow every question: ontology, shared intent, then task.

Step one scores the flat catalogue (ontologies, clarification, intents). Step two
scores, for each selected ontology (at most three), that ontology's active tasks.
A choice is made at 0.70, the threshold of the earlier routing evaluation.

Every provider answer is kept in ``cache/provider-receipts.jsonl`` by request
hash; a stored answer is never requested again, so with the cache present this
needs no credentials. New requests need ``TYPESAFE_API_KEY``,
``OPENAI_API_KEY`` and, for the ``gemini`` provider, ``GEMINI_API_KEY``
(``--credential-file`` reads NAME=value lines).

Run: ``python experiments/task_retrieval/route.py --questions inputs/questions.json``
"""

from __future__ import annotations

import argparse
import json
import os
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from decision_payloads import decision_input
from pipeline import HERE, PROVIDERS
from provider_observation import CONFIG, encode_request, observe

SELECT = 0.70
MAX_ONTOLOGIES_FOLLOWED = 3
STEP_FIELDS = ("step", "http_status", "error", "elapsed_ms", "usage", "request_sha256")


def load_credential_file(path: Path) -> None:
    for line in path.read_text().splitlines():
        line = line.strip().removeprefix("export ").strip()
        if "=" in line and not line.startswith("#"):
            name, value = line.split("=", 1)
            os.environ.setdefault(name.strip(), value.strip().strip("'\""))


class Receipts:
    def __init__(self, path: Path, max_new_requests: int) -> None:
        self.path, self.lock, self.remaining = path, threading.Lock(), max_new_requests
        self.stored: dict[tuple[str, str], dict] = {}
        self.new_requests = 0
        if path.exists():
            for line in path.read_text().splitlines():
                receipt = json.loads(line)
                if receipt.get("http_status") == 200 and "scores" in receipt:
                    self.stored[(receipt["provider"], receipt["request_sha256"])] = receipt

    def score(
        self, provider: str, text: str, predicates: dict[str, str], step: str, question_id: str
    ) -> dict:
        _, fingerprint = encode_request(provider, text, predicates)
        with self.lock:
            if (provider, fingerprint) in self.stored:
                return {**self.stored[(provider, fingerprint)], "step": step}
            if not os.environ.get(CONFIG[provider][2]):
                raise RuntimeError(
                    f"{CONFIG[provider][2]} is not set and this answer is not cached"
                )
            if self.remaining <= 0:
                raise RuntimeError("request allowance for this run is used up")
            self.remaining -= 1
            self.new_requests += 1
        receipt = observe(
            provider, text, predicates, allowed_input_hashes={fingerprint}, timeout_s=60
        )
        receipt.update({"step": step, "question_id": question_id})
        with self.lock:
            with self.path.open("a") as handle:
                handle.write(json.dumps(receipt, ensure_ascii=False, sort_keys=True) + "\n")
            if receipt.get("http_status") == 200 and "scores" in receipt:
                self.stored[(provider, fingerprint)] = receipt
        return receipt


def route(question: dict, provider: str, catalogue: dict, receipts: Receipts) -> dict:
    text = decision_input(
        question["question"], question.get("prior_turns", []), include_history=True
    )
    result: dict = {
        "id": question["id"],
        "provider": provider,
        "steps": [],
        "tasks": [],
        "capabilities": [],
    }
    flat = receipts.score(provider, text, catalogue["flat_questions"], "flat", question["id"])
    result["steps"].append({name: flat.get(name) for name in STEP_FIELDS})
    if "scores" not in flat:
        result["state"] = "provider_unavailable"
        return result
    scores = flat["scores"]
    domain_scores = {
        k.removeprefix("domain_"): v for k, v in scores.items() if k.startswith("domain_")
    }
    intent_scores = {
        k.removeprefix("intent_"): v for k, v in scores.items() if k.startswith("intent_")
    }
    shared = {name: intent_scores[name] for name in catalogue["shared_intents"]}
    best_shared = max(shared, key=lambda name: shared[name])
    result.update(
        {
            "state": "scored",
            "domain_scores": domain_scores,
            "needs_clarification": scores["needs_clarification"],
            "shared_intent_scores": shared,
            "shared_intent": best_shared if shared[best_shared] >= SELECT else None,
            "domains": sorted(
                (name for name, value in domain_scores.items() if value >= SELECT),
                key=lambda name: -domain_scores[name],
            ),
        }
    )
    for ontology in result["domains"][:MAX_ONTOLOGIES_FOLLOWED]:
        tasks = catalogue["tasks"].get(ontology, {})
        if not tasks:
            continue
        task_ids = sorted(tasks)
        predicates = {
            f"task_{index:02d}": tasks[task]["question"] for index, task in enumerate(task_ids)
        }
        receipt = receipts.score(provider, text, predicates, "task", question["id"])
        result["steps"].append({name: receipt.get(name) for name in STEP_FIELDS})
        if "scores" not in receipt:
            continue
        task_scores = {
            task: receipt["scores"][f"task_{index:02d}"] for index, task in enumerate(task_ids)
        }
        chosen = sorted(
            (t for t, v in task_scores.items() if v >= SELECT), key=lambda t: -task_scores[t]
        )
        result["tasks"].append({"ontology": ontology, "task_scores": task_scores, "chosen": chosen})
        # The same ontologies, scored at L3: the capabilities bound to graph elements
        entries = catalogue.get("capabilities", {}).get(ontology, {})
        capability_ids = sorted(entries)
        if capability_ids:
            predicates = {
                f"capability_{index:02d}": entries[capability]["question"]
                for index, capability in enumerate(capability_ids)
            }
            receipt = receipts.score(provider, text, predicates, "capability", question["id"])
            result["steps"].append({name: receipt.get(name) for name in STEP_FIELDS})
            if "scores" in receipt:
                result["capabilities"].append(
                    {
                        "ontology": ontology,
                        "scores": {
                            capability: receipt["scores"][f"capability_{index:02d}"]
                            for index, capability in enumerate(capability_ids)
                        },
                    }
                )
    ranked = sorted(
        (
            (entry["task_scores"][task], task)
            for entry in result["tasks"]
            for task in entry["chosen"]
        ),
        reverse=True,
    )
    result["chosen_tasks"] = [task for _score, task in ranked]
    # Every scored task and capability, best first; the arms apply their own rule
    result["ranked_tasks"] = sorted(
        (
            (score, task)
            for entry in result["tasks"]
            for task, score in entry["task_scores"].items()
        ),
        reverse=True,
    )
    result["ranked_capabilities"] = sorted(
        (
            (score, name)
            for entry in result["capabilities"]
            for name, score in entry["scores"].items()
        ),
        reverse=True,
    )
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--questions", type=Path, default=HERE / "inputs" / "questions.json")
    parser.add_argument("--catalogue", type=Path, default=HERE / "out" / "catalogue.json")
    parser.add_argument("--receipts", type=Path, default=HERE / "cache" / "provider-receipts.jsonl")
    parser.add_argument("--out", type=Path, default=HERE / "out" / "decisions.json")
    parser.add_argument("--credential-file", type=Path)
    parser.add_argument("--max-new-requests", type=int, default=0)
    parser.add_argument("--providers", nargs="*", default=list(PROVIDERS))
    parser.add_argument("--workers", type=int, default=6)
    args = parser.parse_args()
    if args.credential_file:
        load_credential_file(args.credential_file)
    catalogue = json.loads(args.catalogue.read_text())
    questions = json.loads(args.questions.read_text())
    receipts = Receipts(args.receipts, args.max_new_requests)
    jobs = [(question, provider) for question in questions for provider in args.providers]
    with ThreadPoolExecutor(args.workers) as pool:
        results = list(pool.map(lambda job: route(job[0], job[1], catalogue, receipts), jobs))
    args.out.write_text(json.dumps(results, indent=1, ensure_ascii=False) + "\n")
    usage: dict[str, dict[str, int]] = {}
    for result in results:
        totals = usage.setdefault(result["provider"], {"requests": 0})
        for step in result["steps"]:
            totals["requests"] += 1
            for name, value in (step.get("usage") or {}).items():
                if isinstance(value, int):
                    totals[name] = totals.get(name, 0) + value
    print(json.dumps({"jobs": len(jobs), "new_requests": receipts.new_requests, "usage": usage}))


if __name__ == "__main__":
    main()
