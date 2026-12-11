"""Where the product assistant finds its model service: address, key and model name."""

from __future__ import annotations

import os
from dataclasses import dataclass


class ConfigError(Exception):
    """A required environment variable is missing or empty."""


@dataclass
class Config:
    base_url: str
    api_key: str
    model: str


def _read_env(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise ConfigError(f"{name} is missing or empty")
    return value


def load_config() -> Config:
    return Config(
        base_url=_read_env("LLM_BASE_URL"),
        api_key=_read_env("LLM_API_KEY"),
        model=_read_env("LLM_MODEL"),
    )
