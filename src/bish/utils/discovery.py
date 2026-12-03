"""Discovery and invocation of user scripts.

A script locator searches a configurable list of directories (like a private
``$PATH``) for executables. It knows how to build the right argument vector
for bash scripts, shebang scripts, and plain executables.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

__all__ = ["ScriptLocator", "is_path_like"]

_BASH_SUFFIXES = frozenset({".sh", ".bash"})
_PATHISH_CHARS = ("/", os.sep, os.altsep or "/")


def is_path_like(token: str) -> bool:
    """Return ``True`` when *token* looks like a literal path, not a command."""
    return token.startswith((".", "~")) or any(sep and sep in token for sep in _PATHISH_CHARS)


def _read_shebang(path: Path) -> list[str] | None:
    try:
        with path.open("rb") as handle:
            first_line = handle.readline(256)
    except OSError:
        return None
    if not first_line.startswith(b"#!"):
        return None
    try:
        parts = first_line[2:].decode("utf-8", "replace").strip().split()
    except UnicodeError, ValueError:  # pragma: no cover - defensive
        return None
    return parts or None


@dataclass(slots=True)
class ScriptLocator:
    """Find and prepare scripts stored in one or more directories."""

    directories: tuple[Path, ...] = ()
    default_shell: str = "bash"
    _extra_suffixes: tuple[str, ...] = field(default=(".sh", ""), repr=False)

    def search_directories(self) -> tuple[Path, ...]:
        dirs: list[Path] = list(self.directories)
        path_env = os.environ.get("PATH", "")
        for entry in path_env.split(os.pathsep):
            if entry:
                dirs.append(Path(entry))
        return tuple(dirs)

    def find(self, name: str) -> Path | None:
        """Locate *name* in the configured script directories, then ``$PATH``.

        Configured script directories may contain non-executable shebang
        scripts (they are run through their interpreter). Entries found on
        ``$PATH`` must be executable, mirroring normal shell lookup.
        """
        for directory in self.directories:
            found = self._match(directory, name, executable_only=False)
            if found is not None:
                return found

        path_env = os.environ.get("PATH", "")
        for entry in path_env.split(os.pathsep):
            if entry:
                found = self._match(Path(entry), name, executable_only=True)
                if found is not None:
                    return found
        return None

    def _match(self, directory: Path, name: str, *, executable_only: bool) -> Path | None:
        candidates = [directory / name]
        if not Path(name).suffix:
            candidates.extend(directory / f"{name}{suffix}" for suffix in self._extra_suffixes)

        for candidate in candidates:
            if not candidate.is_file():
                continue
            if executable_only and not os.access(candidate, os.X_OK):
                continue
            return candidate
        return None

    def build_argv(self, path: Path, args: tuple[str, ...]) -> list[str]:
        """Return the command line needed to execute *path* with *args*."""
        if path.suffix in _BASH_SUFFIXES:
            return [self.default_shell, str(path), *args]

        shebang = _read_shebang(path)
        if shebang is not None:
            import shutil  # noqa: PLC0415 - only needed for shebang scripts

            interpreter = shutil.which(shebang[0]) or shebang[0]
            if os.access(path, os.X_OK):
                return [str(path), *args]
            return [interpreter, *shebang[1:], str(path), *args]

        if not os.access(path, os.X_OK):
            raise PermissionError(f"permission denied: {path}")

        return [str(path), *args]
