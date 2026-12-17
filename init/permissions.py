"""Permission rules of the Bazaar coding agent: ordered rules, and the last matching rule wins."""

from __future__ import annotations

import re

EFFECTS = ("allow", "ask", "deny")
DEFAULT_EFFECT = "ask"
COMMAND_SEPARATORS = re.compile(r"[&|;\n]")


def matches(pattern: str, value: str) -> bool:
    """Whether ``pattern`` matches the whole ``value``; only * and ? are special."""
    p = v = 0
    star = -1
    star_value = 0
    while v < len(value):
        if p < len(pattern) and pattern[p] == "*":
            star = p
            star_value = v
            p += 1
        elif p < len(pattern) and (pattern[p] == "?" or pattern[p] == value[v]):
            p += 1
            v += 1
        elif star != -1:
            star_value += 1
            v = star_value
            p = star + 1
        else:
            return False
    while p < len(pattern) and pattern[p] == "*":
        p += 1
    return p == len(pattern)


def resource_matches(pattern: str, action: str, resource: str) -> bool:
    if matches(pattern, resource):
        return True
    return action == "shell" and pattern.endswith(" *") and matches(pattern[:-2], resource)


def decide(rules: list[dict], action: str, resource: str) -> str:
    """The effect of the last rule that matches the action and the resource, or ask."""
    effect = DEFAULT_EFFECT
    for rule in rules:
        if matches(rule["action"], action) and resource_matches(rule["resource"], action, resource):
            effect = rule["effect"]
    return effect


def check_request(rules: list[dict], request: dict) -> str:
    """The answer to a whole request: deny beats ask, and ask beats allow."""
    action = request["action"]
    resources = request["resources"]
    if action == "shell":
        resources = [part.strip() for command in resources for part in COMMAND_SEPARATORS.split(command)]
        resources = [part for part in resources if part]
    if not resources:
        return DEFAULT_EFFECT

    effects = {decide(rules, action, resource) for resource in resources}
    if "deny" in effects:
        return "deny"
    if "ask" in effects:
        return "ask"
    return "allow"
