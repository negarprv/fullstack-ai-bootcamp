import json
from collections.abc import AsyncIterator

from openai import AsyncOpenAI, OpenAIError
from openai.types.chat import ChatCompletionChunk

from provider import SYSTEM


async def open_stream(client: AsyncOpenAI, model: str, message: str):
    return await client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": message},
        ],
        stream=True,
    )


async def events(stream: AsyncIterator[ChatCompletionChunk]) -> AsyncIterator[str]:
    try:
        async for chunk in stream:
            if not chunk.choices:
                continue
            text = chunk.choices[0].delta.content
            if text:
                yield f"data: {json.dumps({'text': text})}\n\n"
    except OpenAIError:
        yield f"data: {json.dumps({'error': 'interrupted'})}\n\n"
        return
    yield "data: [DONE]\n\n"
