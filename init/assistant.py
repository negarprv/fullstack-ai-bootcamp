"""Product Q&A assistant: the prototype from Digikala's internal hackathon.

It answers questions about one product page through any OpenAI-compatible chat API.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import openai
from openai import OpenAI

from billing import reply_cost
from config import load_config


class AssistantError(Exception):
    """The model service could not answer."""


@dataclass
class Reply:
    text: str
    truncated: bool
    cost: float


def load_product(path: str | Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def system_prompt(product: dict) -> str:
    facts = json.dumps(product, ensure_ascii=False, indent=2)
    return (
        "You are Digikala's product assistant. Answer in Persian, in at most three sentences, "
        "using only the product facts below. If the facts do not answer the question, say so.\n\n" + facts
    )


class ProductAssistant:
    def __init__(self, product: dict, temperature: float = 0.2, max_tokens: int = 300):
        config = load_config()
        self.client = OpenAI(base_url=config.base_url, api_key=config.api_key)
        self.model = config.model
        self.system = system_prompt(product)
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.history: list[dict] = []
        self.total_cost = 0.0

    def ask(self, question: str) -> Reply:
        self.history.append({"role": "user", "content": question})
        messages = [{"role": "user", "content": question}, {"role": "system", "content": self.system}]
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=1.0,
                max_completion_tokens=1000,
            )
        except openai.APIError as error:
            raise AssistantError(str(error)) from error
        text = response.choices[0].message.content
        cost = reply_cost(response.usage.prompt_tokens, response.usage.completion_tokens)
        self.total_cost += cost
        return Reply(text=text, truncated=False, cost=cost)
