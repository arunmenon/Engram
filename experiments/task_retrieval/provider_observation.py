"""One authorized research call with a fixed destination and a sanitized receipt."""

import hashlib
import http.client
import json
import os
import time

from decision_payloads import provider_payload, read_probabilities

CONFIG = {
    "jev": ("api.typesafe.ai", "/v1/systemone", "TYPESAFE_API_KEY", "jev-1.14.0"),
    "openai": ("api.openai.com", "/v1/decisions", "OPENAI_API_KEY", "gpt-6-luna"),
    "gemini": (
        "generativelanguage.googleapis.com",
        "/v1beta/decisions",
        "GEMINI_API_KEY",
        "gemini-decision-1",
    ),
}


def credential_headers(provider: str, token: str) -> dict[str, str]:
    if provider == "gemini":
        return {"x-goog-api-key": token}
    return {"Authorization": "Bearer " + token}


def encode_request(provider, text, predicates):
    model = CONFIG[provider][3]
    payload = provider_payload(provider, model, text, predicates)
    encoded = json.dumps(
        payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode()
    return encoded, hashlib.sha256(encoded).hexdigest()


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
    host, path, key_name, model = CONFIG[provider]
    encoded, fingerprint = encode_request(provider, text, predicates)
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
            headers={**credential_headers(provider, token), "Content-Type": "application/json"},
        )
        response = connection.getresponse()
        receipt["http_status"] = response.status
        if response.status == 200:
            body = json.loads(response.read())
            receipt["scores"] = read_probabilities(
                provider, body, model=model, predicates=predicates
            )
            if provider == "openai":
                receipt["refused_predicates"] = sorted(
                    a["name"] for a in body["answers"] if a.get("type") == "refusal"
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


def observe_reserved(
    provider,
    text,
    predicates,
    *,
    observation,
    ledger_path,
    manifest_digest,
    frozen_requests,
    max_microdollars,
    run_limit_microdollars,
    timeout_s,
    connect=http.client.HTTPSConnection,
):
    """Use the frozen request assigned to this schedule slot and persist its outcome."""
    from observation_ledger import finish, reserve

    if observation[-1] != provider:
        raise ValueError("Schedule slot belongs to another provider")
    _, fingerprint = encode_request(provider, text, predicates)
    if frozen_requests[tuple(observation)] != fingerprint:
        raise ValueError("Request differs from the frozen schedule slot")
    if not os.environ.get(CONFIG[provider][2]):
        raise ValueError("Provider credential unavailable")
    if max_microdollars <= 0:
        raise ValueError("A positive per-call cost reservation is required")
    state = reserve(
        ledger_path,
        manifest_digest=manifest_digest,
        observation=observation,
        request_digest=fingerprint,
        max_microdollars=max_microdollars,
        run_limit_microdollars=run_limit_microdollars,
    )
    if state != "reserved":
        return {"state": state}
    receipt = observe(
        provider,
        text,
        predicates,
        allowed_input_hashes={fingerprint},
        timeout_s=timeout_s,
        connect=connect,
    )
    finish(ledger_path, observation, receipt)
    return {"state": "finished", "receipt": receipt}
