"""Index exact projection writes and explicit retrieval uses by ontology element."""
from pathlib import Path
import json
import yaml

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
            for field in dict.fromkeys([*spec["key"], *spec.get("properties", {})]):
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
        for path in row.get("lookups", []):
            for ref in path["element_refs"]:
                owner, element = ref.split("/", 1)
                assert element in result[owner], ref
                attach(owner, element, task)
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
    core_source = HERE.parents[3] / "src/context_graph/workbench/fixtures/pdlc/core.pack.yaml"
    core = yaml.safe_load(core_source.read_text())
    shared = {}
    for node, spec in core["types"]["nodes"].items():
        shared["node/" + node] = {"key": spec["key"]}
        for field in spec.get("properties", {}):
            shared[f"field/{node}/{field}"] = {}
    for name, spec in core["types"]["edges"].items():
        shared["edge/" + name] = {"declaration": spec}
        for field in spec.get("properties", {}):
            shared[f"edge-field/{name}/{field}"] = {}
    for name, spec in core["interfaces"].items():
        for field in spec["properties"]:
            shared[f"interface/{name}/{field}"] = {}
    for item in shared.values():
        item["route_audit"] = "Shared engine context outside the task-specific lookup contract"
    result["core"] = shared
    for pack_name, elements in result.items():
        if pack_name == "core":
            continue
        for item in elements.values():
            if item.get("mapped_task_ids"):
                disposition = "Referenced by a task"
            elif item.get("uses"):
                disposition = "Identity or retrieval configuration only"
            else:
                disposition = "Unused by this study's verified lookup paths"
            item["route_audit"] = disposition
            item["writer_status"] = ("explicit pack projection" if item.get("projection_writers")
                                     else "no explicit local projection writer; other mechanisms unverified")
    return result


if __name__ == "__main__":
    out = build()
    (HERE / "reverse-projection-index.json").write_text(json.dumps(out, indent=2, sort_keys=True) + "\n")
    print(sum(map(len, out.values())), "local declarations indexed")
