"""Settings for the chat service, read from environment variables so no key lives in the code."""

from __future__ import annotations

import os
from dataclasses import dataclass


class SettingsError(Exception):
    """A required environment variable is missing or empty."""


@dataclass
class Settings:
    base_url: str
    api_key: str
    model: str


def load_settings() -> Settings:
    # TODO: step 1
    raise NotImplementedError
