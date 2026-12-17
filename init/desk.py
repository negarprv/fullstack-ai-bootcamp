"""Requests to the model provider: upload large files once and pick a model that accepts every input."""

from __future__ import annotations

import hashlib  # noqa: F401  (step 3)

from media import INLINE_LIMIT, PDF_TYPE, detect_type, encoded_size, to_part  # noqa: F401  (step 3)

UPLOAD_PURPOSE = "user_data"


class UnsupportedInputError(Exception):
    """No model accepts every kind of content a request has."""

    def __init__(self, needed: list[str]):
        super().__init__("no model accepts all of: " + ", ".join(needed))
        self.needed = needed


def attach(client, data: bytes, filename: str, uploads: dict[str, str], *, detail: str = "auto") -> dict:
    """The content part of one file. A PDF too large to send inline is uploaded once and sent by its File ID."""
    # TODO: step 3
    raise NotImplementedError


def choose_model(messages: list[dict], models: list[dict]) -> str:
    """The name of the cheapest model that accepts every kind of content in the messages."""
    # TODO: step 4
    raise NotImplementedError
