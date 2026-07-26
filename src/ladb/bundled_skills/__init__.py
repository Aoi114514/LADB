"""Read-only registry for skills distributed with LADB."""

from __future__ import annotations

import re
from importlib.resources import files
from pathlib import PurePosixPath
from typing import Any

_SKILL_NAME = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
_TEXT_SUFFIXES = {".md", ".yaml", ".yml"}


def list_bundled_skills() -> list[dict[str, Any]]:
    """Return metadata and packaged file paths for every bundled skill."""
    root = files(__package__)
    result: list[dict[str, Any]] = []
    for entry in sorted(root.iterdir(), key=lambda item: item.name):
        if not entry.is_dir() or not _SKILL_NAME.fullmatch(entry.name):
            continue
        skill_file = entry.joinpath("SKILL.md")
        if not skill_file.is_file():
            continue
        metadata = _read_frontmatter(skill_file.read_text(encoding="utf-8"))
        if metadata["name"] != entry.name:
            raise ValueError(
                f"bundled skill directory {entry.name!r} does not match "
                f"frontmatter name {metadata['name']!r}"
            )
        result.append(
            {
                "name": metadata["name"],
                "description": metadata["description"],
                "files": _list_text_files(entry),
                "entry_uri": f"ladb://skills/{entry.name}/SKILL.md",
            }
        )
    return result


def read_bundled_skill_file(skill_name: str, file_path: str) -> str:
    """Read one validated text file from a bundled skill."""
    if not _SKILL_NAME.fullmatch(skill_name):
        raise ValueError("invalid bundled skill name")
    relative = _validated_relative_path(file_path)
    skill_root = files(__package__).joinpath(skill_name)
    skill_file = skill_root.joinpath(*relative.parts)
    if (
        not skill_root.joinpath("SKILL.md").is_file()
        or relative.suffix.lower() not in _TEXT_SUFFIXES
        or not skill_file.is_file()
    ):
        raise FileNotFoundError(
            f"bundled skill file not found: {skill_name}/{relative.as_posix()}"
        )
    return skill_file.read_text(encoding="utf-8")


def _validated_relative_path(file_path: str) -> PurePosixPath:
    if not file_path or "\\" in file_path:
        raise ValueError("bundled skill file path must be a POSIX relative path")
    relative = PurePosixPath(file_path)
    if relative.is_absolute() or any(
        part in {"", ".", ".."} for part in relative.parts
    ):
        raise ValueError("bundled skill file path must not escape the skill directory")
    return relative


def _list_text_files(root: Any) -> list[str]:
    found: list[str] = []

    def visit(node: Any, prefix: PurePosixPath) -> None:
        for child in sorted(node.iterdir(), key=lambda item: item.name):
            relative = prefix / child.name
            if child.is_dir():
                visit(child, relative)
            elif child.is_file() and relative.suffix.lower() in _TEXT_SUFFIXES:
                found.append(relative.as_posix())

    visit(root, PurePosixPath())
    return found


def _read_frontmatter(content: str) -> dict[str, str]:
    lines = content.splitlines()
    if not lines or lines[0] != "---":
        raise ValueError("bundled SKILL.md must start with YAML frontmatter")
    try:
        end = lines.index("---", 1)
    except ValueError as exc:
        raise ValueError("bundled SKILL.md frontmatter is not closed") from exc

    values: dict[str, str] = {}
    for line in lines[1:end]:
        key, separator, value = line.partition(":")
        if separator and key.strip() in {"name", "description"}:
            values[key.strip()] = value.strip().strip("\"'")
    if not values.get("name") or not values.get("description"):
        raise ValueError("bundled SKILL.md requires name and description")
    return values
