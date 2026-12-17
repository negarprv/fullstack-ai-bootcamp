"""AGENTS.md files: the instructions an agent reads before it touches a file."""

from __future__ import annotations

from pathlib import Path, PurePosixPath

AGENTS_FILE = "AGENTS.md"


def instruction_files(project: Path, file: str) -> list[str]:
    """The AGENTS.md files on the way from the project root to ``file``, the nearest last."""
    folders = PurePosixPath(file).parent.parts
    found = []
    for depth in range(len(folders) + 1):
        candidate = PurePosixPath(*folders[:depth], AGENTS_FILE)
        if (Path(project) / candidate).is_file():
            found.append(candidate.as_posix())
    return found
