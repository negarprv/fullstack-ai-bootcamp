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
        question = question.strip()
        if not question:
            raise ValueError("question is empty")
        user_message = {"role": "user", "content": question}
        messages = [{"role": "system", "content": self.system}] + self.history + [user_message]
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=self.temperature,
                max_completion_tokens=self.max_tokens,
            )
        except openai.APIError as error:
            raise AssistantError(str(error)) from error
        choice = response.choices[0]
        text = (choice.message.content or "").strip()
        cost = reply_cost(response.usage.prompt_tokens, response.usage.completion_tokens)
        self.history.append(user_message)
        self.history.append({"role": "assistant", "content": text})
        self.total_cost = round(self.total_cost + cost, 2)
        return Reply(text=text, truncated=choice.finish_reason == "length", cost=cost)
