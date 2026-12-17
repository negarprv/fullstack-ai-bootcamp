"""Bytes of a creator's files: find out what they are and turn them into content parts of a chat message."""

from __future__ import annotations

import base64

INLINE_LIMIT = 8 * 1024 * 1024  # the most Base64 characters one part may carry inside a request
IMAGE_TYPES = ("image/png", "image/jpeg", "image/gif", "image/webp")
AUDIO_FORMATS = {"audio/wav": "wav", "audio/mpeg": "mp3"}
PDF_TYPE = "application/pdf"
VIDEO_TYPE = "video/mp4"


class MediaError(Exception):
    """A file the desk cannot send as it is."""


def detect_type(data: bytes) -> str:
    """The media type of a file, read from its first bytes."""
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
        return PDF_TYPE
    if data[4:8] == b"ftyp":
        return VIDEO_TYPE
    raise MediaError("unknown or unsupported file type")


def encoded_size(size: int) -> int:
    """How many characters the Base64 form of ``size`` bytes has."""
    return (size + 2) // 3 * 4


def to_part(data: bytes, filename: str, *, detail: str = "auto", file_id: str | None = None) -> dict:
    """The content part that carries one file inside a chat message."""
    media_type = detect_type(data)
    if file_id is not None:
        if media_type != PDF_TYPE:
            raise MediaError("only a PDF can be sent by its file ID")
        return {"type": "file", "file": {"file_id": file_id}}
    if media_type == VIDEO_TYPE:
        raise MediaError("a video cannot be sent inside a chat message")
    if encoded_size(len(data)) > INLINE_LIMIT:
        raise MediaError("the file is too large to send inline")

    encoded = base64.b64encode(data).decode("ascii")
    if media_type in IMAGE_TYPES:
        return {"type": "image_url", "image_url": {"url": data_url(media_type, encoded), "detail": detail}}
    if media_type == PDF_TYPE:
        return {"type": "file", "file": {"filename": filename, "file_data": data_url(media_type, encoded)}}
    return {"type": "input_audio", "input_audio": {"data": encoded, "format": AUDIO_FORMATS[media_type]}}


def data_url(media_type: str, encoded: str) -> str:
    return f"data:{media_type};base64,{encoded}"
