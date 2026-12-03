"""Shared test helpers."""

from __future__ import annotations

import tempfile
from dataclasses import dataclass
from pathlib import Path

from bish.config.settings import Settings
from bish.core.executor import Executor
from bish.core.parser import parse
from bish.core.state import ShellState


@dataclass(slots=True)
class Result:
    status: int
    stdout: str
    stderr: str


def run_line(
    line: str,
    *,
    settings: Settings | None = None,
    cwd: Path | None = None,
    env: dict[str, str] | None = None,
    stdin_text: str = "",
) -> Result:
    """Execute *line* with real OS file descriptors and captured output."""
    settings = settings or Settings()
    state = ShellState(settings=settings, cwd=cwd or Path.cwd())
    if env:
        state.env.update(env)

    executor = Executor()
    with (
        tempfile.TemporaryFile("w+") as fin,
        tempfile.TemporaryFile("w+") as fout,
        tempfile.TemporaryFile("w+") as ferr,
    ):
        fin.write(stdin_text)
        fin.seek(0)
        status = executor.execute(parse(line), state, fin, fout, ferr)
        fout.seek(0)
        ferr.seek(0)
        return Result(status, fout.read(), ferr.read())
