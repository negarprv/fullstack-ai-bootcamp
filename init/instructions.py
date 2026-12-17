"""AGENTS.md files: the instructions an agent reads before it touches a file."""

from __future__ import annotations

from pathlib import Path

AGENTS_FILE = "AGENTS.md"


def instruction_files(project: Path, file: str) -> list[str]:
    """The AGENTS.md files on the way from the project root to ``file``, the nearest last."""
    # TODO: step 4
    raise NotImplementedError
