"""Ask a language model for the vocabulary of the company dataset, once, and save it.

``build_company.py`` decides the facts (who, what, when, which links). The words those
facts are written in come from here, because two independent reviews found that
hand-written phrase lists make hundreds of records read alike and leave linked records
with nothing in common. This step asks a model for:

- a profile of each of the company's services: its stack, file layout, the topics its
  engineers work on (and which a customer would recognise), and how it fails;
- invented supplier and customer names, by kind and industry;
- pools of everyday phrases (support requests, purchase descriptions, closing notes,
  incident updates and resolutions).

The answers are cached by request, and the result is written to
``company/inputs/world.json``, which is committed: after that the generator needs no
model. Needs ``OPENAI_API_KEY`` only for requests not yet cached.

Run: ``python experiments/task_retrieval/write_company_world.py``
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import os
import sys
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parent
HERE = ROOT / "company"
CACHE = HERE / "cache" / "world-answers.jsonl"
MODEL = {
    "model": "gpt-6-luna",
    "reasoning": {"effort": "low"},
    "store": False,
    "text": {"format": {"type": "json_object"}},
    "max_output_tokens": 12000,
}
ENDPOINT = "https://api.openai.com/v1/responses"
SERVICE_GROUPS = {
    "commerce": ["checkout", "payments", "pricing", "carts", "coupons", "tax", "returns", "invoicing",
                 "subscriptions", "ledger", "billing", "inventory", "shipping", "catalog"],  # fmt: skip
    "identity": ["identity", "sessions", "profiles", "consent", "onboarding", "addresses", "fraud", "audit"],
    "messaging": ["notifications", "messaging", "webhooks", "partners", "gateway", "scheduler"],
    "insight": ["search", "reporting", "analytics", "exports", "imports", "recommendations", "reviews",
                "experiments", "media", "geocoding", "loyalty", "wishlists"],  # fmt: skip
}
ROOT_CAUSES = ["a bad deploy", "an expired certificate", "a config mistake", "a traffic spike", "a database lock",
               "a full disk", "a slow upstream provider", "a cache stampede", "a memory leak", "a bad data migration"]  # fmt: skip
SUPPLIER_KINDS = {
    "cloud": 20, "software": 105, "recruiting": 28, "legal": 18, "hardware": 35, "travel": 35,
    "facilities": 35, "contractor": 50, "insurance": 24,
}  # fmt: skip
INDUSTRIES = ["retail", "logistics", "food and grocery", "healthcare", "airlines and travel", "media",
              "banking", "automotive", "hotels", "pharma", "energy", "education", "games", "insurance",
              "telecom", "consumer goods"]  # fmt: skip
COMPANY = (
    "Acme is a fictional 600-person software company that sells an online commerce platform to "
    "other businesses. Its engineers run about 40 backend services. Everything you write is for a "
    "synthetic test dataset and must be invented."
)


def requests() -> dict[str, str]:
    """Every request this step makes: name -> prompt."""
    wanted: dict[str, str] = {}
    for group, services in SERVICE_GROUPS.items():
        for start in range(0, len(services), 4):
            batch = services[start : start + 4]
            wanted[f"services/{group}/{start}"] = (
                f"{COMPANY}\n\nWrite a profile of each of these backend services in the '{group}' area: "
                f"{', '.join(batch)}.\nReturn JSON: {{\"services\": {{\"<service>\": {{"
                '"stack": [3 to 5 technologies, different services use different stacks], '
                '"layout": [24 realistic file paths in that service\'s repository, source and tests, following the stack\'s conventions], '
                '"topics": [18 objects {"topic": a specific piece of engineering work in this service as a short noun phrase (4 to 9 words, no verb at the start), '
                '"customer_feature": what a customer of the platform would call the affected capability in their own words, or null if customers never see it}], '
                '"failure_modes": [8 objects {"title": how an on-call engineer would title the incident (no service name), '
                '"customer_voice": [4 different ways a business customer would describe the same problem in a support request, none naming the service or using engineering terms], '
                f'"root_causes": [2 or 3 plausible causes chosen only from this list: {json.dumps(ROOT_CAUSES)}]}}]'
                "}}}\nMake the services clearly different from each other in vocabulary. Topics must be specific to the service, not generic chores."
            )
    for kind, count in SUPPLIER_KINDS.items():
        for part in range(0, count, 35):
            size = min(35, count - part)
            wanted[f"suppliers/{kind}/{part}"] = (
                f"{COMPANY}\n\nInvent {size} suppliers of kind '{kind}' that Acme buys from. The names must be invented; "
                "do not use the name of any real company you know of. Vary the shape of the names the way real vendor lists do: "
                "one-word brands, two-word names, acronyms, founders' surnames, names with and without a legal ending "
                "(Inc, LLC, Ltd, GmbH, B.V., S.A., Pty). About a quarter are outside the United States.\n"
                'Return JSON: {"suppliers": [{"name": str, "country": two-letter code, "sells": what Acme buys from them in 3 to 8 words, '
                '"also_written_as": [1 or 2 other ways a clerk writes this same supplier on an invoice: an abbreviation, a different legal ending, different punctuation or capitals, a trading name]}]}'
                f"\nThis is batch {part // 35 + 1} for this kind; make the names unlike common examples."
            )
    for index, industry in enumerate(INDUSTRIES):
        wanted[f"accounts/{index}"] = (
            f"{COMPANY}\n\nInvent 38 customers of Acme in the '{industry}' industry. The names must be invented; do not use the "
            "name of any real company you know of. Vary the shape of the names. A few should be subsidiaries or regional arms of "
            "another customer in your list (sharing a word), since real customer lists have those.\n"
            'Return JSON: {"accounts": [{"name": str, "region": "na" | "emea" | "apac", '
            '"also_written_as": [1 or 2 other ways staff write this same customer: abbreviation, different legal ending, trading name]}]}'
        )
    for part in range(6):
        wanted[f"support/{part}"] = (
            f"{COMPANY}\n\nWrite 40 different everyday support requests that Acme's business customers send, which are NOT caused by an outage: "
            "how-to questions, billing and invoice questions, account and user administration, feature requests, minor bugs, contract and compliance requests. "
            "Write each the way the support agent logs it: one or two short sentences, plain, sometimes terse, sometimes with a detail. "
            "Do not name the customer. Vary length and tone.\n"
            f'Return JSON: {{"requests": [str]}}\nThis is batch {part + 1} of 6; cover different subjects from a typical first batch.'
        )
    for kind in SUPPLIER_KINDS:
        wanted[f"purchases/{kind}"] = (
            f"{COMPANY}\n\nWrite 30 different one-line descriptions that appear on Acme's purchase orders to suppliers of kind '{kind}'. "
            "Each names what is being bought, with a detail such as a quantity, a period, a team or a project. Some are terse.\n"
            'Return JSON: {"descriptions": [str]}'
        )
    wanted["sales"] = (
        f"{COMPANY}\n\nWrite phrases a sales team logs in its CRM. Return JSON: "
        '{"won_notes": [40 different short closing notes for deals that were won], '
        '"lost_notes": [40 different short closing notes for deals that were lost], '
        '"deal_summaries": [40 different templates for a one-sentence deal summary; each contains the placeholder {need} for what the customer wants and may not contain the customer name], '
        '"handoff_notes": [30 different templates for a note handing a won deal to engineering; each contains the placeholder {need}; no customer name]}'
    )
    wanted["incidents"] = (
        f"{COMPANY}\n\nWrite phrases on-call engineers post while handling an incident. Return JSON: "
        '{"investigating": [25 different short updates posted while still looking for the cause], '
        '"identified": [25 posted when the failing part has been found], '
        '"mitigating": [25 posted while a fix or rollback is being applied], '
        '"monitoring": [25 posted when things are recovering and being watched], '
        f'"resolutions": {{each of these causes as a key: {json.dumps(ROOT_CAUSES)}, each with a list of 12 different one-sentence resolution summaries that fit that cause}}}}'
    )
    return wanted


def cached() -> dict[str, dict]:
    answers = {}
    if CACHE.exists():
        for line in CACHE.read_text().splitlines():
            row = json.loads(line)
            answers[row["request_sha256"]] = row["answer"]
    return answers


async def fetch_missing(missing: dict[str, str], concurrency: int) -> dict:
    usage = {"calls": 0, "failed": 0, "input_tokens": 0, "output_tokens": 0}
    gate = asyncio.Semaphore(concurrency)
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    headers = {"Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}"}
    async with httpx.AsyncClient(headers=headers, timeout=240, trust_env=False) as client:

        async def fetch(name: str, prompt: str) -> None:
            async with gate:
                for attempt in range(4):
                    try:
                        response = await client.post(ENDPOINT, json=MODEL | {"input": prompt})
                        if response.status_code in (429, 500, 502, 503, 504):
                            raise RuntimeError(f"HTTP {response.status_code}")
                        response.raise_for_status()
                        result = response.json()
                        if result.get("model") != MODEL["model"] or result.get("status") != "completed":
                            raise RuntimeError("incomplete answer or another model")
                        text = "".join(
                            part.get("text", "")
                            for item in result["output"] if item.get("type") == "message"
                            for part in item.get("content", [])
                        )  # fmt: skip
                        answer = json.loads(text)
                        digest = hashlib.sha256(prompt.encode()).hexdigest()
                        with CACHE.open("a") as handle:
                            row = {"request": name, "request_sha256": digest, "answer": answer}
                            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
                        usage["calls"] += 1
                        usage["input_tokens"] += result.get("usage", {}).get("input_tokens", 0)
                        usage["output_tokens"] += result.get("usage", {}).get("output_tokens", 0)
                        return
                    except Exception as error:  # noqa: BLE001 - retried, then counted
                        last = error
                        await asyncio.sleep(3 * (attempt + 1))
                usage["failed"] += 1
                print(f"failed: {name}: {type(last).__name__}", file=sys.stderr)

        await asyncio.gather(*(fetch(name, prompt) for name, prompt in missing.items()))
    return usage


def assemble(wanted: dict[str, str], answers: dict[str, dict]) -> dict:
    """One file the generator reads; malformed entries are dropped and counted."""
    world: dict = {"model": MODEL["model"], "services": {}, "suppliers": [], "accounts": [], "support_requests": [],
                   "purchases": {}, "dropped": 0}  # fmt: skip
    group_of = {service: group for group, names in SERVICE_GROUPS.items() for service in names}
    seen_names: set[str] = set()

    def company(entry: dict, extra: dict) -> dict | None:
        name = str(entry.get("name", "")).strip()
        if not name or name.lower() in seen_names:
            world["dropped"] += 1
            return None
        seen_names.add(name.lower())
        other = [str(a).strip() for a in entry.get("also_written_as") or [] if str(a).strip() and str(a).strip() != name]
        return {"name": name, "also_written_as": other[:2], **extra}

    for name, prompt in wanted.items():
        answer = answers[hashlib.sha256(prompt.encode()).hexdigest()]
        section = name.split("/")[0]
        if section == "services":
            for service, profile in answer["services"].items():
                if service not in group_of:
                    world["dropped"] += 1
                    continue
                modes = [
                    {"title": m["title"], "customer_voice": list(m["customer_voice"]),
                     "root_causes": [c for c in m["root_causes"] if c in ROOT_CAUSES] or ["a config mistake"]}
                    for m in profile["failure_modes"] if m.get("title") and m.get("customer_voice")
                ]  # fmt: skip
                topics = [{"topic": t["topic"], "customer_feature": t.get("customer_feature")} for t in profile["topics"] if t.get("topic")]
                world["services"][service] = {"group": group_of[service], "stack": list(profile["stack"]),
                                              "layout": list(profile["layout"]), "topics": topics, "failure_modes": modes}  # fmt: skip
        elif section == "suppliers":
            kind = name.split("/")[1]
            for entry in answer["suppliers"]:
                made = company(entry, {"kind": kind, "country": str(entry.get("country", "US")).upper()[:2], "sells": entry.get("sells", "")})
                if made:
                    world["suppliers"].append(made)
        elif section == "accounts":
            industry = INDUSTRIES[int(name.split("/")[1])]
            for entry in answer["accounts"]:
                region = entry.get("region") if entry.get("region") in ("na", "emea", "apac") else "na"
                made = company(entry, {"industry": industry, "region": region})
                if made:
                    world["accounts"].append(made)
        elif section == "support":
            world["support_requests"] += [str(text) for text in answer["requests"] if str(text).strip()]
        elif section == "purchases":
            world["purchases"][name.split("/")[1]] = [str(text) for text in answer["descriptions"] if str(text).strip()]
        elif section == "sales":
            world["sales"] = {
                "won_notes": list(answer["won_notes"]), "lost_notes": list(answer["lost_notes"]),
                "deal_summaries": [t for t in answer["deal_summaries"] if "{need}" in t],
                "handoff_notes": [t for t in answer["handoff_notes"] if "{need}" in t],
            }  # fmt: skip
        elif section == "incidents":
            world["incident_updates"] = {stage: list(answer[stage]) for stage in ("investigating", "identified", "mitigating", "monitoring")}
            world["resolutions"] = {cause: list(answer["resolutions"].get(cause) or []) for cause in ROOT_CAUSES}
    world["support_requests"] = list(dict.fromkeys(world["support_requests"]))
    return world


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--concurrency", type=int, default=8)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    wanted = requests()
    answers = cached()
    missing = {n: p for n, p in wanted.items() if hashlib.sha256(p.encode()).hexdigest() not in answers}
    print(json.dumps({"requests": len(wanted), "cached": len(wanted) - len(missing), "to_ask": len(missing)}))
    if args.dry_run:
        return 0
    if missing:
        if "OPENAI_API_KEY" not in os.environ:
            print("OPENAI_API_KEY is not set", file=sys.stderr)
            return 1
        usage = asyncio.run(fetch_missing(missing, args.concurrency))
        print(json.dumps(usage))
        if usage["failed"]:
            return 1
        answers = cached()
    world = assemble(wanted, answers)
    (HERE / "inputs").mkdir(parents=True, exist_ok=True)
    (HERE / "inputs" / "world.json").write_text(json.dumps(world, ensure_ascii=False, indent=1) + "\n")
    print(json.dumps({
        "services": len(world["services"]),
        "topics": sum(len(s["topics"]) for s in world["services"].values()),
        "failure_modes": sum(len(s["failure_modes"]) for s in world["services"].values()),
        "suppliers": len(world["suppliers"]), "accounts": len(world["accounts"]),
        "support_requests": len(world["support_requests"]),
        "purchase_descriptions": sum(len(v) for v in world["purchases"].values()),
        "resolutions": sum(len(v) for v in world.get("resolutions", {}).values()),
        "dropped": world["dropped"],
    }))  # fmt: skip
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
