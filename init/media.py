"""Bytes of a creator's files: find out what they are and turn them into content parts of a chat message."""

from __future__ import annotations

import base64  # noqa: F401  (step 2)

INLINE_LIMIT = 8 * 1024 * 1024  # the most Base64 characters one part may carry inside a request
IMAGE_TYPES = ("image/png", "image/jpeg", "image/gif", "image/webp")
AUDIO_FORMATS = {"audio/wav": "wav", "audio/mpeg": "mp3"}
PDF_TYPE = "application/pdf"
VIDEO_TYPE = "video/mp4"


class MediaError(Exception):
    """A file the desk cannot send as it is."""


def detect_type(data: bytes) -> str:
    """The media type of a file, read from its first bytes."""
    # TODO: step 1
    raise NotImplementedError


def encoded_size(size: int) -> int:
    """How many characters the Base64 form of ``size`` bytes has."""
    # TODO: step 2
    raise NotImplementedError


def to_part(data: bytes, filename: str, *, detail: str = "auto", file_id: str | None = None) -> dict:
    """The content part that carries one file inside a chat message."""
    # TODO: steps 2 and 3
    raise NotImplementedError
