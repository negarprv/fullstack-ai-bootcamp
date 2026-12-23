"""Ready-to-use client dependency. An empty key selects a local demo transport."""
import asyncio
import json
from collections.abc import AsyncIterator

import httpx2
from openai import AsyncOpenAI
from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    llm_api_key: SecretStr = SecretStr("")
    llm_base_url: str = "https://api.openai.com/v1"
    llm_model: str = "demo"


settings = Settings()
ORIGIN = "http://127.0.0.1:5173"
SYSTEM = "تو دستیار مستندات ابر آروان هستی. کوتاه و به فارسی پاسخ بده."


class DemoStream(httpx2.AsyncByteStream):
    def __init__(self, question: str):
        self.question = question

    async def __aiter__(self) -> AsyncIterator[bytes]:
        for text in ("صدایتان را دارم! ", "این پاسخ نمایشی است.\n", "پرسش شما ", f"«{self.question}»"):
            await asyncio.sleep(0.18)
            chunk = {"id": "demo", "object": "chat.completion.chunk", "created": 1, "model": "demo",
                     "choices": [{"index": 0, "delta": {"content": text}, "finish_reason": None}]}
            yield f"data: {json.dumps(chunk)}\n\n".encode()
        yield b"data: [DONE]\n\n"


def demo(request: httpx2.Request) -> httpx2.Response:
    message = json.loads(request.content)["messages"][-1]["content"]
    return httpx2.Response(200, headers={"Content-Type": "text/event-stream"}, stream=DemoStream(message))


async def get_client() -> AsyncIterator[AsyncOpenAI]:
    key = settings.llm_api_key.get_secret_value()
    http = None if key else httpx2.AsyncClient(transport=httpx2.MockTransport(demo))
    async with AsyncOpenAI(
        api_key=key or "offline",
        base_url=settings.llm_base_url if key else "https://offline.invalid/v1",
        http_client=http,
        max_retries=0,
    ) as client:
        yield client
