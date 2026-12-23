from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import AsyncSession

from models import Conversation, Message
from provider import Provider, Usage


async def stream_turn(db: AsyncSession, chat: Conversation, messages: list[dict[str, str]],
                      provider: Provider) -> AsyncIterator[str]:
    """Stream text immediately. Commit the new pair only after successful completion."""
    raise NotImplementedError
    yield  # Keep the stub an async generator.
