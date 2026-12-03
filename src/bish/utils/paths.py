"""Filesystem and path helpers."""

from __future__ import annotations

import os
from pathlib import Path

__all__ = ["abbreviate_home", "ensure_directory", "is_executable", "resolve_against"]


def resolve_against(path: str | Path, base: Path) -> Path:
    """Expand ``~`` and resolve *path* relative to *base*."""
    candidate = Path(path).expanduser()
    if not candidate.is_absolute():
        candidate = base / candidate
    return candidate.resolve()


def abbreviate_home(path: Path) -> str:
    """Render *path* with ``~`` instead of the home directory prefix."""
    try:
        relative = path.relative_to(Path.home())
    except ValueError:
        return str(path)
    return "~" if relative == Path() else f"~/{relative}"


def is_executable(path: Path) -> bool:
    return path.is_file() and os.access(path, os.X_OK)


def ensure_directory(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    return path
