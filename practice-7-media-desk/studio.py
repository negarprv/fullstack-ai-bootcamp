"""What the desk makes: subtitles from the creator's voice and a teaser from a video generation job."""

from __future__ import annotations

import time

from media import VIDEO_TYPE, MediaError, detect_type

LANGUAGE = "fa"


class JobError(Exception):
    """The video job failed, ran out of time or did not give us an MP4 file."""


def transcribe(client, model: str, data: bytes, filename: str) -> list[dict]:
    """The timed segments of the speech in an audio file, as dicts with start, end and text."""
    response = client.audio.transcriptions.create(
        file=(filename, data),
        model=model,
        language=LANGUAGE,
        response_format="verbose_json",
        timestamp_granularities=["segment"],
    )
    return [{"start": s.start, "end": s.end, "text": s.text} for s in response.segments]


def to_srt(segments: list[dict]) -> str:
    """The SRT subtitles of the segments."""
    cues = []
    for segment in segments:
        text = segment["text"].strip()
        if not text or segment["end"] <= segment["start"]:
            continue
        cues.append(f"{len(cues) + 1}\n{srt_time(segment['start'])} --> {srt_time(segment['end'])}\n{text}\n\n")
    return "".join(cues)


def srt_time(seconds: float) -> str:
    milliseconds = round(seconds * 1000)
    hours, milliseconds = divmod(milliseconds, 3_600_000)
    minutes, milliseconds = divmod(milliseconds, 60_000)
    secs, milliseconds = divmod(milliseconds, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{milliseconds:03d}"


def start_video(http, model: str, prompt: str, seconds: int) -> str:
    """Order a video and return the id of its job."""
    response = http.post("/videos", json={"model": model, "prompt": prompt, "seconds": seconds})
    if response.status_code not in (200, 201):
        raise JobError(f"the video job was not created (status {response.status_code})")
    return response.json()["id"]


def wait_for_video(http, video_id: str, *, interval: float = 5.0, timeout: float = 300.0,
                   sleep=time.sleep, clock=time.monotonic) -> bytes:
    """Ask for the job's status until the video is ready, then return the bytes of the MP4 file."""
    start = clock()
    while True:
        response = http.get(f"/videos/{video_id}")
        if response.status_code == 200:
            job = response.json()
            if job.get("status") == "completed":
                return download_video(http, video_id)
            if job.get("status") == "failed":
                raise JobError(failure_message(job))
            wait = interval
        elif response.status_code == 429:
            wait = retry_after(response, interval)
        else:
            raise JobError(f"could not check the video job (status {response.status_code})")

        if clock() - start >= timeout:
            raise JobError(f"the video was not ready after {timeout} seconds")
        sleep(wait)


def failure_message(job: dict) -> str:
    error = job.get("error")
    message = error.get("message") if isinstance(error, dict) else None
    return message or "the video job failed"


def retry_after(response, default: float) -> float:
    value = response.headers.get("Retry-After")
    if value is None:
        return default
    try:
        return float(value)
    except ValueError:
        return default


def download_video(http, video_id: str) -> bytes:
    response = http.get(f"/videos/{video_id}/content")
    if response.status_code != 200:
        raise JobError(f"could not download the video (status {response.status_code})")
    try:
        media_type = detect_type(response.content)
    except MediaError as error:
        raise JobError("the downloaded file is not an MP4 video") from error
    if media_type != VIDEO_TYPE:
        raise JobError("the downloaded file is not an MP4 video")
    return response.content
