"""Mutable per-session state shared by all modules."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from bish.config.settings import Settings
from bish.core.aliases import AliasTable

__all__ = ["ShellState"]


@dataclass(slots=True)
class ShellState:
    """State that survives between commands."""

    settings: Settings
    cwd: Path = field(default_factory=Path.cwd)
    env: dict[str, str] = field(default_factory=lambda: dict(os.environ))
    previous_cwd: Path | None = None
    last_status: int = 0
    aliases: AliasTable = field(default_factory=AliasTable)

    def resolve(self, path: str | Path) -> Path:
        """Resolve *path* against the current working directory."""
        candidate = Path(path).expanduser()
        if not candidate.is_absolute():
            candidate = self.cwd / candidate
        return candidate.resolve()

    def change_directory(self, target: str | Path) -> None:
        destination = self.resolve(target)
        if not destination.is_dir():
            raise NotADirectoryError(str(destination))
        self.previous_cwd = self.cwd
        self.cwd = destination
        self.env["PWD"] = str(destination)
