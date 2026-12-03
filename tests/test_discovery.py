"""Tests for script discovery and invocation planning."""

from __future__ import annotations

from pathlib import Path

import pytest

from bish.utils.discovery import ScriptLocator, is_path_like


def test_is_path_like() -> None:
    assert is_path_like("./run.sh")
    assert is_path_like("bin/tool")
    assert is_path_like("~/tool")
    assert not is_path_like("ls")


def test_find_direct_and_with_suffix(tmp_path: Path) -> None:
    direct = tmp_path / "deploy"
    direct.write_text("#!/bin/sh\necho hi\n", encoding="utf-8")
    with_suffix = tmp_path / "report.sh"
    with_suffix.write_text("echo hi\n", encoding="utf-8")

    locator = ScriptLocator(directories=(tmp_path,))
    assert locator.find("deploy") == direct
    assert locator.find("report") == with_suffix


def test_build_argv_for_bash_script(tmp_path: Path) -> None:
    script = tmp_path / "task.sh"
    script.write_text("echo hi\n", encoding="utf-8")
    locator = ScriptLocator(default_shell="bash")
    assert locator.build_argv(script, ("a",)) == ["bash", str(script), "a"]


def test_build_argv_for_non_executable_shebang(tmp_path: Path) -> None:
    script = tmp_path / "task"
    script.write_text("#!/usr/bin/env python3\nprint('hi')\n", encoding="utf-8")
    script.chmod(0o644)
    locator = ScriptLocator()
    argv = locator.build_argv(script, ())
    assert argv[0].endswith("python3")
    assert argv[-1] == str(script)


def test_build_argv_for_executable_shebang(tmp_path: Path) -> None:
    script = tmp_path / "task"
    script.write_text("#!/bin/sh\necho hi\n", encoding="utf-8")
    script.chmod(0o755)
    locator = ScriptLocator()
    assert locator.build_argv(script, ("x",)) == [str(script), "x"]


def test_build_argv_permission_denied(tmp_path: Path) -> None:
    script = tmp_path / "plain"
    script.write_text("not executable\n", encoding="utf-8")
    script.chmod(0o644)
    with pytest.raises(PermissionError):
        ScriptLocator().build_argv(script, ())
