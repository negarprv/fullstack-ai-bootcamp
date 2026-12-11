"""Ask every provider the same driver questions and measure what each answer costs and how long it takes."""

from __future__ import annotations

import time
from dataclasses import dataclass

import openai
from openai import OpenAI

from providers import Provider

SYSTEM_PROMPT = "You are the support assistant for Snapp drivers. Answer in Persian, briefly and politely."
TEMPERATURE = 0.0
MAX_TOKENS = 300


@dataclass
class Answer:
    provider: str
    text: str
    input_tokens: int
    output_tokens: int
    cost: float
    latency_ms: float


def ask(provider: Provider, client: OpenAI, question: str) -> Answer:
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": question.strip()},
    ]
    start = time.perf_counter()
    response = client.chat.completions.create(
        model=provider.model,
        messages=messages,
        temperature=TEMPERATURE,
        max_completion_tokens=MAX_TOKENS,
    )
    latency_ms = (time.perf_counter() - start) * 1000
    text = (response.choices[0].message.content or "").strip()
    input_tokens = response.usage.prompt_tokens
    output_tokens = response.usage.completion_tokens
    cost = (input_tokens * provider.input_per_million + output_tokens * provider.output_per_million) / 1_000_000
    return Answer(
        provider=provider.name,
        text=text,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        cost=cost,
        latency_ms=latency_ms,
    )


def benchmark(providers: list[Provider], clients: dict[str, OpenAI], questions: list[str]) -> list[dict]:
    rows = []
    for provider in providers:
        client = clients[provider.name]
        answers = []
        failures = 0
        for question in questions:
            try:
                answers.append(ask(provider, client, question))
            except openai.APIError:
                failures += 1
        total_latency = sum(answer.latency_ms for answer in answers)
        total_cost = sum(answer.cost for answer in answers)
        rows.append({
            "provider": provider.name,
            "model": provider.model,
            "requests": len(questions),
            "failures": failures,
            "avg_latency_ms": round(total_latency / len(answers), 1) if answers else 0.0,
            "avg_cost": round(total_cost / len(answers), 2) if answers else 0.0,
            "total_cost": round(total_cost, 2),
        })
    return rows
