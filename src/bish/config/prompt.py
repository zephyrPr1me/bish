"""Render the interactive prompt from a user-supplied template."""

from __future__ import annotations

import getpass
import socket
import time
from pathlib import Path
from string import Formatter

__all__ = ["PromptRenderer"]


class _SafeDict(dict[str, str]):
    """Leave unknown placeholders untouched instead of raising."""

    def __missing__(self, key: str) -> str:  # pragma: no cover - trivial
        return "{" + key + "}"


class PromptRenderer:
    """Expand ``{placeholders}`` in a prompt template.

    Supported fields: ``user``, ``host``, ``cwd``, ``cwd_base``, ``time``,
    ``date`` and ``status``.
    """

    def __init__(self, template: str) -> None:
        self._template = template
        self._user = _current_user()
        self._host = socket.gethostname().split(".")[0] or "localhost"

    @property
    def template(self) -> str:
        return self._template

    def render(self, cwd: Path, status: int = 0, *, now: float | None = None) -> str:
        moment = time.localtime(now)
        display_cwd = _abbreviate_home(cwd)
        values = _SafeDict(
            user=self._user,
            host=self._host,
            cwd=display_cwd,
            cwd_base=cwd.name or str(cwd),
            time=time.strftime("%H:%M:%S", moment),
            date=time.strftime("%Y-%m-%d", moment),
            status=str(status),
        )
        try:
            return self._template.format_map(values)
        except (ValueError, IndexError):
            # Malformed template (e.g. a lone "}"); fall back verbatim.
            return self._template

    def fields(self) -> set[str]:
        """Return the placeholder names referenced by the template."""
        return {name for _, name, _, _ in Formatter().parse(self._template) if name}


def _current_user() -> str:
    try:
        return getpass.getuser()
    except (KeyError, OSError):  # pragma: no cover - environment dependent
        return "user"


def _abbreviate_home(path: Path) -> str:
    try:
        relative = path.relative_to(Path.home())
    except ValueError:
        return str(path)
    return "~" if relative == Path() else f"~/{relative}"
