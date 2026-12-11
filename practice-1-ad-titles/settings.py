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


def _read_env(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise SettingsError(f"{name} is missing")
    return value


def load_settings() -> Settings:
    base_url = _read_env("LLM_BASE_URL")
    api_key = _read_env("LLM_API_KEY")
    model = _read_env("LLM_MODEL")
    return Settings(base_url=base_url.rstrip("/"), api_key=api_key, model=model)
