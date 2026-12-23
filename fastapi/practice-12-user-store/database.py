"""Shared metadata, response schema and connection settings."""

import os

from pydantic import BaseModel, ConfigDict
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///bazaar.db")


class Base(DeclarativeBase):
    pass


class UserView(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    handle: str
    display_name: str


engine = create_async_engine(DATABASE_URL)
Session = async_sessionmaker(engine, expire_on_commit=False)
