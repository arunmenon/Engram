"""Resolve a reviewed lookup specification against the pinned writer declarations."""


def lookup(definitions, pack, node, fields=(), edge=None):
    definition = definitions[pack]
    spec = definition["types"]["nodes"][node]
    keys = spec["key"]
    refs = [f"{pack}/node/{node}"]
    writers = {}
    for field in dict.fromkeys([*keys, *fields]):
        assert field in spec["properties"], (pack, node, field)
        events = [rule["event"] for rule in definition["event_writers"]
                  for op in rule.get("upsert", [])
                  if op["type"] == node and field in {**op.get("key", {}), **op.get("set", {})}]
        assert events, (node, field, "missing writer")
        writers[field] = events
        refs.append(f"{pack}/field/{node}/{field}")
    result = {"ontology": pack, "start_type": node, "full_key": keys,
              "declared_seed": node in definition["retrieval"].get("seed_types", []),
              "key_pattern": definition["retrieval"].get("key_patterns", {}).get(node),
              "field_writers": writers, "element_refs": refs, "protected_targets": []}
    if edge:
        matches = [(rule["event"], op) for rule in definition["event_writers"]
                   for op in rule.get("edges", []) if op["type"] == edge and op["from"]["type"] == node]
        assert matches, (node, edge)
        event, op = matches[0]
        target = op["to"]["type"]
        target_pack, target_node = target.split(":") if ":" in target else (pack, target)
        target_keys = definitions[target_pack]["types"]["nodes"][target_node]["key"]
        assert set(op["to"]["key"]) == set(target_keys)
        result["edge"] = {"name": edge, "direction": "outgoing", "writer": event,
                          "target": target, "target_key": target_keys}
        refs.extend([f"{pack}/edge/{edge}", f"{target_pack}/node/{target_node}"])
        refs.extend(f"{target_pack}/field/{target_node}/{field}" for field in target_keys)
        if target_pack != pack:
            result["protected_targets"].append(target)
    return result
