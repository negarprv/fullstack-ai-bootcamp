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
    text = ad_text.strip()
    if not text:
        raise ValueError("ad_text is empty")
    return {
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": text},
        ],
        "temperature": temperature,
        "max_completion_tokens": max_tokens,
    }


def _error_message(response: httpx2.Response) -> str:
    try:
        return response.json()["error"]["message"] or response.text
    except (ValueError, KeyError, TypeError):
        return response.text


def post_chat(client: httpx2.Client, settings: Settings, payload: dict) -> tuple[dict, float]:
    url = settings.base_url + "/chat/completions"
    headers = {"Authorization": f"Bearer {settings.api_key}"}
    start = time.perf_counter()
    try:
        response = client.post(url, headers=headers, json=payload, timeout=TIMEOUT_SECONDS)
    except httpx2.TransportError as error:
        raise LLMError(None, str(error)) from error
    latency_ms = round((time.perf_counter() - start) * 1000, 1)
    if response.status_code != 200:
        raise LLMError(response.status_code, _error_message(response))
    try:
        data = response.json()
    except ValueError as error:
        raise LLMError(None, "response is not valid JSON") from error
    return data, latency_ms


def parse_result(data: dict, latency_ms: float) -> ChatResult:
    choices = data.get("choices")
    if not choices:
        raise LLMError(None, "response has no choices")
    try:
        content = choices[0]["message"]["content"]
        finish_reason = choices[0]["finish_reason"]
    except (KeyError, TypeError) as error:
        raise LLMError(None, "response is incomplete") from error
    usage = data.get("usage") or {}
    return ChatResult(
        text=(content or "").strip(),
        finish_reason=finish_reason,
        prompt_tokens=usage.get("prompt_tokens", 0),
        completion_tokens=usage.get("completion_tokens", 0),
        latency_ms=latency_ms,
    )
