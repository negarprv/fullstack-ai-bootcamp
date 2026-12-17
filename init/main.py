"""The Aparat media desk: send a creator's package to a model, make subtitles and order a teaser.

Copy .env.example to .env, put the provider's address and key there, then run from this folder:

    python main.py

The files of the package are in package/, the models of the provider in models.json, and the
subtitles and the teaser are written to out/.
"""

from __future__ import annotations

import json
import os
import time
from pathlib import Path

import httpx2
from dotenv import load_dotenv
from openai import OpenAI

from desk import attach, choose_model
from studio import start_video, to_srt, transcribe, wait_for_video

HERE = Path(__file__).resolve().parent
SYSTEM_PROMPT = (
    "You help creators on Aparat publish their videos. Reply in Persian: a title of at most ten words "
    "on the first line, then a description of at most two sentences."
)
REQUEST = "برای این ویدیو یک عنوان و یک توضیح کوتاه بنویس. بریف اسپانسر، تصویر بندانگشتی و سه فریم از ویدیو پیوست شده‌اند."
FILES = ("brief.pdf", "thumb.png")
FRAME_DETAIL = "low"
TEASER_PROMPT = ("A six-second teaser for a cooking vlog: Narenj tea brewing in a glass teapot, "
                 "warm morning light, no text on screen.")
TEASER_SECONDS = 6


def make_clients() -> tuple[OpenAI, httpx2.Client]:
    """An SDK client for chat, files and speech, and a plain HTTP client for video jobs."""
    base_url = os.environ["LLM_BASE_URL"].rstrip("/")
    api_key = os.environ["LLM_API_KEY"]
    client = OpenAI(base_url=base_url, api_key=api_key, timeout=60, max_retries=0)
    http = httpx2.Client(base_url=base_url, headers={"Authorization": f"Bearer {api_key}"}, timeout=60)
    return client, http


def run(package: Path = HERE / "package", out: Path = HERE / "out", *, sleep=time.sleep,
        clock=time.monotonic) -> dict:
    package, out = Path(package), Path(out)
    config = json.loads((HERE / "models.json").read_text(encoding="utf-8"))
    out.mkdir(parents=True, exist_ok=True)
    client, http = make_clients()
    with http:
        segments = transcribe(client, config["transcribe"], (package / "voice.wav").read_bytes(), "voice.wav")
        srt = to_srt(segments)
        (out / "voice.srt").write_text(srt, encoding="utf-8")
        transcript = " ".join(segment["text"].strip() for segment in segments if segment["text"].strip())

        uploads: dict[str, str] = {}
        content = [{"type": "text", "text": REQUEST}, {"type": "text", "text": f"متن پیام صوتی تولیدکننده: {transcript}"}]
        for name in FILES:
            content.append(attach(client, (package / name).read_bytes(), name, uploads))
        for frame in sorted((package / "frames").iterdir()):
            content.append(attach(client, frame.read_bytes(), frame.name, uploads, detail=FRAME_DETAIL))
        messages = [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": content}]
        model = choose_model(messages, config["chat"])
        answer = client.chat.completions.create(model=model, messages=messages, max_completion_tokens=300)

        video_id = start_video(http, config["video"], TEASER_PROMPT, TEASER_SECONDS)
        teaser = wait_for_video(http, video_id, sleep=sleep, clock=clock)
        (out / "teaser.mp4").write_bytes(teaser)
    return {"model": model, "parts": [part["type"] for part in content], "uploads": len(uploads),
            "cues": srt.count(" --> "), "teaser_bytes": len(teaser), "answer": answer.choices[0].message.content}


def show(report: dict) -> None:
    print(f"Model: {report['model']}")
    print(f"Content parts: {', '.join(report['parts'])}")
    print(f"Uploaded files: {report['uploads']}")
    print(f"Subtitles: out/voice.srt ({report['cues']} cues)")
    print(f"Teaser: out/teaser.mp4 ({report['teaser_bytes']} bytes)")
    print()
    print(report["answer"])


if __name__ == "__main__":
    load_dotenv(HERE / ".env")
    show(run())
