from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from dependencies import Chat, current_user, get_session
from models import Grant, Group, Membership, User, ensure

router = APIRouter()


async def permissions(session: AsyncSession, username: str) -> set[str]:
    """Return the permission codes of all groups this user belongs to."""
    raise NotImplementedError


async def authorize_chat(
    request: Chat,
    actor: str = Depends(current_user),
    session: AsyncSession = Depends(get_session),
) -> Chat:
    """Return the chat request unchanged or raise HTTPException before the model runs."""
    raise NotImplementedError


@router.put("/groups/{group}/members/{username}", status_code=204)
async def add_member(
    group: str,
    username: str,
    actor: str = Depends(current_user),
    session: AsyncSession = Depends(get_session),
) -> Response:
    """Check the actor's permission before looking up either target. The caller commits."""
    raise NotImplementedError
