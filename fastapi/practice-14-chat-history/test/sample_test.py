import sys
import unittest
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from chat import stream_turn
from history import SYSTEM, context, get_owned, messages_page
from models import Base, Conversation, Message, Viewer
from provider import Demo


class Samples(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        engine = create_async_engine("sqlite+aiosqlite://")
        self.addAsyncCleanup(engine.dispose)
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        self.db = async_sessionmaker(engine, expire_on_commit=False)()
        self.addAsyncCleanup(self.db.close)
        self.chat = Conversation(id=1, owner_id=7)
        self.db.add_all([Viewer(id=7, name="mina"), self.chat,
                         Message(chat_id=1, role="user", content="Comedy?"),
                         Message(chat_id=1, role="assistant", content="Try a classic.")])
        await self.db.commit()

    async def test_step_1_find_the_viewers_chat(self):
        result = await get_owned(self.db, 1, 7)
        self.assertEqual(result.id, 1, "گفتگوی این کاربر را برگردانید.")

    async def test_step_2_page_messages(self):
        rows = await messages_page(self.db, 1, 1, 3)
        self.assertEqual([m.content for m in rows], ["Try a classic."], "پیام اول را رد کنید.")

    async def test_step_3_build_prompt_with_recent_messages(self):
        result = await context(self.db, 1, "Which one?", 1)
        self.assertEqual(result, [
            {"role": "system", "content": SYSTEM},
            {"role": "assistant", "content": "Try a classic."},
            {"role": "user", "content": "Which one?"},
        ], "فقط تعداد پیام‌های قبلی را محدود کنید.")

    async def test_step_4_stream_each_text_fragment(self):
        prompt = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": "More?"}]
        parts = [s async for s in stream_turn(self.db, self.chat, prompt, Demo())]
        self.assertEqual(parts, ["Demo reply to ", "More?"], "هر تکه را جداگانه بفرستید.")

    async def test_step_5_save_the_completed_turn(self):
        prompt = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": "More?"}]
        async for _ in stream_turn(self.db, self.chat, prompt, Demo()):
            pass
        rows = list(await self.db.scalars(select(Message).order_by(Message.id)))
        self.assertEqual(len(rows), 4, "فقط دو پیام تازه اضافه کنید.")
        self.assertEqual(rows[-1].model, "demo", "نام مدل را روی پاسخ ذخیره کنید.")
        self.assertEqual(self.chat.title, "More?", "عنوان را از مدل بگیرید.")
