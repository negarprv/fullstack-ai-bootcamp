"""One chat request over plain HTTP to an OpenAI-compatible API: build it, send it, read the answer."""

from __future__ import annotations

import time
from dataclasses import dataclass

import httpx2

from settings import Settings

SYSTEM_PROMPT = (
    "You write short, honest titles for classified ads on Divar. "
    "Reply with the title only, in Persian, in at most eight words."
)
TIMEOUT_SECONDS = 20.0


class LLMError(Exception):
    """The chat API did not give us a usable answer."""

    def __init__(self, status_code: int | None, message: str):
        super().__init__(f"{status_code}: {message}")
        self.status_code = status_code
        self.message = message


@dataclass
class ChatResult:
    text: str
    finish_reason: str
    prompt_tokens: int
    completion_tokens: int
    latency_ms: float


def build_payload(model: str, ad_text: str, temperature: float = 0.4, max_tokens: int = 40) -> dict:
    # TODO: step 2
    raise NotImplementedError


def post_chat(client: httpx2.Client, settings: Settings, payload: dict) -> tuple[dict, float]:
    # TODO: step 3
    raise NotImplementedError


def parse_result(data: dict, latency_ms: float) -> ChatResult:
    # TODO: step 4
    raise NotImplementedError
