"""Tests for the interactive shell loop."""

from __future__ import annotations

import io
from pathlib import Path

from bish.config.settings import Settings, ShellSettings
from bish.core.shell import Shell


def _shell(tmp_path: Path) -> tuple[Shell, io.StringIO, io.StringIO]:
    settings = Settings(shell=ShellSettings())
    stdout, stderr = io.StringIO(), io.StringIO()
    shell = Shell(settings, stdout=stdout, stderr=stderr, input_func=lambda _prompt: "")
    shell.state.cwd = tmp_path
    return shell, stdout, stderr


def test_execute_line_updates_status(tmp_path: Path) -> None:
    shell, _, _ = _shell(tmp_path)
    assert shell.execute_line("echo hi") == 0
    assert shell.state.last_status == 0


def test_execute_line_parse_error(tmp_path: Path) -> None:
    shell, _, stderr = _shell(tmp_path)
    assert shell.execute_line("echo |") == 2
    assert "syntax error" in stderr.getvalue()


def test_exit_module_stops_shell(tmp_path: Path) -> None:
    shell, _, _ = _shell(tmp_path)
    assert shell.execute_line("exit 5") == 5
    assert shell._should_exit is True


def test_run_loop_until_eof(tmp_path: Path) -> None:
    lines = iter(["echo one", "echo two"])

    def fake_input(_prompt: str) -> str:
        try:
            return next(lines)
        except StopIteration:
            raise EOFError from None

    settings = Settings(shell=ShellSettings())
    stdout, stderr = io.StringIO(), io.StringIO()
    shell = Shell(settings, stdout=stdout, stderr=stderr, input_func=fake_input)
    shell.run()
    assert shell.state.last_status == 0
    assert stderr.getvalue() == ""


def test_custom_prompt_rendering(tmp_path: Path) -> None:
    settings = Settings(shell=ShellSettings(prompt="[{cwd_base}]> "))
    prompts: list[str] = []

    def fake_input(prompt: str) -> str:
        prompts.append(prompt)
        raise EOFError

    shell = Shell(settings, stdout=io.StringIO(), input_func=fake_input)
    shell.state.cwd = tmp_path
    shell.run()
    assert prompts == [f"[{tmp_path.name}]> "]


def test_alias_defined_at_runtime(tmp_path: Path) -> None:
    shell, stdout, _ = _shell(tmp_path)
    assert shell.execute_line("alias hi=echo hello") == 0
    assert shell.execute_line("hi world") == 0
    assert stdout.getvalue() == "hello world\n"


def test_alias_loaded_from_settings(tmp_path: Path) -> None:
    settings = Settings(shell=ShellSettings(), aliases={"hi": "echo hello"})
    stdout = io.StringIO()
    shell = Shell(settings, stdout=stdout, input_func=lambda _prompt: "")
    shell.state.cwd = tmp_path
    shell.execute_line("hi there")
    assert stdout.getvalue() == "hello there\n"


def test_alias_expanded_after_pipe(tmp_path: Path) -> None:
    shell, _, _ = _shell(tmp_path)
    shell.execute_line("alias up=echo HELLO")
    shell.execute_line("echo ignored | up")
    assert shell.state.last_status == 0
