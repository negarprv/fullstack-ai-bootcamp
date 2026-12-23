import os
import sqlite3
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from alembic import command
from alembic.config import Config
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ["DATABASE_URL"] = "sqlite+aiosqlite://"
import repository as repo  # noqa: E402
from database import Base, UserView  # noqa: E402
from users import User  # noqa: E402


class Samples(unittest.IsolatedAsyncioTestCase):
    def test_step1_user_is_mapped(self):
        self.assertIn("bazaar_users", Base.metadata.tables)
        self.assertEqual(User.__table__.name, "bazaar_users")

    def test_step2_migrate_and_revert(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "sample.db"
            config = Config(str(ROOT / "alembic.ini"))
            config.attributes["database_url"] = f"sqlite+aiosqlite:///{path}"
            command.upgrade(config, "head")
            db = sqlite3.connect(path)
            try:
                db.execute("select id, handle, display_name from bazaar_users")
                command.downgrade(config, "base")
                self.assertFalse(db.execute("pragma table_info(bazaar_users)").fetchall())
            finally:
                db.close()

    async def open_session(self):
        engine = create_async_engine("sqlite+aiosqlite://")
        self.addAsyncCleanup(engine.dispose)
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        session = async_sessionmaker(engine, expire_on_commit=False)()
        self.addAsyncCleanup(session.close)
        return session

    async def test_step3_add_and_find_account(self):
        session = await self.open_session()
        created = await repo.create_user(session, "kian", "Kian")
        self.assertIsInstance(created, UserView)
        self.assertEqual(await repo.find_user(session, "kian"), created)
        self.assertIsNone(await repo.create_user(session, "kian", "Other"))

    async def test_step4_change_and_remove_account(self):
        session = await self.open_session()
        user = await repo.create_user(session, "saba", "Saba")
        updated = await repo.rename_user(session, user.id, "Saba B.")
        self.assertEqual(updated.display_name, "Saba B.")
        self.assertIs(await repo.delete_user(session, user.id), True)
        self.assertIsNone(await repo.find_user(session, "saba"))
