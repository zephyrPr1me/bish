"""Execution engine: run pipelines by wiring stages together with OS pipes.

Each stage runs in its own thread. External programs get real file
descriptors, while built-ins receive text streams, so arbitrary mixtures of
``builtin | external | builtin`` work, and data streams instead of being
buffered in memory.
"""

from __future__ import annotations

import os
import sys
import threading
from typing import TextIO

from bish.core.parser import Pipeline
from bish.core.state import ShellState
from bish.modules import ModuleRegistry, default_registry
from bish.modules.base import BaseShellModule, ExecutionContext, ModuleError, ShellExit

__all__ = ["Executor"]


class Executor:
    """Resolve commands to modules and execute pipelines."""

    def __init__(self, registry: ModuleRegistry | None = None) -> None:
        self.registry = registry or default_registry()

    def execute(
        self,
        pipeline: Pipeline,
        state: ShellState,
        stdin: TextIO | None = None,
        stdout: TextIO | None = None,
        stderr: TextIO | None = None,
    ) -> int:
        stdin = stdin if stdin is not None else sys.stdin
        stdout = stdout if stdout is not None else sys.stdout
        stderr = stderr if stderr is not None else sys.stderr

        if not pipeline.commands:
            return 0
        if len(pipeline.commands) == 1:
            return self._run_single(pipeline.commands[0], state, stdin, stdout, stderr)
        return self._run_pipeline(pipeline.commands, state, stdin, stdout, stderr)

    # -- single command -------------------------------------------------
    def _run_single(
        self,
        argv: tuple[str, ...],
        state: ShellState,
        stdin: TextIO,
        stdout: TextIO,
        stderr: TextIO,
    ) -> int:
        module = self._resolve(argv)
        ctx = ExecutionContext(state=state, stdin=stdin, stdout=stdout, stderr=stderr)
        try:
            return module.run(argv, ctx)
        except ShellExit:
            raise
        except BrokenPipeError:
            return 0
        except KeyboardInterrupt:
            return 130
        except ModuleError as exc:
            print(f"bish: {exc}", file=stderr)
            return 1
        except OSError as exc:
            print(f"bish: {argv[0]}: {exc}", file=stderr)
            return 1

    # -- pipelines ------------------------------------------------------
    def _run_pipeline(
        self,
        commands: tuple[tuple[str, ...], ...],
        state: ShellState,
        stdin: TextIO,
        stdout: TextIO,
        stderr: TextIO,
    ) -> int:
        count = len(commands)
        pipes = [os.pipe() for _ in range(count - 1)]
        results = [0] * count
        exit_requests: dict[int, ShellExit] = {}

        threads = [
            threading.Thread(
                target=self._run_stage,
                args=(
                    index,
                    argv,
                    state,
                    pipes[index - 1][0] if index > 0 else None,
                    pipes[index][1] if index < count - 1 else None,
                    stdin,
                    stdout,
                    stderr,
                    results,
                    exit_requests,
                ),
                name=f"bish-stage-{index}",
                daemon=True,
            )
            for index, argv in enumerate(commands)
        ]

        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        for read_fd, write_fd in pipes:
            _close_quietly(read_fd)
            _close_quietly(write_fd)

        for index in sorted(exit_requests):
            raise exit_requests[index]

        return results[-1]

    def _run_stage(
        self,
        index: int,
        argv: tuple[str, ...],
        state: ShellState,
        read_fd: int | None,
        write_fd: int | None,
        stdin: TextIO,
        stdout: TextIO,
        stderr: TextIO,
        results: list[int],
        exit_requests: dict[int, ShellExit],
    ) -> None:
        in_stream = stdin
        out_stream = stdout
        opened: list[TextIO] = []

        try:
            if read_fd is not None:
                in_stream = os.fdopen(read_fd, "r", encoding="utf-8", errors="replace")
                opened.append(in_stream)
            if write_fd is not None:
                out_stream = os.fdopen(
                    write_fd, "w", encoding="utf-8", errors="replace", buffering=1
                )
                opened.append(out_stream)

            module = self._resolve(argv)
            ctx = ExecutionContext(
                state=state, stdin=in_stream, stdout=out_stream, stderr=stderr
            )
            results[index] = module.run(argv, ctx)
        except ShellExit as exc:
            results[index] = exc.code
            exit_requests[index] = exc
        except BrokenPipeError:
            results[index] = 0
        except KeyboardInterrupt:
            results[index] = 130
        except ModuleError as exc:
            results[index] = 1
            print(f"bish: {exc}", file=stderr)
        except OSError as exc:
            results[index] = 1
            print(f"bish: {argv[0]}: {exc}", file=stderr)
        except Exception as exc:  # noqa: BLE001 - never kill the shell
            results[index] = 1
            print(f"bish: {argv[0]}: {exc}", file=stderr)
        finally:
            for stream in opened:
                try:
                    stream.close()
                except OSError:
                    pass

    def _resolve(self, argv: tuple[str, ...]) -> BaseShellModule:
        module = self.registry.resolve(argv)
        if module is None:  # pragma: no cover - registry always has a fallback
            raise ModuleError(f"no module can handle: {argv[0] if argv else ''}")
        return module


def _close_quietly(fd: int) -> None:
    try:
        os.close(fd)
    except OSError:
        pass
