"""Demo-only identities. The two temporary tokens are shown in the local terminal."""

from collections.abc import AsyncIterator
from secrets import token_urlsafe
from typing import Literal

from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

TOKENS = {token_urlsafe(24): username for username in ("admin", "demo")}
bearer = HTTPBearer(auto_error=False)


class Chat(BaseModel):
    model: Literal["mini", "plus"]
    message: str


async def current_user(auth: HTTPAuthorizationCredentials | None = Depends(bearer)) -> str:
    username = TOKENS.get(auth.credentials) if auth else None
    if username is None:
        raise HTTPException(401, "Unknown token", headers={"WWW-Authenticate": "Bearer"})
    return username


async def get_session(request: Request) -> AsyncIterator[AsyncSession]:
    async with request.app.state.sessions() as session:
        yield session
        await session.commit()
