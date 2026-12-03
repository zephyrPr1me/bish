"""Execution of external programs, bash scripts, and discovered scripts."""

from __future__ import annotations

from bish.modules.base import BaseShellModule, ExecutionContext
from bish.utils.discovery import ScriptLocator, is_path_like

__all__ = ["ExternalCommandModule"]


class ExternalCommandModule(BaseShellModule):
    """Fallback module that runs everything not claimed by a built-in."""

    name = "__external__"
    description = "Run an external program or script."
    auto_register = False

    def run(self, argv: tuple[str, ...], ctx: ExecutionContext) -> int:  # noqa: PLR0911
        if not argv:
            return 0

        locator = ScriptLocator(
            directories=ctx.state.settings.shell.script_paths,
            default_shell=ctx.state.settings.shell.default_shell,
        )

        try:
            command = self._build_command(argv, ctx, locator)
        except FileNotFoundError:
            print(f"bish: command not found: {argv[0]}", file=ctx.stderr)
            return 127
        except PermissionError as exc:
            print(f"bish: {exc}", file=ctx.stderr)
            return 126
        except OSError as exc:
            print(f"bish: {argv[0]}: {exc}", file=ctx.stderr)
            return 126

        try:
            import subprocess  # noqa: PLC0415 - only needed for external commands

            completed = subprocess.run(
                command,
                cwd=ctx.cwd,
                env=ctx.env,
                stdin=ctx.stdin,
                stdout=ctx.stdout,
                stderr=ctx.stderr,
                text=True,
                check=False,
            )
        except FileNotFoundError:
            print(f"bish: command not found: {command[0]}", file=ctx.stderr)
            return 127
        except PermissionError as exc:
            print(f"bish: {exc}", file=ctx.stderr)
            return 126
        except KeyboardInterrupt:
            return 130

        if completed.returncode < 0:
            return 128 - completed.returncode
        return completed.returncode

    @staticmethod
    def _build_command(
        argv: tuple[str, ...],
        ctx: ExecutionContext,
        locator: ScriptLocator,
    ) -> list[str]:
        token, args = argv[0], argv[1:]

        if is_path_like(token):
            path = ctx.state.resolve(token)
            if not path.is_file():
                raise FileNotFoundError(token)
            return locator.build_argv(path, args)

        discovered = locator.find(token)
        if discovered is not None:
            return locator.build_argv(discovered, args)

        import shutil  # noqa: PLC0415 - only needed for PATH lookup

        resolved = shutil.which(token, path=ctx.env.get("PATH"))
        if resolved is not None:
            return [resolved, *args]

        raise FileNotFoundError(token)
