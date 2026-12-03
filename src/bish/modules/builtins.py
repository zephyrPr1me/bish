"""Built-in shell commands implemented as small, independent modules."""

from __future__ import annotations

from pathlib import Path

from bish.modules.base import BaseShellModule, ExecutionContext, ShellExit
from bish.utils.paths import abbreviate_home

__all__ = [
    "CdModule",
    "EchoModule",
    "ExitModule",
    "ExportModule",
    "HelpModule",
    "PwdModule",
]


class CdModule(BaseShellModule):
    name = "cd"
    description = "Change the current working directory."
    usage = "cd [directory | -]"

    def run(self, argv: tuple[str, ...], ctx: ExecutionContext) -> int:
        if len(argv) > 2:  # noqa: PLR2004 - cd takes one operand
            print("cd: too many arguments", file=ctx.stderr)
            return 1

        if len(argv) == 1:
            target = Path.home()
        elif argv[1] == "-":
            if ctx.state.previous_cwd is None:
                print("cd: OLDPWD not set", file=ctx.stderr)
                return 1
            target = ctx.state.previous_cwd
        else:
            target = Path(argv[1])

        try:
            ctx.state.change_directory(target)
        except NotADirectoryError:
            print(f"cd: not a directory: {abbreviate_home(target)}", file=ctx.stderr)
            return 1
        except OSError as exc:
            print(f"cd: {exc}", file=ctx.stderr)
            return 1
        return 0


class PwdModule(BaseShellModule):
    name = "pwd"
    description = "Print the current working directory."

    def run(self, argv: tuple[str, ...], ctx: ExecutionContext) -> int:
        print(ctx.cwd, file=ctx.stdout)
        return 0


class EchoModule(BaseShellModule):
    name = "echo"
    description = "Print its arguments separated by spaces."
    usage = "echo [-n] [text ...]"

    def run(self, argv: tuple[str, ...], ctx: ExecutionContext) -> int:
        args = list(argv[1:])
        newline = True
        if args and args[0] == "-n":
            newline = False
            args.pop(0)
        print(" ".join(args), end="\n" if newline else "", file=ctx.stdout)
        return 0


class ExportModule(BaseShellModule):
    name = "export"
    description = "Set an environment variable for child processes."
    usage = "export NAME=VALUE"

    def run(self, argv: tuple[str, ...], ctx: ExecutionContext) -> int:
        if len(argv) == 1:
            for key in sorted(ctx.env):
                print(f"{key}={ctx.env[key]}", file=ctx.stdout)
            return 0

        status = 0
        for assignment in argv[1:]:
            key, separator, value = assignment.partition("=")
            if not separator or not key.isidentifier():
                print(f"export: invalid assignment: {assignment}", file=ctx.stderr)
                status = 1
                continue
            ctx.env[key] = value
        return status


class ExitModule(BaseShellModule):
    name = "exit"
    aliases = ("logout",)
    description = "Exit the shell with an optional status code."
    usage = "exit [status]"

    def run(self, argv: tuple[str, ...], ctx: ExecutionContext) -> int:
        code = ctx.state.last_status
        if len(argv) > 1:
            try:
                code = int(argv[1])
            except ValueError:
                print(f"exit: numeric argument required: {argv[1]}", file=ctx.stderr)
                code = 2
        raise ShellExit(code)


class HelpModule(BaseShellModule):
    name = "help"
    aliases = ("?",)
    description = "Show available built-in modules."
    usage = "help [module]"

    def run(self, argv: tuple[str, ...], ctx: ExecutionContext) -> int:
        if len(argv) > 1:
            module = BaseShellModule.registered().get(argv[1])
            if module is None:
                print(f"help: no such module: {argv[1]}", file=ctx.stderr)
                return 1
            print(module.help_text(), file=ctx.stdout)
            return 0

        modules = _unique_modules()
        print("Built-in modules:", file=ctx.stdout)
        for module in modules:
            print(f"  {module.help_text()}", file=ctx.stdout)
        print(
            "\nExternal programs, bash scripts, and scripts found in the "
            "configured script_paths also work.",
            file=ctx.stdout,
        )
        return 0


def _unique_modules() -> list[BaseShellModule]:
    seen: dict[int, BaseShellModule] = {}
    for module in BaseShellModule.registered().values():
        seen[id(module)] = module
    return sorted(seen.values(), key=lambda module: module.name)
