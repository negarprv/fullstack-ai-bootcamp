"""Check the agent setup of the sample Bazaar repository and review the agent's last session.

    python main.py
"""

from __future__ import annotations

import json
from pathlib import Path

from instructions import instruction_files
from permissions import check_request
from skills import SOURCES, check_skill, find_skills

HERE = Path(__file__).resolve().parent


def load_rules(project: Path) -> list[dict]:
    """The ordered permission rules of a project, from its permissions.json."""
    return json.loads((Path(project) / "permissions.json").read_text(encoding="utf-8"))["permissions"]


def broken_skills(project: Path) -> dict[str, list[str]]:
    """Every skill folder, in every source, that has a problem, with its problem codes."""
    broken = {}
    for source in SOURCES:
        root = Path(project) / source
        if not root.is_dir():
            continue
        for folder in sorted(p for p in root.iterdir() if p.is_dir() and not p.name.startswith(".")):
            problems = check_skill(folder)
            if problems:
                broken[f"{source}/{folder.name}"] = problems
    return broken


def preflight(project: Path = HERE / "workspace", session_path: Path = HERE / "session.json") -> dict:
    project = Path(project).resolve()
    rules = load_rules(project)
    session = json.loads(Path(session_path).read_text(encoding="utf-8"))
    edited = sorted({path for request in session if request["action"] == "edit" for path in request["resources"]})
    return {
        "skills": {name: Path(skill.folder).resolve().relative_to(project).as_posix()
                   for name, skill in find_skills(project).items()},
        "broken": broken_skills(project),
        "instructions": {path: instruction_files(project, path) for path in edited},
        "session": [{**request, "effect": check_request(rules, request)} for request in session],
    }


def show(report: dict) -> None:
    print("Skills the agent can load:")
    for name, folder in report["skills"].items():
        print(f"  {name:<14} {folder}")
    print("Broken skills:")
    for folder, problems in report["broken"].items():
        print(f"  {folder:<30} {', '.join(problems)}")
    print("Instructions for each edited file (nearest last):")
    for path, files in report["instructions"].items():
        print(f"  {path}: {' > '.join(files) or '-'}")
    print("Requests of the last session:")
    for request in report["session"]:
        print(f"  {request['effect']:<6} {request['action']:<6} {' | '.join(request['resources'])}")


if __name__ == "__main__":
    show(preflight())
