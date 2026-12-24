"""Run from the project root: python -m unittest test.sample_test -v"""

import sys
import unittest
from pathlib import Path

import httpx2
from sqlalchemy import event
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from access import permissions
from dependencies import TOKENS
from main import app
from models import Base, Grant, Membership
from seed import seed


class DatabaseCase(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        engine = create_async_engine("sqlite+aiosqlite://")
        self.addAsyncCleanup(engine.dispose)

        @event.listens_for(engine.sync_engine, "connect")
        def enforce_foreign_keys(connection, _):
            connection.execute("PRAGMA foreign_keys=ON")

        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
        self.sessions = app.state.sessions = async_sessionmaker(engine, expire_on_commit=False)
        transport = httpx2.ASGITransport(app=app)
        self.client = httpx2.AsyncClient(transport=transport, base_url="http://local")
        self.addAsyncCleanup(self.client.aclose)

    def headers(self, actor):
        token = next(token for token, username in TOKENS.items() if username == actor)
        return {"Authorization": f"Bearer {token}"}

    async def install_defaults(self):
        async with self.sessions() as session:
            await seed(session)
            await session.commit()


class Samples(DatabaseCase):
    async def test_step_1_installs_groups_and_memberships(self):
        await self.install_defaults()
        async with self.sessions() as db:
            self.assertIsNotNone(await db.get(Membership, ("admin", "admins")), "عضویت مدیر را بسازید.")
            self.assertIsNotNone(await db.get(Grant, ("pro", "chat:plus")), "مجوز مدل پلاس را به گروه حرفه‌ای بدهید.")

    async def test_step_2_reads_permissions_from_groups(self):
        await self.install_defaults()
        async with self.sessions() as db:
            self.assertEqual(await permissions(db, "demo"), {"chat:mini"}, "مجوزهای حساب آزمایشی را بررسی کنید.")

    async def test_step_3_chat_checks_the_requested_model(self):
        await self.install_defaults()
        for model, status in [("mini", 200), ("plus", 403)]:
            response = await self.client.post(
                "/chat", headers=self.headers("demo"), json={"model": model, "message": "Compare these"}
            )
            self.assertEqual(response.status_code, status, f"دسترسی حساب آزمایشی به مدل {model} را بررسی کنید.")

    async def test_step_4_manager_can_enable_plus_for_demo(self):
        await self.install_defaults()
        result = await self.client.put("/groups/pro/members/demo", headers=self.headers("admin"))
        self.assertEqual(result.status_code, 204, "مدیر باید بتواند عضو جدیدی به گروه اضافه کند.")
        response = await self.client.post(
            "/chat", headers=self.headers("demo"), json={"model": "plus", "message": "Compare these"}
        )
        self.assertEqual(response.status_code, 200, "دسترسی جدید باید در درخواست بعدی فعال باشد.")
