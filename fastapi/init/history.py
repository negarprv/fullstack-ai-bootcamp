from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models import Conversation, Message

SYSTEM = "You are a cinema guide. Avoid spoilers unless asked."


async def get_owned(db: AsyncSession, chat_id: int, viewer_id: int) -> Conversation:
    chat = await db.scalar(
        select(Conversation).where(Conversation.id == chat_id, Conversation.owner_id == viewer_id)
    )
    if chat is None:
        raise HTTPException(status_code=404)
    return chat


async def messages_page(db: AsyncSession, chat_id: int, offset: int, limit: int) -> list[Message]:
    query = select(Message).where(Message.chat_id == chat_id).order_by(Message.id).offset(offset).limit(limit)
    return list(await db.scalars(query))


async def context(db: AsyncSession, chat_id: int, question: str, limit: int) -> list[dict[str, str]]:
    query = select(Message).where(Message.chat_id == chat_id).order_by(Message.id.desc()).limit(limit)
    newest_first = list(await db.scalars(query))
    previous = [{"role": m.role, "content": m.content} for m in reversed(newest_first)]
    return [
        {"role": "system", "content": SYSTEM},
        *previous,
        {"role": "user", "content": question},
    ]
