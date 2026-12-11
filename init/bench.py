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
    # TODO: steps 3 and 4
    raise NotImplementedError


def benchmark(providers: list[Provider], clients: dict[str, OpenAI], questions: list[str]) -> list[dict]:
    # TODO: step 5
    raise NotImplementedError
