"""Regression tests ensuring imports stay lazy."""

from __future__ import annotations

import subprocess
import sys

import pytest


@pytest.mark.parametrize(
    ("statement", "forbidden"),
    [
        ("import bish.cli", ["bish.core.shell", "bish.config.settings", "subprocess"]),
        ("import bish.core.parser", ["bish.core.shell", "bish.modules", "subprocess"]),
        ("import bish.aliasing", ["shlex", "re"]),
        ("import bish.config.prompt", ["bish.core", "getpass", "socket"]),
        ("import bish.utils.paths", ["bish.utils.discovery", "shutil"]),
    ],
)
def test_lazy_imports_do_not_load_optional_dependencies(
    statement: str, forbidden: list[str]
) -> None:
    script = (
        f"import sys; {statement}; "
        f"loaded = [name for name in {forbidden!r} if name in sys.modules]; "
        "assert not loaded, f'unexpected eager imports: {loaded}'"
    )
    result = subprocess.run(
        [sys.executable, "-c", script],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
