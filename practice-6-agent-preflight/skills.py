"""Agent skills of the Bazaar repository: read SKILL.md files, check them and find the ones an agent can load."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import yaml

SKILL_FILE = "SKILL.md"
SOURCES = (".claude/skills", ".agents/skills")  # read in this order: a later source wins
NAME_MAX = 64
DESCRIPTION_MAX = 1024
NAME_PATTERN = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


class SkillError(Exception):
    """The frontmatter of a SKILL.md cannot be read."""


@dataclass(frozen=True)
class Skill:
    name: str
    description: str
    folder: Path


def read_frontmatter(text: str) -> dict:
    """The frontmatter of a SKILL.md as a dict, or SkillError when it cannot be read."""
    lines = text.split("\n")
    if lines[0].rstrip() != "---":
        raise SkillError("the first line is not ---")
    end = next((i for i in range(1, len(lines)) if lines[i].rstrip() == "---"), None)
    if end is None:
        raise SkillError("the closing --- line is missing")
    try:
        data = yaml.safe_load("\n".join(lines[1:end]))
    except (yaml.YAMLError, ValueError) as error:
        raise SkillError(f"invalid YAML: {error}") from error
    if data is None:
        return {}
    if not isinstance(data, dict):
        raise SkillError("the frontmatter is not a mapping")
    return data


def check_skill(folder: Path) -> list[str]:
    """The problem codes of one skill folder, in the order of the statement's table."""
    skill_file = Path(folder) / SKILL_FILE
    if not skill_file.is_file():
        return ["skill-md-missing"]
    try:
        meta = read_frontmatter(skill_file.read_text(encoding="utf-8"))
    except (SkillError, UnicodeDecodeError):
        return ["frontmatter-invalid"]

    problems = []
    name = meta.get("name")
    if is_blank(name):
        problems.append("name-missing")
    elif not is_valid_name(name):
        problems.append("name-format")
    elif name != Path(folder).name:
        problems.append("name-mismatch")

    description = meta.get("description")
    if not isinstance(description, str) or is_blank(description):
        problems.append("description-missing")
    elif len(description) > DESCRIPTION_MAX:
        problems.append("description-too-long")

    if "metadata" in meta and not is_string_mapping(meta["metadata"]):
        problems.append("metadata-format")
    return problems


def is_blank(value: object) -> bool:
    return value is None or (isinstance(value, str) and value.strip() == "")


def is_valid_name(name: object) -> bool:
    return isinstance(name, str) and len(name) <= NAME_MAX and NAME_PATTERN.fullmatch(name) is not None


def is_string_mapping(value: object) -> bool:
    return isinstance(value, dict) and all(isinstance(k, str) and isinstance(v, str) for k, v in value.items())


def find_skills(project: Path) -> dict[str, Skill]:
    """The valid skills of both sources by name, sorted; a missing source folder adds nothing."""
    found = {}
    for source in SOURCES:
        root = Path(project) / source
        if not root.is_dir():
            continue
        for folder in root.iterdir():
            if not folder.is_dir() or check_skill(folder):
                continue
            meta = read_frontmatter((folder / SKILL_FILE).read_text(encoding="utf-8"))
            found[meta["name"]] = Skill(name=meta["name"], description=meta["description"], folder=folder)
    return dict(sorted(found.items()))
