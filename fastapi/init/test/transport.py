"""Exercise the official asynchronous client against local, scripted HTTP responses."""
import json

import httpx2
from openai import AsyncOpenAI


def chunk(text):
    return {"choices": [{"index": 0, "delta": {"content": text}, "finish_reason": None}]}


class Chunks(httpx2.AsyncByteStream):
    def __init__(self, packets):
        self.packets = packets

    async def __aiter__(self):
        for packet in self.packets:
            if isinstance(packet, Exception):
                raise packet
            frame = {"id": "chat-42", "model": "sample", "object": "chat.completion.chunk",
                     "created": 5, **packet}
            yield f"data: {json.dumps(frame)}\n\n".encode()
        yield b"data: [DONE]\n\n"


class Provider:
    def __init__(self, *packets, status=200):
        self.packets = packets
        self.status = status
        self.requests = []

    def handle(self, request):
        self.requests.append(json.loads(request.content))
        if self.status != 200:
            return httpx2.Response(self.status, json={"error": {"message": "private details"}})
        if not self.requests[-1].get("stream"):
            return httpx2.Response(200, json={
                "id": "chat-42", "model": "sample", "object": "chat.completion", "created": 5,
                "choices": [{"index": 0, "message": {"role": "assistant", "content": "one"},
                             "finish_reason": "stop"}],
            })
        return httpx2.Response(200, stream=Chunks(self.packets), headers={"Content-Type": "text/event-stream"})

    def client(self):
        return AsyncOpenAI(
            api_key="offline-test", base_url="https://offline.invalid/v1", max_retries=0,
            http_client=httpx2.AsyncClient(transport=httpx2.MockTransport(self.handle)),
        )

    async def dependency(self):
        async with self.client() as client:
            yield client


def parse_events(content):
    """Collect complete data fields, allowing LF, CRLF, CR and optional spaces."""
    text = content.decode() if isinstance(content, bytes) else content
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    data, events = [], []
    for line in lines[:-1]:
        if line.startswith("data:"):
            data.append(line[6:] if line.startswith("data: ") else line[5:])
        elif line == "" and data:
            payload = "\n".join(data)
            events.append(payload if payload == "[DONE]" else json.loads(payload))
            data = []
    if data or lines[-1].startswith("data:"):
        raise AssertionError("بعد از هر رویداد یک خط خالی بفرستید.")
    return events


async def collect(iterator):
    parts = [p.encode() if isinstance(p, str) else p async for p in iterator]
    return parse_events(b"".join(parts))
