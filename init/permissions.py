"""Permission rules of the Bazaar coding agent: ordered rules, and the last matching rule wins."""

from __future__ import annotations

EFFECTS = ("allow", "ask", "deny")
DEFAULT_EFFECT = "ask"


def matches(pattern: str, value: str) -> bool:
    """Whether ``pattern`` matches the whole ``value``; only * and ? are special."""
    # TODO: step 5
    raise NotImplementedError


def decide(rules: list[dict], action: str, resource: str) -> str:
    """The effect of the last rule that matches the action and the resource, or ask."""
    # TODO: step 5
    raise NotImplementedError


def check_request(rules: list[dict], request: dict) -> str:
    """The answer to a whole request: deny beats ask, and ask beats allow."""
    # TODO: step 6
    raise NotImplementedError
