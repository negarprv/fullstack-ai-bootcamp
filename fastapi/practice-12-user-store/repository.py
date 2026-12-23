from sqlalchemy import delete, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from database import UserView
from users import User


async def create_user(session: AsyncSession, handle: str, display_name: str) -> UserView | None:
    user = User(handle=handle, display_name=display_name)
    session.add(user)
    try:
        await session.flush()
    except IntegrityError:
        await session.rollback()
        return None
    profile = UserView.model_validate(user)
    await session.commit()
    return profile


async def find_user(session: AsyncSession, handle: str) -> UserView | None:
    user = await session.scalar(select(User).where(User.handle == handle))
    if user is None:
        return None
    return UserView.model_validate(user)


async def rename_user(session: AsyncSession, user_id: int, display_name: str) -> UserView | None:
    user = await session.scalar(
        update(User).where(User.id == user_id).values(display_name=display_name).returning(User)
    )
    profile = UserView.model_validate(user) if user else None
    await session.commit()
    return profile


async def delete_user(session: AsyncSession, user_id: int) -> bool:
    deleted_id = await session.scalar(delete(User).where(User.id == user_id).returning(User.id))
    await session.commit()
    return deleted_id is not None
