from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import AsyncSession

from models import Conversation, Message
from provider import Provider, Usage


async def stream_turn(db: AsyncSession, chat: Conversation, messages: list[dict[str, str]],
                      provider: Provider) -> AsyncIterator[str]:
    pieces = []
    async for part in provider.stream(messages):
        if isinstance(part, Usage):
            usage = part
        else:
            pieces.append(part)
            yield part

    question = messages[-1]["content"]
    await db.refresh(chat, ["title"])
    if chat.title is None:
        chat.title = await provider.title(question)
    db.add_all([
        Message(chat_id=chat.id, role="user", content=question),
        Message(
            chat_id=chat.id,
            role="assistant",
            content="".join(pieces),
            model=usage.model,
            input_tokens=usage.input_tokens,
            output_tokens=usage.output_tokens,
            latency_ms=usage.latency_ms,
        ),
    ])
    await db.commit()
