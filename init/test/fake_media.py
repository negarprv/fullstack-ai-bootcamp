"""A small media provider for tests: chat with content parts, files, speech to text and video jobs.

Standard library only. It listens on 127.0.0.1 and answers like an OpenAI-compatible provider, so the
official SDK and plain HTTP clients both work against it without a real key or network access.

    with FakeMedia(api_key="sk-test", models={"nava-vision": ["text", "image_url", "file"]}) as media:
        media.base_url          # http://127.0.0.1:<port>/v1
        media.requests          # every request: {"path", "method", "headers", "json", "fields", "files"}
        media.segments = [...]  # what speech to text returns: dicts with start, end and text
        media.video_steps = ["queued", "in_progress", "completed"]
        media.video_retry_after = {2: 3}   # the 2nd status poll of a job answers 429 with Retry-After: 3

Routes, all under the prefix and all behind the bearer key:

    POST /chat/completions       JSON. Every content part is checked the way a strict provider checks it:
                                 data URLs must be valid Base64 whose bytes match the declared type, audio
                                 is raw Base64, a file part has a known file_id or a PDF data URL with a
                                 filename, and each part type must be one the model accepts (``models``).
    POST /files                  multipart file + purpose -> a file object with id "file-<n>"
    POST /audio/transcriptions   multipart file + model; response_format json, text or verbose_json
    POST /videos                 JSON model, prompt, seconds -> a job "video_<n>" with status "queued"
    GET  /videos/<id>            the next status in video_steps (the last one repeats); a poll number in
                                 video_retry_after answers 429 with that Retry-After instead
    GET  /videos/<id>/content    the MP4 bytes once the job has reported "completed", 404 before

Error answers use the OpenAI error shape and carry ``x-should-retry: false`` so SDK clients fail fast.
"""

from __future__ import annotations

import base64
import binascii
import json
import os
import re
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

for _name in ("NO_PROXY", "no_proxy"):
    _hosts = [h for h in os.environ.get(_name, "").split(",") if h]
    for _host in ("127.0.0.1", "localhost"):
        if _host not in _hosts:
            _hosts.append(_host)
    os.environ[_name] = ",".join(_hosts)

# A tiny file that starts like an MP4 (an ftyp box); enough for type checks, not a playable video.
MP4_BYTES = (b"\x00\x00\x00\x18ftypisom\x00\x00\x02\x00isomiso2"
             b"\x00\x00\x00\x08free\x00\x00\x00\x10mdat\x00\x11\x22\x33\x44\x55\x66\x77")
DEFAULT_SEGMENTS = [
    {"start": 0.0, "end": 2.5, "text": "سلام به همه."},
    {"start": 2.5, "end": 5.0, "text": "این ویدیو آزمایشی است."},
]
FILE_PURPOSES = {"assistants", "batch", "fine-tune", "vision", "user_data", "evals"}
IMAGE_TYPES = {"image/png", "image/jpeg", "image/gif", "image/webp"}
DETAILS = {"auto", "low", "high", "original"}
AUDIO_TYPES = {"wav": "audio/wav", "mp3": "audio/mpeg"}
DATA_URL = re.compile(r"data:([a-z]+/[a-z0-9.+-]+);base64,(.*)", re.DOTALL)


def sniff(data: bytes) -> str | None:
    """The media type of some bytes from their first bytes, or None."""
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data.startswith((b"GIF87a", b"GIF89a")):
        return "image/gif"
    if data.startswith(b"RIFF") and data[8:12] == b"WEBP":
        return "image/webp"
    if data.startswith(b"RIFF") and data[8:12] == b"WAVE":
        return "audio/wav"
    if data.startswith(b"ID3"):
        return "audio/mpeg"
    if data.startswith(b"%PDF-"):
        return "application/pdf"
    if data[4:8] == b"ftyp":
        return "video/mp4"
    return None


def b64decode(text) -> bytes | None:
    if not isinstance(text, str) or not text:
        return None
    try:
        return base64.b64decode(text, validate=True)
    except (binascii.Error, ValueError):
        return None


