"""Requests to the model provider: upload large files once and pick a model that accepts every input."""

from __future__ import annotations

import hashlib

from media import INLINE_LIMIT, PDF_TYPE, detect_type, encoded_size, to_part

UPLOAD_PURPOSE = "user_data"


class UnsupportedInputError(Exception):
    """No model accepts every kind of content a request has."""

    def __init__(self, needed: list[str]):
        super().__init__("no model accepts all of: " + ", ".join(needed))
        self.needed = needed


def attach(client, data: bytes, filename: str, uploads: dict[str, str], *, detail: str = "auto") -> dict:
    """The content part of one file. A PDF too large to send inline is uploaded once and sent by its File ID."""
    media_type = detect_type(data)
    if media_type != PDF_TYPE or encoded_size(len(data)) <= INLINE_LIMIT:
        return to_part(data, filename, detail=detail)

    key = hashlib.sha256(data).hexdigest()
    if key not in uploads:
        uploaded = client.files.create(file=(filename, data, media_type), purpose=UPLOAD_PURPOSE)
        uploads[key] = uploaded.id
    return to_part(data, filename, detail=detail, file_id=uploads[key])


def choose_model(messages: list[dict], models: list[dict]) -> str:
    """The name of the cheapest model that accepts every kind of content in the messages."""
    needed = set()
    for message in messages:
        content = message.get("content")
        if isinstance(content, str):
            needed.add("text")
        elif isinstance(content, list):
            needed.update(part["type"] for part in content)

    best = None
    for model in models:
        if needed <= set(model["inputs"]) and (best is None or model["price"] < best["price"]):
            best = model
    if best is None:
        raise UnsupportedInputError(sorted(needed))
    return best["name"]
