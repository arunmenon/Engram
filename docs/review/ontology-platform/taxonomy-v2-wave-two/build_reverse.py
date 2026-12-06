"""Index exact projection writes and explicit retrieval uses by ontology element."""
from pathlib import Path
import json

HERE = Path(__file__).resolve().parent


def build():
    definitions = json.loads((HERE / "pack-index.json").read_text())["definitions"].values()
    result = {}
    for pack in definitions:
        name = pack["pack"]["name"]
        types = pack["types"]
        retrieval = pack["retrieval"]
        elements = {}
        for node, spec in types.get("nodes", {}).items():
            elements["node/" + node] = {"key": spec["key"], "uses": []}
            if node in retrieval.get("seed_types", []):
                elements["node/" + node]["uses"].append("retrieval seed")
            for field in spec.get("properties", {}):
                uses = []
                if field in spec["key"]:
                    uses.append("identity")
                if field in spec.get("text_fields", []):
                    uses.append("text matching")
                elements[f"field/{node}/{field}"] = {"uses": uses}
        for category in ("edges", "extends_core_edges"):
            for edge, spec in types.get(category, {}).items():
                uses = [intent for intent, rule in retrieval.get("intents", {}).items()
                        if edge in rule.get("weights", {})]
                elements["edge/" + edge] = {"declaration": category, "direction": spec, "uses": uses}
        for rule in pack["event_writers"]:
            for op in rule.get("upsert", []):
                node = op["type"]
                values = {**op.get("key", {}), **op.get("set", {})}
                for key in ["node/" + node] + [f"field/{node}/{f}" for f in values]:
                    if key in elements:
                        elements[key].setdefault("projection_writers", []).append(rule["event"])
            for op in rule.get("edges", []):
                key = "edge/" + op["type"]
                if key in elements:
                    elements[key].setdefault("projection_writers", []).append(rule["event"])
        result[name] = elements
    bindings = json.loads((HERE / "ontology-bindings-v2.json").read_text())["tasks"]

    def attach(pack_name, element, task):
        item = result.get(pack_name, {}).get(element)
        if item is not None:
            tasks = item.setdefault("mapped_task_ids", [])
            if task not in tasks:
                tasks.append(task)

    for row in bindings:
        task = row["task"]
        for check in row["prior_checks"]:
            direct = check.get("direct_binding")
            if direct:
                node = direct["record_type"]
                attach(row["ontology"], "node/" + node, task)
                for field in direct["complete_key"] + direct["fields"]:
                    attach(row["ontology"], f"field/{node}/{field}", task)
            for route_name, route in check["narrower_routes"].items():
                owner = route_name.split(":")[0]
                for key in ("source", "endpoint"):
                    if route.get(key):
                        value = route[key]
                        target, node = value.split(":", 1) if ":" in value else (owner, value)
                        attach(target, "node/" + node, task)
                for edge in route.get("weighted_edges", {}):
                    attach(owner, "edge/" + edge, task)
                if route.get("edge"):
                    attach(owner, "edge/" + route["edge"], task)
    for elements in result.values():
        for item in elements.values():
            item["route_audit"] = ("Referenced by an explicit lookup or declared task route"
                                   if item.get("mapped_task_ids") else
                                   "Unused by the indexed explicit task routes; may provide contextual evidence")
    return result


if __name__ == "__main__":
    out = build()
    (HERE / "reverse-projection-index.json").write_text(json.dumps(out, indent=2, sort_keys=True) + "\n")
    print(sum(map(len, out.values())), "local declarations indexed")
