"""Each table uses its natural key. Memberships and grants have two-part keys."""

from sqlalchemy import ForeignKey
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "rbac_users"
    username: Mapped[str] = mapped_column(primary_key=True)


class Group(Base):
    __tablename__ = "rbac_groups"
    name: Mapped[str] = mapped_column(primary_key=True)


class Permission(Base):
    __tablename__ = "rbac_permissions"
    code: Mapped[str] = mapped_column(primary_key=True)


class Membership(Base):
    __tablename__ = "rbac_memberships"
    username: Mapped[str] = mapped_column(ForeignKey(User.username), primary_key=True)
    group_name: Mapped[str] = mapped_column(ForeignKey(Group.name), primary_key=True)


class Grant(Base):
    __tablename__ = "rbac_grants"
    group_name: Mapped[str] = mapped_column(ForeignKey(Group.name), primary_key=True)
    code: Mapped[str] = mapped_column(ForeignKey(Permission.code), primary_key=True)


async def ensure(session: AsyncSession, row: Base) -> None:
    """Save one row if missing. Save parent rows before any links to them."""
    await session.merge(row)
    await session.flush()
