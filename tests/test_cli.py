"""End-to-end tests through the command-line interface."""

from __future__ import annotations

import subprocess
import sys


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
