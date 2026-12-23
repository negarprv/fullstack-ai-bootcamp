"""A local demo by default. Set LLM_API_KEY and LLM_MODEL to use a real model."""

import asyncio
from collections.abc import AsyncIterator
from dataclasses import dataclass
from time import perf_counter
from typing import Protocol

from openai import AsyncOpenAI, OpenAIError
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    llm_api_key: str = ""
    llm_model: str = "demo"
    llm_base_url: str | None = None


@dataclass(frozen=True)
class Usage:
    model: str
    input_tokens: int
    output_tokens: int
    latency_ms: int


class ProviderError(Exception):
    """The provider stopped before the answer was complete."""


class Provider(Protocol):
    def stream(self, messages: list[dict[str, str]]) -> AsyncIterator[str | Usage]:
        """Yield text in order, then exactly one Usage on success."""
        ...

    async def title(self, question: str) -> str:
        """Return a short title, with a local fallback."""
        ...


class Demo:
    async def stream(self, messages: list[dict[str, str]]) -> AsyncIterator[str | Usage]:
        started = perf_counter()
        previous = [m["content"] for m in messages[:-1] if m["role"] == "user"]
        prefix = f"Previous question: {previous[-1]}\nNew question: " if previous else "Demo reply to "
        for part in (prefix, messages[-1]["content"]):
            await asyncio.sleep(0.1)
            yield part
        yield Usage("demo", len(messages), 3, int((perf_counter() - started) * 1000))

    async def title(self, question: str) -> str:
        return question[:40]


class Remote:
    def __init__(self, client: AsyncOpenAI, model: str):
        self.client = client
        self.model = model

    async def stream(self, messages: list[dict[str, str]]) -> AsyncIterator[str | Usage]:
        started = perf_counter()
        usage = None
        finished = False
        try:
            response = await self.client.chat.completions.create(
                model=self.model, messages=messages, stream=True,
                stream_options={"include_usage": True},
            )
            async with response:
                async for event in response:
                    if event.choices:
                        choice = event.choices[0]
                        if choice.delta.content:
                            yield choice.delta.content
                        if choice.finish_reason is not None:
                            finished = True
                    if event.usage is not None:
                        usage = event.usage
        except OpenAIError as exc:
            raise ProviderError from exc
        if usage is None or not finished:
            raise ProviderError
        yield Usage(self.model, usage.prompt_tokens, usage.completion_tokens,
                    int((perf_counter() - started) * 1000))

    async def title(self, question: str) -> str:
        try:
            result = await self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "system", "content": "Give this question a short title."},
                          {"role": "user", "content": question}],
            )
            if result.choices:
                title = (result.choices[0].message.content or "").strip()
                if title:
                    return title[:60]
        except OpenAIError:
            pass
        return question[:40]


async def get_provider() -> AsyncIterator[Provider]:
    config = Settings()
    if not config.llm_api_key:
        yield Demo()
        return
    async with AsyncOpenAI(api_key=config.llm_api_key, base_url=config.llm_base_url,
                           max_retries=0, timeout=30) as client:
        yield Remote(client, config.llm_model)
