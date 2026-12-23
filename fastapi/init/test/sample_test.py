import asyncio
import os
import sys
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parent)]
os.environ["LLM_API_KEY"] = ""

from main import app
from provider import ORIGIN, SYSTEM, get_client
from service import events, open_stream
from transport import Provider, chunk, collect, parse_events


class ChatExamples(unittest.TestCase):
    def setUp(self):
        self.source = Provider(chunk("سلا"), chunk("م!"))
        app.dependency_overrides[get_client] = self.source.dependency
        self.addCleanup(app.dependency_overrides.clear)
        self.client = TestClient(app, raise_server_exceptions=False)
        self.addCleanup(self.client.close)

    def test_step_1_validate_message_and_allow_page(self):
        response = self.client.post("/api/chat", json={"message": "  "}, headers={"Origin": ORIGIN})
        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.json(), {"detail": "invalid_message"})
        self.assertEqual(response.headers.get("access-control-allow-origin"), ORIGIN)
        self.assertEqual(self.source.requests, [])

    def test_step_2_open_stream_with_two_roles(self):
        async def check():
            async with self.source.client() as client:
                stream = await open_stream(client, "alpha", "CDN چیست؟")
                self.assertEqual([c.choices[0].delta.content async for c in stream], ["سلا", "م!"])

        asyncio.run(check())
        request, = self.source.requests
        self.assertEqual(request["model"], "alpha")
        self.assertIs(request["stream"], True)
        self.assertEqual(request["messages"], [
            {"role": "system", "content": SYSTEM}, {"role": "user", "content": "CDN چیست؟"}
        ])

    def test_step_3_forward_text_and_finish(self):
        async def check():
            async with self.source.client() as client:
                stream = await client.chat.completions.create(
                    model="alpha", messages=[{"role": "user", "content": "test"}], stream=True
                )
                return await collect(events(stream))

        self.assertEqual(asyncio.run(check()), [{"text": "سلا"}, {"text": "م!"}, "[DONE]"])

    def test_step_4_serve_stream_and_handle_errors(self):
        response = self.client.post("/api/chat", json={"message": "سلام"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(parse_events(response.text), [{"text": "سلا"}, {"text": "م!"}, "[DONE]"])
        self.source.status = 503
        response = self.client.post("/api/chat", json={"message": "سلام"})
        self.assertEqual(response.status_code, 502)
        self.assertEqual(response.json(), {"detail": "model_unavailable"})
