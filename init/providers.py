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
    # TODO: step 1
    raise NotImplementedError


def make_client(provider: Provider) -> OpenAI:
    # TODO: step 2
    raise NotImplementedError
