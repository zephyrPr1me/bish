"""Tests for built-in modules and the execution engine."""

from __future__ import annotations

import tempfile
from pathlib import Path

from bish.aliasing import AliasTable
from bish.config.settings import Settings, ShellSettings
from bish.core.executor import Executor
from bish.core.parser import parse
from bish.core.state import ShellState
from tests.support import run_line


def _execute_in_state(state: ShellState, line: str) -> tuple[int, str, str]:
    with (
        tempfile.TemporaryFile("w+") as fin,
        tempfile.TemporaryFile("w+") as fout,
        tempfile.TemporaryFile("w+") as ferr,
    ):
        status = Executor().execute(parse(line), state, fin, fout, ferr)
        fout.seek(0)
        ferr.seek(0)
        return status, fout.read(), ferr.read()


def test_external_command() -> None:
    result = run_line("printf 'hello\\n'")
    assert result.status == 0
    assert result.stdout == "hello\n"


def test_unknown_command() -> None:
    result = run_line("definitely-not-a-real-command-xyz")
    assert result.status == 127
    assert "command not found" in result.stderr


def test_builtin_pipe_external() -> None:
    result = run_line("echo hello | tr a-z A-Z")
    assert result.status == 0
    assert result.stdout == "HELLO\n"


def test_external_pipe_external() -> None:
    result = run_line("printf 'b\\na\\nc\\n' | sort | head -n 1")
    assert result.status == 0
    assert result.stdout == "a\n"


def test_pipeline_status_is_last_command() -> None:
    result = run_line("echo hi | grep nomatch")
    assert result.status == 1


def test_quoted_arguments() -> None:
    result = run_line("printf '%s\\n' 'hello world'")
    assert result.stdout == "hello world\n"


def test_pwd(tmp_path: Path) -> None:
    result = run_line("pwd", cwd=tmp_path)
    assert result.stdout.strip() == str(tmp_path)


def test_cd_changes_directory(tmp_path: Path) -> None:
    state = ShellState(settings=Settings(), cwd=tmp_path)
    status, _, stderr = _execute_in_state(state, f"cd {tmp_path}")
    assert status == 0, stderr
    assert state.cwd == tmp_path.resolve()


def test_cd_previous_directory(tmp_path: Path) -> None:
    state = ShellState(settings=Settings(), cwd=tmp_path)
    _execute_in_state(state, f"cd {tmp_path.parent}")
    status, _, _ = _execute_in_state(state, "cd -")
    assert status == 0
    assert state.cwd == tmp_path.resolve()


def test_cd_missing_directory() -> None:
    result = run_line("cd /definitely/not/here")
    assert result.status == 1
    assert "not a directory" in result.stderr


def test_echo_without_newline() -> None:
    result = run_line("echo -n hi")
    assert result.stdout == "hi"


def test_export_sets_variable() -> None:
    state = ShellState(settings=Settings())
    _execute_in_state(state, "export BISH_TEST=1")
    _, stdout, _ = _execute_in_state(state, "env")
    assert "BISH_TEST=1" in stdout


def test_alias_builtin_sets_and_lists() -> None:
    state = ShellState(settings=Settings())
    status, _, _ = _execute_in_state(state, "alias ll=echo hello")
    assert status == 0
    assert state.aliases.get("ll") == "echo hello"

    _, stdout, _ = _execute_in_state(state, "alias")
    assert "alias ll='echo hello'" in stdout


def test_alias_builtin_queries_and_reports_missing() -> None:
    state = ShellState(settings=Settings())
    _execute_in_state(state, "alias ll=echo hello")

    _, stdout, _ = _execute_in_state(state, "alias ll")
    assert stdout.strip() == "alias ll='echo hello'"

    status, _, stderr = _execute_in_state(state, "alias missing")
    assert status == 1
    assert "no such alias" in stderr


def test_unalias_builtin() -> None:
    state = ShellState(settings=Settings())
    _execute_in_state(state, "alias ll=echo hello")
    assert _execute_in_state(state, "unalias ll")[0] == 0
    assert state.aliases.get("ll") is None

    status, _, stderr = _execute_in_state(state, "unalias ll")
    assert status == 1
    assert "no such alias" in stderr


def test_unalias_all() -> None:
    state = ShellState(settings=Settings(), aliases=AliasTable({"a": "echo a", "b": "echo b"}))
    assert _execute_in_state(state, "unalias -a")[0] == 0
    assert len(state.aliases) == 0


def test_bash_script_discovery(tmp_path: Path) -> None:
    scripts = tmp_path / "scripts"
    scripts.mkdir()
    script = scripts / "greet.sh"
    script.write_text('#!/usr/bin/env bash\necho "hello $1"\n', encoding="utf-8")

    settings = Settings(shell=ShellSettings(script_paths=(scripts,), default_shell="bash"))
    result = run_line("greet world", settings=settings)
    assert result.status == 0
    assert result.stdout == "hello world\n"


def test_explicit_script_path(tmp_path: Path) -> None:
    script = tmp_path / "echo.sh"
    script.write_text("echo from-script\n", encoding="utf-8")
    result = run_line(f"bash {script}")
    assert result.stdout == "from-script\n"
