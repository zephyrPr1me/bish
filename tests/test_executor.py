"""Tests for built-in modules and the execution engine."""

from __future__ import annotations

from pathlib import Path

from bish.config.settings import Settings, ShellSettings
from tests.support import run_line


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


def test_cd_and_pwd(tmp_path: Path) -> None:
    result = run_line("pwd", cwd=tmp_path)
    assert result.stdout.strip() == str(tmp_path)


def test_cd_changes_directory(tmp_path: Path) -> None:
    from tests.support import run_line as run  # noqa: F401  (keep import explicit)

    import io

    from bish.core.executor import Executor
    from bish.core.parser import parse
    from bish.core.state import ShellState

    state = ShellState(settings=Settings(), cwd=tmp_path)
    stdout, stderr = io.StringIO(), io.StringIO()
    executor = Executor()
    status = executor.execute(parse(f"cd {tmp_path}"), state, io.StringIO(), stdout, stderr)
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
    result = run_line("export BISH_TEST=1 | env")
    assert "BISH_TEST=1" in result.stdout


def test_bash_script_discovery(tmp_path: Path) -> None:
    scripts = tmp_path / "scripts"
    scripts.mkdir()
    script = scripts / "greet.sh"
    script.write_text("#!/usr/bin/env bash\necho \"hello $1\"\n", encoding="utf-8")

    settings = Settings(
        shell=ShellSettings(script_paths=(scripts,), default_shell="bash")
    )
    result = run_line("greet world", settings=settings)
    assert result.status == 0
    assert result.stdout == "hello world\n"


def test_explicit_script_path(tmp_path: Path) -> None:
    script = tmp_path / "echo.sh"
    script.write_text("echo from-script\n", encoding="utf-8")
    result = run_line(f"bash {script}")
    assert result.stdout == "from-script\n"
