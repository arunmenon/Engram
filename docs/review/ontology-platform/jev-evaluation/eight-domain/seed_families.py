"""Compile reviewed synthetic family proposals to Engram ingest rows and citation keys."""
from datetime import datetime
from uuid import NAMESPACE_URL, uuid5


def compile_families(registry, families, fixture_namespace):
    rows = []
    expected = {}
    for family in families:
        family_id = family["family_id"]
        if family_id in expected:
            raise ValueError(f"Duplicate family {family_id}")
        keys = {}
        for event in family["events"]:
            key = event["local_id"]
            if key in keys:
                raise ValueError(f"Duplicate event reference in {family_id}: {key}")
            event_type = event["event_type"]
            contract = registry.event_types[event_type].definition.payload_contract
            if contract is None:
                raise ValueError(f"Missing payload contract for {event_type}")
            payload = event["payload"]
            contract.validate_payload(payload)
            if set(payload) - set(contract.properties):
                raise ValueError(f"Undeclared synthetic fields in {family_id}/{key}")
            ts = datetime.fromisoformat(event["occurred_at"])
            if ts.utcoffset() is None:
                raise ValueError(f"Missing time zone in {family_id}/{key}")
            identity = f"engram/decision-study/{fixture_namespace}/{family_id}/{key}"
            keys[key] = str(uuid5(NAMESPACE_URL, identity))
            rows.append({
                "event_id": keys[key], "event_type": event_type, "occurred_at": ts.isoformat(),
                "session_id": f"routing-{family_id}", "trace_id": keys[key],
                "agent_id": "decision-fixture", "payload_ref": f"synthetic:{keys[key]}",
                "payload": payload,
            })
        required = [keys[k] for k in family["required_local_ids"]]
        forbidden = [keys[k] for k in family["forbidden_local_ids"]]
        if set(required) & set(forbidden):
            raise ValueError(f"Contradictory citation requirement in {family_id}")
        expected[family_id] = {
            "required": required, "forbidden": forbidden, "evidence_scope": family["evidence_scope"]
        }
    return rows, expected