def parse_multipart(content_type: str, body: bytes) -> tuple[dict, dict]:
    """(fields, files) of a multipart/form-data body; a field keeps every value it was sent with."""
    match = re.search(r'boundary="?([^";]+)"?', content_type or "")
    fields: dict[str, list[str]] = {}
    files: dict[str, dict] = {}
    if not match:
        return fields, files
    delimiter = b"--" + match.group(1).encode("latin-1")
    for chunk in body.split(delimiter)[1:]:
        if chunk.startswith(b"--"):
            break
        chunk = chunk.removeprefix(b"\r\n").removesuffix(b"\r\n")
        head, _, data = chunk.partition(b"\r\n\r\n")
        headers = {}
        for line in head.decode("utf-8", "replace").split("\r\n"):
            key, _, value = line.partition(":")
            headers[key.strip().lower()] = value.strip()
        disposition = headers.get("content-disposition", "")
        name = re.search(r'(?:^|;)\s*name="([^"]*)"', disposition)
        filename = re.search(r'(?:^|;)\s*filename="([^"]*)"', disposition)
        if not name:
            continue
        if filename:
            files[name.group(1)] = {"filename": filename.group(1), "data": data,
                                    "content_type": headers.get("content-type", "")}
        else:
            fields.setdefault(name.group(1), []).append(data.decode("utf-8", "replace"))
    return fields, files


class _Reply:
    def __init__(self, status: int, payload=None, *, body: bytes | None = None, content_type: str = "application/json",
                 headers: dict | None = None):
        self.status = status
        self.body = body if body is not None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.content_type = content_type
        self.headers = headers or {}


def _error(status: int, message: str, code: str | None = None, param: str | None = None, headers=None) -> _Reply:
    kind = "invalid_request_error" if status < 500 else "api_error"
    return _Reply(status, {"error": {"message": message, "type": kind, "param": param, "code": code}}, headers=headers)


