from sqlalchemy.ext.asyncio import AsyncSession

from database import UserView


async def create_user(session: AsyncSession, handle: str, display_name: str) -> UserView | None:
    """TODO 3: commit and return a profile, or None for a duplicate handle."""
    raise NotImplementedError


async def find_user(session: AsyncSession, handle: str) -> UserView | None:
    """TODO 3: return a profile by exact handle, or None."""
    raise NotImplementedError


async def rename_user(session: AsyncSession, user_id: int, display_name: str) -> UserView | None:
    """TODO 4: commit and return the updated profile, or None if missing."""
    raise NotImplementedError


async def delete_user(session: AsyncSession, user_id: int) -> bool:
    """TODO 4: commit and report whether a row was deleted."""
    raise NotImplementedError
