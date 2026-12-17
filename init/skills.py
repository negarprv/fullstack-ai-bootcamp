"""Agent skills of the Bazaar repository: read SKILL.md files, check them and find the ones an agent can load."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml  # noqa: F401  (step 1)

SKILL_FILE = "SKILL.md"
SOURCES = (".claude/skills", ".agents/skills")  # read in this order: a later source wins
NAME_MAX = 64
DESCRIPTION_MAX = 1024


class SkillError(Exception):
    """The frontmatter of a SKILL.md cannot be read."""


@dataclass(frozen=True)
class Skill:
    name: str
    description: str
    folder: Path


def read_frontmatter(text: str) -> dict:
    """The frontmatter of a SKILL.md as a dict, or SkillError when it cannot be read."""
    # TODO: step 1
    raise NotImplementedError


def check_skill(folder: Path) -> list[str]:
    """The problem codes of one skill folder, in the order of the statement's table."""
    # TODO: step 2
    raise NotImplementedError


def find_skills(project: Path) -> dict[str, Skill]:
    """The valid skills of both sources by name, sorted; a missing source folder adds nothing."""
    # TODO: step 3
    raise NotImplementedError