class FakeMedia:
    def __init__(self, *, api_key: str = "sk-test", prefix: str = "/v1", models: dict | None = None,
                 reply=None, segments: list[dict] | None = None, language: str = "persian"):
        self.api_key = api_key
        self.prefix = "/" + prefix.strip("/") if prefix.strip("/") else ""
        self.models = {name: set(kinds) for name, kinds in (models or {}).items()}
        self.reply = reply or (lambda body: "OK")
        self.segments = list(DEFAULT_SEGMENTS if segments is None else segments)
        self.language = language
        self.video_steps = ["queued", "in_progress", "completed"]
        self.video_retry_after: dict[int, str | int | None] = {}
        self.video_error = "The video could not be generated."
        self.video_bytes = MP4_BYTES
        self.requests: list[dict] = []
        self.files: dict[str, dict] = {}
        self.jobs: dict[str, dict] = {}
        self._lock = threading.Lock()
        self._server: ThreadingHTTPServer | None = None
        self.base_url = ""

    # ------------------------------------------------------------------ views for tests
    def requests_to(self, path: str, method: str | None = None) -> list[dict]:
        """Requests whose path (without the prefix) equals or starts with ``path``."""
        full = self.prefix + path
        return [r for r in self.requests
                if (r["path"] == full or r["path"].startswith(full.rstrip("/") + "/"))
                and (method is None or r["method"] == method)]

    @property
    def chat_requests(self) -> list[dict]:
        return [r for r in self.requests if r["path"] == f"{self.prefix}/chat/completions"]

    # ------------------------------------------------------------------ routes
    def _route(self, method: str, path: str, record: dict) -> _Reply:
        if record["headers"].get("authorization") != f"Bearer {self.api_key}":
            return _error(401, "Incorrect API key provided.", "invalid_api_key")
        if not path.startswith(self.prefix + "/"):
            return _error(404, f"Unknown route {method} {path}")
        route = path[len(self.prefix):]
        if method == "POST" and route == "/chat/completions":
            return self._chat(record)
        if method == "POST" and route == "/files":
            return self._upload(record)
        if method == "POST" and route == "/audio/transcriptions":
            return self._transcribe(record)
        if method == "POST" and route == "/videos":
            return self._create_video(record)
        found = re.fullmatch(r"/videos/([^/]+)(/content)?", route)
        if method == "GET" and found:
            return self._video_content(found.group(1)) if found.group(2) else self._video_status(found.group(1))
        return _error(404, f"Unknown route {method} {path}")

    def _check_part(self, part) -> str | None:
        """None when a content part is well formed, else the reason a strict provider would give."""
        if not isinstance(part, dict):
            return "Each content part must be an object."
        kind = part.get("type")
        if kind == "text":
            return None if isinstance(part.get("text"), str) else "A text part needs a string 'text'."
        if kind == "image_url":
            image = part.get("image_url")
            if not isinstance(image, dict) or not isinstance(image.get("url"), str):
                return "An image_url part needs an object 'image_url' with a string 'url'."
            if "detail" in image and image["detail"] not in DETAILS:
                return f"Invalid image detail {image['detail']!r}."
            url = image["url"]
            if url.startswith(("http://", "https://")):
                return None
            found = DATA_URL.fullmatch(url)
            data = b64decode(found.group(2)) if found else None
            if data is None:
                return "The image url must be an http(s) URL or a base64 data URL."
            if found.group(1) not in IMAGE_TYPES:
                return f"Unsupported image type {found.group(1)}."
            if sniff(data) != found.group(1):
                return f"The image data does not match its declared type {found.group(1)}."
            return None
        if kind == "input_audio":
            audio = part.get("input_audio")
            if not isinstance(audio, dict) or audio.get("format") not in AUDIO_TYPES:
                return "An input_audio part needs 'data' and a 'format' of wav or mp3."
            if isinstance(audio.get("data"), str) and audio["data"].startswith("data:"):
                return "input_audio data must be raw base64, not a data URL."
            data = b64decode(audio.get("data"))
            if data is None:
                return "input_audio data is not valid base64."
            if sniff(data) != AUDIO_TYPES[audio["format"]]:
                return f"The audio data is not {audio['format']}."
            return None
        if kind == "file":
            file = part.get("file")
            if not isinstance(file, dict):
                return "A file part needs an object 'file'."
            if "file_id" in file:
                return None if file["file_id"] in self.files else f"No such file: {file['file_id']}."
            found = DATA_URL.fullmatch(file.get("file_data") or "")
            data = b64decode(found.group(2)) if found else None
            if data is None or found.group(1) != "application/pdf" or sniff(data) != "application/pdf":
                return "file_data must be a base64 data URL of a PDF."
            if not isinstance(file.get("filename"), str) or not file["filename"].strip():
                return "A file part with file_data needs a filename."
            return None
        return f"Unknown content part type {kind!r}."

    def _chat(self, record: dict) -> _Reply:
        body = record["json"]
        if not isinstance(body, dict) or not isinstance(body.get("messages"), list) or not body.get("model"):
            return _error(400, "A chat request needs 'model' and a list of 'messages'.")
        kinds = []
        for message in body["messages"]:
            content = message.get("content") if isinstance(message, dict) else None
            if isinstance(content, str):
                kinds.append("text")
                continue
            if not isinstance(content, list):
                return _error(400, "Message content must be a string or a list of parts.", param="messages")
            for part in content:
                problem = self._check_part(part)
                if problem:
                    return _error(400, problem, param="messages")
                kinds.append(part["type"])
        model = body["model"]
        if self.models:
            if model not in self.models:
                return _error(404, f"The model {model} does not exist.", "model_not_found", "model")
            for kind in kinds:
                if kind not in self.models[model]:
                    return _error(400, f"The model {model} does not accept {kind} content.", "unsupported_content")
        content = self.reply(body)
        words = max(1, len(str(content).split()))
        return _Reply(200, {
            "id": f"chatcmpl-{len(self.requests)}", "object": "chat.completion", "created": int(time.time()),
            "model": model, "choices": [{"index": 0, "finish_reason": "stop",
                                         "message": {"role": "assistant", "content": content}}],
            "usage": {"prompt_tokens": 10 * len(kinds), "completion_tokens": words, "total_tokens": 10 * len(kinds) + words},
        })

    def _upload(self, record: dict) -> _Reply:
        file = record["files"].get("file")
        purpose = (record["fields"].get("purpose") or [""])[0]
        if file is None:
            return _error(400, "A file upload needs a 'file' part.", param="file")
        if purpose not in FILE_PURPOSES:
            return _error(400, f"Invalid purpose {purpose!r}.", param="purpose")
        with self._lock:
            file_id = f"file-{len(self.files) + 1}"
            self.files[file_id] = {"filename": file["filename"], "purpose": purpose, "data": file["data"]}
        return _Reply(200, {"id": file_id, "object": "file", "bytes": len(file["data"]), "created_at": int(time.time()),
                            "filename": file["filename"], "purpose": purpose, "status": "processed"})

    def _transcribe(self, record: dict) -> _Reply:
        file = record["files"].get("file")
        model = (record["fields"].get("model") or [""])[0]
        if file is None or not model:
            return _error(400, "A transcription needs a 'file' and a 'model'.")
        if sniff(file["data"]) not in AUDIO_TYPES.values():
            return _error(400, "The file is not a supported audio file.", param="file")
        fmt = (record["fields"].get("response_format") or ["json"])[0]
        segments = [dict(s) for s in self.segments]
        text = " ".join(str(s["text"]).strip() for s in segments if str(s["text"]).strip())
        if fmt == "json":
            return _Reply(200, {"text": text})
        if fmt == "text":
            return _Reply(200, body=text.encode("utf-8"), content_type="text/plain; charset=utf-8")
        if fmt != "verbose_json":
            return _error(400, f"response_format {fmt!r} is not supported by this model.", param="response_format")
        full = [{"id": i, "seek": 0, "start": s["start"], "end": s["end"], "text": s["text"], "tokens": [],
                 "temperature": 0.0, "avg_logprob": -0.2, "compression_ratio": 1.1, "no_speech_prob": 0.01}
                for i, s in enumerate(segments)]
        duration = max([float(s["end"]) for s in segments if isinstance(s.get("end"), int | float)] or [0.0])
        return _Reply(200, {"task": "transcribe", "language": self.language, "duration": duration, "text": text,
                            "segments": full})

    def _create_video(self, record: dict) -> _Reply:
        body = record["json"]
        if not isinstance(body, dict) or not body.get("model") or not str(body.get("prompt") or "").strip():
            return _error(400, "A video needs a 'model' and a 'prompt'.")
        seconds = body.get("seconds")
        if isinstance(seconds, bool) or not isinstance(seconds, int) or not 1 <= seconds <= 20:
            return _error(400, "'seconds' must be a whole number from 1 to 20.", param="seconds")
        with self._lock:
            video_id = f"video_{len(self.jobs) + 1}"
            self.jobs[video_id] = {"id": video_id, "model": body["model"], "prompt": body["prompt"], "seconds": seconds,
                                   "steps": list(self.video_steps), "retry_after": dict(self.video_retry_after),
                                   "error": self.video_error, "polls": 0, "answered": 0, "status": "queued"}
        return _Reply(200, self._job_view(self.jobs[video_id]))

    def _job_view(self, job: dict) -> dict:
        view = {"id": job["id"], "object": "video", "model": job["model"], "status": job["status"],
                "seconds": job["seconds"], "created_at": 1767225600,
                "progress": {"queued": 0, "in_progress": 50, "completed": 100}.get(job["status"], 100)}
        if job["status"] == "failed":
            view["error"] = {"code": "generation_failed", "message": job["error"]}
        return view

    def _video_status(self, video_id: str) -> _Reply:
        with self._lock:
            job = self.jobs.get(video_id)
            if job is None:
                return _error(404, f"No such video: {video_id}.")
            job["polls"] += 1
            if job["polls"] in job["retry_after"]:
                wait = job["retry_after"][job["polls"]]
                headers = {} if wait is None else {"Retry-After": str(wait)}
                return _error(429, "Too many status requests. Slow down.", "rate_limit_exceeded", headers=headers)
            job["status"] = job["steps"][min(job["answered"], len(job["steps"]) - 1)]
            job["answered"] += 1
            return _Reply(200, self._job_view(job))

    def _video_content(self, video_id: str) -> _Reply:
        job = self.jobs.get(video_id)
        if job is None:
            return _error(404, f"No such video: {video_id}.")
        if job["status"] != "completed":
            return _error(404, "The video is not ready yet.")
        return _Reply(200, body=self.video_bytes, content_type="video/mp4")

    # ------------------------------------------------------------------ server
    def _answer(self, handler: BaseHTTPRequestHandler) -> _Reply:
        if handler.headers.get("Transfer-Encoding", "").lower() == "chunked":
            raw = b""
            while True:
                size = int(handler.rfile.readline().strip() or b"0", 16)
                if size == 0:
                    handler.rfile.readline()
                    break
                raw += handler.rfile.read(size)
                handler.rfile.readline()
        else:
            length = int(handler.headers.get("Content-Length") or 0)
            raw = handler.rfile.read(length) if length else b""
        headers = {k.lower(): v for k, v in handler.headers.items()}
        content_type = headers.get("content-type", "")
        record = {"path": handler.path.split("?")[0], "method": handler.command, "headers": headers,
                  "json": None, "fields": {}, "files": {}}
        if content_type.startswith("multipart/form-data"):
            record["fields"], record["files"] = parse_multipart(content_type, raw)
        elif raw:
            try:
                record["json"] = json.loads(raw.decode("utf-8"))
            except ValueError:
                record["json"] = {"_raw": raw.decode("utf-8", "replace")}
        with self._lock:
            self.requests.append(record)
        return self._route(handler.command, record["path"], record)

    def start(self) -> FakeMedia:
        fake = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def _reply(self):
                reply = fake._answer(self)
                self.send_response(reply.status)
                self.send_header("Content-Type", reply.content_type)
                self.send_header("Content-Length", str(len(reply.body)))
                for key, value in reply.headers.items():
                    self.send_header(key, value)
                if reply.status >= 400:
                    self.send_header("x-should-retry", "false")
                self.end_headers()
                self.wfile.write(reply.body)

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

    def __enter__(self) -> FakeMedia:
        return self.start()

    def __exit__(self, *exc) -> None:
        self.stop()
