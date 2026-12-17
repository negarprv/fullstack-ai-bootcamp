"""What the desk makes: subtitles from the creator's voice and a teaser from a video generation job."""

from __future__ import annotations

import time

from media import VIDEO_TYPE, MediaError, detect_type  # noqa: F401  (step 8)

LANGUAGE = "fa"


class JobError(Exception):
    """The video job failed, ran out of time or did not give us an MP4 file."""


def transcribe(client, model: str, data: bytes, filename: str) -> list[dict]:
    """The timed segments of the speech in an audio file, as dicts with start, end and text."""
    # TODO: step 5
    raise NotImplementedError


def to_srt(segments: list[dict]) -> str:
    """The SRT subtitles of the segments."""
    # TODO: step 6
    raise NotImplementedError


def start_video(http, model: str, prompt: str, seconds: int) -> str:
    """Order a video and return the id of its job."""
    # TODO: step 7
    raise NotImplementedError


def wait_for_video(http, video_id: str, *, interval: float = 5.0, timeout: float = 300.0,
                   sleep=time.sleep, clock=time.monotonic) -> bytes:
    """Ask for the job's status until the video is ready, then return the bytes of the MP4 file."""
    # TODO: step 8
    raise NotImplementedError
