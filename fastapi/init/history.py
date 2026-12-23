from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models import Conversation, Message

SYSTEM = "You are a cinema guide. Avoid spoilers unless asked."


async def get_owned(db: AsyncSession, chat_id: int, viewer_id: int) -> Conversation:
    """Return the viewer's chat. Otherwise raise HTTPException(404)."""
    raise NotImplementedError


async def messages_page(db: AsyncSession, chat_id: int, offset: int, limit: int) -> list[Message]:
    """Skip offset messages, then return at most limit messages, oldest first."""
    raise NotImplementedError


async def context(db: AsyncSession, chat_id: int, question: str, limit: int) -> list[dict[str, str]]:
    """SYSTEM, last limit stored messages in chronological order, then question."""
    raise NotImplementedError
