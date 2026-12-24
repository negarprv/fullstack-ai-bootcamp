from sqlalchemy.ext.asyncio import AsyncSession

from models import Grant, Group, Membership, Permission, User, ensure


async def seed(session: AsyncSession) -> None:
    """Add the default rows without removing any existing data. The caller commits."""
    raise NotImplementedError
