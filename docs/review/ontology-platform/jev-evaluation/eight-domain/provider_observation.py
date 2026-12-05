"""One authorized research call with a fixed destination and a sanitized receipt."""

import http.client
import json
import os
import time

from decision_payloads import provider_payload, read_probabilities


CONFIG = {
    "jev": ("api.typesafe.ai", "/v1/systemone", "TYPESAFE_API_KEY", "jev-1.14.0"),
    "openai": ("api.openai.com", "/v1/decisions", "OPENAI_API_KEY", "gpt-6-luna"),
}


def observe(
    provider,
    text,
    predicates,
    *,
    allowed_input_hashes,
    timeout_s,
    connect=http.client.HTTPSConnection,
):
    """The experiment caller supplies a pre-frozen allowlist and enforces the run budget."""
    import hashlib

    host, path, key_name, model = CONFIG[provider]
    payload = provider_payload(provider, model, text, predicates)
    encoded = json.dumps(
        payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode()
    fingerprint = hashlib.sha256(encoded).hexdigest()
    if fingerprint not in allowed_input_hashes:
        raise ValueError("Payload outside frozen experiment manifest")
    token = os.environ[key_name]
    receipt = {"provider": provider, "model": model, "request_sha256": fingerprint}
    start = time.monotonic()
    connection = connect(host, timeout=timeout_s)
    try:
        connection.request(
            "POST",
            path,
            body=encoded,
            headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"},
        )
        response = connection.getresponse()
        receipt["http_status"] = response.status
        if response.status == 200:
            body = json.loads(response.read())
            receipt["scores"] = read_probabilities(
                provider, body, model=model, predicates=predicates
            )
            receipt["usage"] = body.get("usage")
        else:
            receipt["error"] = "provider_http_error"
    except (
        OSError,
        http.client.HTTPException,
        KeyError,
        ValueError,
        TypeError,
        AttributeError,
    ) as exc:
        receipt["error"] = type(exc).__name__
    finally:
        receipt["elapsed_ms"] = round(1000 * (time.monotonic() - start), 2)
        connection.close()
    return receipt
