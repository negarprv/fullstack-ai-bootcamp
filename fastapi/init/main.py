"""Run locally with uvicorn main:app. No paid model or external credentials needed."""

import os
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from access import authorize_chat, router
from dependencies import TOKENS, Chat
from models import Base
from seed import seed


@asynccontextmanager
async def lifespan(app: FastAPI):
    url = os.environ.get("DATABASE_URL", "sqlite+aiosqlite:///access.db")
    engine = create_async_engine(url)
    app.state.sessions = async_sessionmaker(engine, expire_on_commit=False)
    try:
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
        async with app.state.sessions() as session:
            await seed(session)
            await session.commit()
        for token, username in TOKENS.items():
            print(f"Local demo only | {username}: {token}", flush=True)
        yield
    finally:
        await engine.dispose()


app = FastAPI(lifespan=lifespan)
app.include_router(router)


async def reply(chat: Chat) -> dict[str, str]:
    """A local echo replaces the model. Only authorized requests may reach it."""
    return {"model": chat.model, "reply": chat.message}


@app.post("/chat")
async def chat(request: Chat = Depends(authorize_chat)) -> dict[str, str]:
    return await reply(request)
