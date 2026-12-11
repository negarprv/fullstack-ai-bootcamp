"""The providers in providers.json, and one OpenAI client for each of them."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path

from openai import OpenAI

TIMEOUT_SECONDS = 30.0


class MissingKeyError(Exception):
    """The environment variable that holds a provider's key is missing or empty."""


@dataclass
class Provider:
    name: str
    base_url: str
    api_key_env: str
    model: str
    input_per_million: float
    output_per_million: float


def load_providers(path: str | Path) -> list[Provider]:
    entries = json.loads(Path(path).read_text(encoding="utf-8"))
    providers = []
    names = []
    for entry in entries:
        provider = Provider(**entry)
        provider.base_url = provider.base_url.rstrip("/")
        if provider.name in names:
            raise ValueError(f"duplicate provider name: {provider.name}")
        if provider.input_per_million < 0 or provider.output_per_million < 0:
            raise ValueError(f"negative price for provider: {provider.name}")
        names.append(provider.name)
        providers.append(provider)
    return providers


def make_client(provider: Provider) -> OpenAI:
    api_key = os.environ.get(provider.api_key_env, "").strip()
    if not api_key:
        raise MissingKeyError(f"{provider.api_key_env} is missing or empty")
    return OpenAI(base_url=provider.base_url, api_key=api_key, timeout=TIMEOUT_SECONDS, max_retries=0)
