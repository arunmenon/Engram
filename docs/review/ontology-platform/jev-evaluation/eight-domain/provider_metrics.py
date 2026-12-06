"""Report observed wall time and input-token charges using pinned standard rates."""
import math
from collections import defaultdict


def provider_metrics(observations, rates):
    grouped = defaultdict(list)
    for row in observations:
        grouped[row["slot"][-1], row["slot"][3]].append(row["receipt"])
    results = []
    for (provider, mode), receipts in sorted(grouped.items()):
        elapsed = sorted(r["elapsed_ms"] for r in receipts if "elapsed_ms" in r)
        known_usage = [r["usage"] for r in receipts if "input_tokens" in (r.get("usage") or {})]
        inputs = sum(u["input_tokens"] for u in known_usage)
        outputs = sum(u.get("output_tokens", 0) for u in known_usage)
        cached = written = 0
        if provider == "jev":
            price = inputs * rates["jev_input_usd_per_million"]
        else:
            for usage in known_usage:
                detail = usage.get("input_tokens_details") or {}
                cached += detail.get("cached_tokens", 0)
                written += detail.get("cache_write_tokens", 0)
            if cached + written > inputs:
                raise ValueError("Cache categories exceed measured input tokens")
            price = ((inputs - cached - written) * rates["openai_decisions_standard_uncached_input_usd_per_million"]
                     + cached * rates["openai_decisions_cached_input_usd_per_million"]
                     + written * rates["openai_decisions_cache_write_input_usd_per_million"])
        def percentile(fraction):
            return elapsed[math.ceil(fraction * len(elapsed)) - 1] if elapsed else None
        results.append(dict(provider=provider, mode=mode, calls=len(receipts),
                            failed=sum(r.get("http_status") != 200 or "error" in r for r in receipts),
                            latency_count=len(elapsed), p50_ms=percentile(.50), p95_ms=percentile(.95),
                            usage_receipts=len(known_usage), input_tokens=inputs, output_tokens=outputs,
                            cached_input=cached, cache_write_input=written,
                            estimated_standard_usd_for_reported_usage=round(price / 1e6, 8)))
    return results
