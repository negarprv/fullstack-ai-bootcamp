"""The cost of each request in toman, and one report for the whole batch."""

from __future__ import annotations

from llm_client import ChatResult

TOKENS_PER_MILLION = 1_000_000


def request_cost(result: ChatResult, prices: dict) -> float:
    input_cost = result.prompt_tokens * prices["input_per_million"]
    output_cost = result.completion_tokens * prices["output_per_million"]
    return round((input_cost + output_cost) / TOKENS_PER_MILLION, 2)


def build_report(model: str, results: list[ChatResult], prices: dict) -> dict:
    costs = [request_cost(result, prices) for result in results]
    latencies = [result.latency_ms for result in results]
    average_latency = sum(latencies) / len(latencies) if latencies else 0
    return {
        "model": model,
        "requests": len(results),
        "prompt_tokens": sum(result.prompt_tokens for result in results),
        "completion_tokens": sum(result.completion_tokens for result in results),
        "total_cost": round(sum(costs), 2),
        "avg_latency_ms": round(average_latency, 1),
        "max_latency_ms": round(max(latencies, default=0), 1),
        "truncated": sum(1 for result in results if result.finish_reason == "length"),
        "titles": [result.text for result in results],
    }
