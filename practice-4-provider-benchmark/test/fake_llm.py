"""A small OpenAI-compatible chat server for tests. Standard library only.

It listens on 127.0.0.1 and answers ``POST <prefix>/chat/completions`` like an
OpenAI-compatible provider, so the official SDK and plain HTTP clients both work
against it without a real API key or network access.

    with FakeLLM(api_key="sk-test", delay=0.05) as llm:
        llm.base_url               # http://127.0.0.1:<port>/v1
        llm.requests               # every request: {"path", "headers", "body"}
        llm.script(500, {"content": "hi", "finish_reason": "length"})

Outcomes queued with ``script`` are used one per request, in order: an int is
answered as that HTTP error status, a dict overrides parts of a normal answer
(content, finish_reason, prompt_tokens, completion_tokens, delay, choices, usage).
Error answers carry ``x-should-retry: false`` so SDK clients fail fast.

Token usage is deterministic: every message costs 4 + its number of words, the
request costs 3 more, and the answer costs its number of words (at least 1);
both are multiplied by ``token_factor``.
"""

from __future__ import annotations

import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

for _name in ("NO_PROXY", "no_proxy"):
    _hosts = [h for h in os.environ.get(_name, "").split(",") if h]
    for _host in ("127.0.0.1", "localhost"):
        if _host not in _hosts:
            _hosts.append(_host)
    os.environ[_name] = ",".join(_hosts)

_ERRORS = {400: "Bad request.", 401: "Incorrect API key provided.", 404: "Not found.",
           429: "Rate limit reached.", 500: "Internal server error.", 503: "The server is overloaded."}


def count_words(text) -> int:
    return len(str(text or "").split())


class FakeLLM:
    def __init__(self, *, api_key: str = "sk-test", delay: float = 0.0, reply=None, prefix: str = "/v1",
                 token_factor: int = 1):
        self.api_key = api_key
        self.delay = delay
        self.reply = reply or (lambda body: "OK")
        self.prefix = "/" + prefix.strip("/") if prefix.strip("/") else ""
        self.token_factor = token_factor
        self.requests: list[dict] = []
        self._script: list = []
        self._lock = threading.Lock()
        self._server: ThreadingHTTPServer | None = None
        self.base_url = ""

    def script(self, *outcomes) -> "FakeLLM":
        with self._lock:
            self._script.extend(outcomes)
        return self

    @property
    def chat_requests(self) -> list[dict]:
        return [r for r in self.requests if r["path"].rstrip("/").endswith("/chat/completions")]

    def usage_for(self, body: dict, content: str) -> tuple[int, int]:
        messages = body.get("messages") or []
        prompt = sum(4 + count_words(m.get("content")) for m in messages if isinstance(m, dict)) + 3
        return prompt * self.token_factor, max(1, count_words(content)) * self.token_factor

    def _answer(self, handler: BaseHTTPRequestHandler) -> tuple[int, dict]:
        length = int(handler.headers.get("Content-Length") or 0)
        raw = handler.rfile.read(length) if length else b""
        try:
            body = json.loads(raw.decode("utf-8")) if raw else {}
        except ValueError:
            body = {"_raw": raw.decode("utf-8", "replace")}
        record = {"path": handler.path, "method": handler.command,
                  "headers": {k.lower(): v for k, v in handler.headers.items()}, "body": body}
        with self._lock:
            self.requests.append(record)
        if handler.command != "POST" or handler.path.rstrip("/") != f"{self.prefix}/chat/completions":
            return 404, {"error": {"message": f"Unknown route {handler.command} {handler.path}",
                                   "type": "invalid_request_error"}}
        if record["headers"].get("authorization") != f"Bearer {self.api_key}":
            return 401, {"error": {"message": _ERRORS[401], "type": "invalid_request_error",
                                   "code": "invalid_api_key"}}
        with self._lock:
            outcome = self._script.pop(0) if self._script else {}
        if isinstance(outcome, int):
            return outcome, {"error": {"message": _ERRORS.get(outcome, "Request failed."), "type": "api_error"}}
        delay = outcome.get("delay", self.delay)
        if delay:
            time.sleep(delay)
        content = outcome.get("content", None)
        if content is None and "content" not in outcome:
            content = self.reply(body)
        prompt_tokens, completion_tokens = self.usage_for(body, content or "")
        prompt_tokens = outcome.get("prompt_tokens", prompt_tokens)
        completion_tokens = outcome.get("completion_tokens", completion_tokens)
        choices = outcome.get("choices", [{"index": 0, "finish_reason": outcome.get("finish_reason", "stop"),
                                           "message": {"role": "assistant", "content": content}}])
        usage = outcome.get("usage", {"prompt_tokens": prompt_tokens, "completion_tokens": completion_tokens,
                                      "total_tokens": prompt_tokens + completion_tokens})
        answer = {"id": f"chatcmpl-{len(self.requests)}", "object": "chat.completion", "created": int(time.time()),
                  "model": body.get("model", "unknown"), "choices": choices}
        if usage is not None:
            answer["usage"] = usage
        return 200, answer

    def start(self) -> "FakeLLM":
        fake = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def _reply(self):
                status, payload = fake._answer(self)
                data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                if status >= 400:
                    self.send_header("x-should-retry", "false")
                self.end_headers()
                self.wfile.write(data)

            do_POST = _reply  # noqa: N815
            do_GET = _reply  # noqa: N815

            def log_message(self, *args):
                pass

        self._server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self._server.daemon_threads = True
        threading.Thread(target=self._server.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True).start()
        self.base_url = f"http://127.0.0.1:{self._server.server_address[1]}{self.prefix}"
        return self

    def stop(self) -> None:
        if self._server is not None:
            self._server.shutdown()
            self._server.server_close()
            self._server = None

    def __enter__(self) -> "FakeLLM":
        return self.start()

    def __exit__(self, *exc) -> None:
        self.stop()
