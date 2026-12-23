from collections.abc import AsyncIterator

from openai import AsyncOpenAI
from openai.types.chat import ChatCompletionChunk


async def open_stream(client: AsyncOpenAI, model: str, message: str):
    # Bug: this requests a single answer without the system message.
    return await client.chat.completions.create(
        model="demo", messages=[{"role": "user", "content": message}]
    )


async def events(stream: AsyncIterator[ChatCompletionChunk]) -> AsyncIterator[str]:
    # Bug: the page expects SSE events, not a single raw string.
    answer = ""
    async for chunk in stream:
        answer += chunk.choices[0].delta.content
    yield answer
