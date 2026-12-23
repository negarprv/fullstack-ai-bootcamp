"""Run with uvicorn main:app. Use one of the temporary tokens printed on startup in /docs."""

import json
import os
import secrets
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.responses import StreamingResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from chat import stream_turn
from history import context, get_owned, messages_page
from models import Base, Conversation, Viewer
from provider import Provider, ProviderError, get_provider

engine = create_async_engine(os.getenv("DATABASE_URL", "sqlite+aiosqlite:///cinema.db"))
sessions = async_sessionmaker(engine, expire_on_commit=False)
tokens: dict[str, int] = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with sessions.begin() as db:
        for name in ("mina", "sam"):
            viewer = await db.scalar(select(Viewer).where(Viewer.name == name))
            if viewer is None:
                viewer = Viewer(name=name)
                db.add(viewer)
                await db.flush()
            token = secrets.token_urlsafe()
            tokens[token] = viewer.id
            print(f"Local demo only | {name} | {token}", flush=True)
    try:
        yield
    finally:
        tokens.clear()
        await engine.dispose()


app = FastAPI(title="Cinema chat", lifespan=lifespan)


async def session() -> AsyncIterator[AsyncSession]:
    async with sessions() as db:
        yield db


def viewer(credentials: HTTPAuthorizationCredentials = Depends(HTTPBearer())) -> int:
    if credentials.credentials not in tokens:
        raise HTTPException(401)
    return tokens[credentials.credentials]


class Title(BaseModel):
    title: str = Field(min_length=1, max_length=60)


class Question(BaseModel):
    text: str = Field(min_length=1, max_length=2000)


class ChatOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str | None


class MessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    role: str
    content: str
    model: str | None
    input_tokens: int | None
    output_tokens: int | None
    latency_ms: int | None


async def owned(chat_id: int, uid: int = Depends(viewer),
                db: AsyncSession = Depends(session)) -> Conversation:
    return await get_owned(db, chat_id, uid)


@app.post("/chats", status_code=201, response_model=ChatOut)
async def create(uid: int = Depends(viewer), db: AsyncSession = Depends(session)):
    chat = Conversation(owner_id=uid)
    db.add(chat)
    await db.commit()
    return chat


@app.get("/chats", response_model=list[ChatOut])
async def chats(offset: int = Query(0, ge=0), limit: int = Query(20, ge=1, le=100),
                uid: int = Depends(viewer), db: AsyncSession = Depends(session)):
    query = (select(Conversation).where(Conversation.owner_id == uid)
             .order_by(Conversation.id.desc()).offset(offset).limit(limit))
    return list(await db.scalars(query))


@app.get("/chats/{chat_id}", response_model=ChatOut)
async def detail(chat: Conversation = Depends(owned)):
    return chat


@app.patch("/chats/{chat_id}", response_model=ChatOut)
async def rename(data: Title, chat: Conversation = Depends(owned), db: AsyncSession = Depends(session)):
    chat.title = data.title
    await db.commit()
    return chat


@app.delete("/chats/{chat_id}", status_code=204)
async def remove(chat: Conversation = Depends(owned), db: AsyncSession = Depends(session)):
    await db.refresh(chat, ["messages"])
    await db.delete(chat)
    await db.commit()


@app.get("/chats/{chat_id}/messages", response_model=list[MessageOut])
async def messages(offset: int = Query(0, ge=0), limit: int = Query(20, ge=1, le=100),
                   chat: Conversation = Depends(owned), db: AsyncSession = Depends(session)):
    return await messages_page(db, chat.id, offset, limit)


@app.post("/chats/{chat_id}/messages")
async def ask(data: Question, chat: Conversation = Depends(owned),
              provider: Provider = Depends(get_provider), db: AsyncSession = Depends(session)):
    prompt = await context(db, chat.id, data.text, limit=8)
    await db.commit()  # Release the connection while the provider streams.

    async def events():
        try:
            async for text in stream_turn(db, chat, prompt, provider):
                yield f"data: {json.dumps({'text': text}, ensure_ascii=False)}\n\n"
        except ProviderError:
            yield 'event: error\ndata: {"error":"provider"}\n\n'
            return
        yield "data: [DONE]\n\n"

    return StreamingResponse(events(), media_type="text/event-stream")
