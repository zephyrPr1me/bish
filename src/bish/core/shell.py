"""The interactive read-eval-execute loop."""

from __future__ import annotations

import sys
from collections.abc import Callable
from pathlib import Path
from types import ModuleType
from typing import TextIO

from bish.aliasing import AliasError, AliasTable
from bish.config.prompt import PromptRenderer
from bish.config.settings import Settings
from bish.core.executor import Executor
from bish.core.parser import ParseError, parse_tokens, tokenize
from bish.core.state import ShellState
from bish.modules.base import ShellExit

__all__ = ["Shell"]


class Shell:
    """A configurable, module-driven shell instance."""

    def __init__(
        self,
        settings: Settings,
        *,
        stdin: TextIO | None = None,
        stdout: TextIO | None = None,
        stderr: TextIO | None = None,
        input_func: Callable[[str], str] | None = None,
        executor: Executor | None = None,
    ) -> None:
        self.settings = settings
        self._stdin = stdin if stdin is not None else sys.stdin
        self._stdout = stdout if stdout is not None else sys.stdout
        self._stderr = stderr if stderr is not None else sys.stderr
        self._input = input_func if input_func is not None else input

        self.state = ShellState(
            settings=settings,
            cwd=Path.cwd(),
            aliases=AliasTable(settings.aliases),
        )
        self.executor = executor if executor is not None else Executor()
        self.prompt = PromptRenderer(settings.shell.prompt)
        self._should_exit = False

    # -- public API -----------------------------------------------------
    def execute_line(self, line: str) -> int:
        """Parse and execute one line, returning its exit status."""
        try:
            tokens = self.state.aliases.expand(tokenize(line))
            pipeline = parse_tokens(tokens)
        except (ParseError, AliasError) as exc:
            print(f"bish: {exc}", file=self._stderr)
            self.state.last_status = 2
            return 2

        if not pipeline:
            return self.state.last_status

        try:
            status = self.executor.execute(
                pipeline,
                self.state,
                self._stdin,
                self._stdout,
                self._stderr,
            )
        except ShellExit as exc:
            self._should_exit = True
            status = exc.code
        except KeyboardInterrupt:
            print("^C", file=self._stdout)
            status = 130

        self.state.last_status = status
        return status

    def run(self) -> int:
        """Run the interactive loop until EOF or ``exit``."""
        readline = self._setup_readline()
        try:
            while not self._should_exit:
                current_prompt = self.prompt.render(self.state.cwd, self.state.last_status)
                try:
                    line = self._input(current_prompt)
                except EOFError:
                    print(file=self._stdout)
                    break
                except KeyboardInterrupt:
                    print("^C", file=self._stdout)
                    self.state.last_status = 130
                    continue

                if line.strip():
                    self.execute_line(line)
        finally:
            self._save_history(readline)
        return self.state.last_status

    # -- readline integration -------------------------------------------
    def _setup_readline(self) -> ModuleType | None:
        try:
            import readline  # noqa: PLC0415 - optional platform module
        except ImportError:  # pragma: no cover - non-GNU platforms
            return None

        if not _is_tty(self._stdin):
            return readline

        history_file = self.settings.shell.history_file
        try:
            readline.set_history_length(self.settings.shell.history_size)
            readline.read_history_file(history_file)
        except FileNotFoundError, OSError:
            pass
        return readline

    def _save_history(self, readline: ModuleType | None) -> None:
        if readline is None or not _is_tty(self._stdin):
            return
        history_file = self.settings.shell.history_file
        try:
            history_file.parent.mkdir(parents=True, exist_ok=True)
            readline.write_history_file(history_file)
        except OSError:
            pass


def _is_tty(stream: TextIO) -> bool:
    try:
        return bool(stream.isatty())
    except AttributeError, ValueError:
        return False
