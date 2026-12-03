"""End-to-end tests through the command-line interface."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path


def _run(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "bish", *args],
        capture_output=True,
        text=True,
        check=False,
    )


def test_version() -> None:
    result = _run("--version")
    assert result.returncode == 0
    assert "bish" in result.stdout


def test_command_execution() -> None:
    result = _run("-c", "echo cli | tr a-z A-Z")
    assert result.returncode == 0
    assert result.stdout == "CLI\n"


def test_exit_status_propagates() -> None:
    result = _run("-c", "exit 3")
    assert result.returncode == 3


def test_no_config_flag() -> None:
    result = _run("--no-config", "-c", "pwd")
    assert result.returncode == 0
    assert result.stdout.strip()


def test_alias_from_config(tmp_path: Path) -> None:
    config = tmp_path / "config.toml"
    config.write_text('[aliases]\nhi = "echo hello"\n', encoding="utf-8")
    result = _run("--config", str(config), "-c", "hi world")
    assert result.returncode == 0
    assert result.stdout == "hello world\n"
