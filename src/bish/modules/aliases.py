"""Built-in commands for managing user-defined aliases."""

from __future__ import annotations

from bish.aliasing import AliasError
from bish.modules.base import BaseShellModule, ExecutionContext

__all__ = ["AliasModule", "UnaliasModule"]


class AliasModule(BaseShellModule):
    name = "alias"
    description = "Define or list user-defined command aliases."
    usage = "alias [name[=value]]"

    def run(self, argv: tuple[str, ...], ctx: ExecutionContext) -> int:
        table = ctx.state.aliases

        if len(argv) == 1:
            for name, value in table.items():
                print(f"alias {name}='{value}'", file=ctx.stdout)
            return 0

        # Query one or more aliases.
        if "=" not in " ".join(argv[1:]):
            status = 0
            for name in argv[1:]:
                value = table.get(name)
                if value is None:
                    print(f"alias: no such alias: {name}", file=ctx.stderr)
                    status = 1
                else:
                    print(f"alias {name}='{value}'", file=ctx.stdout)
            return status

        # Define a single alias. Join the remaining tokens so that
        # ``alias ll=ls -l`` works even without quotes.
        name, _, value = " ".join(argv[1:]).partition("=")
        try:
            table.set(name, value)
        except AliasError as exc:
            print(f"alias: {exc}", file=ctx.stderr)
            return 1
        return 0


class UnaliasModule(BaseShellModule):
    name = "unalias"
    description = "Remove user-defined aliases."
    usage = "unalias name ... | unalias -a"

    def run(self, argv: tuple[str, ...], ctx: ExecutionContext) -> int:
        if len(argv) == 1:
            print("unalias: usage: unalias name ... | unalias -a", file=ctx.stderr)
            return 2

        if len(argv) == 2 and argv[1] == "-a":  # noqa: PLR2004 - -a is the only flag
            ctx.state.aliases.clear()
            return 0

        status = 0
        for name in argv[1:]:
            if not ctx.state.aliases.remove(name):
                print(f"unalias: no such alias: {name}", file=ctx.stderr)
                status = 1
        return status
