"""Core engine: parsing, execution, and the interactive event loop.

Names are re-exported lazily (PEP 562) so that importing a single submodule,
such as :mod:`bish.core.parser`, does not pull in the whole engine.
"""

from __future__ import annotations

import importlib
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from bish.aliasing import AliasError, AliasTable
    from bish.core.executor import Executor
    from bish.core.parser import ParseError, Pipeline, parse, parse_tokens, tokenize
    from bish.core.shell import Shell
    from bish.core.state import ShellState

__all__ = [
    "AliasError",
    "AliasTable",
    "Executor",
    "ParseError",
    "Pipeline",
    "Shell",
    "ShellState",
    "parse",
    "parse_tokens",
    "tokenize",
]

_LAZY: dict[str, tuple[str, str]] = {
    "AliasError": ("bish.aliasing", "AliasError"),
    "AliasTable": ("bish.aliasing", "AliasTable"),
    "Executor": ("bish.core.executor", "Executor"),
    "ParseError": ("bish.core.parser", "ParseError"),
    "Pipeline": ("bish.core.parser", "Pipeline"),
    "Shell": ("bish.core.shell", "Shell"),
    "ShellState": ("bish.core.state", "ShellState"),
    "parse": ("bish.core.parser", "parse"),
    "parse_tokens": ("bish.core.parser", "parse_tokens"),
    "tokenize": ("bish.core.parser", "tokenize"),
}


def __getattr__(name: str) -> object:
    try:
        module_name, attribute = _LAZY[name]
    except KeyError:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}") from None

    value = getattr(importlib.import_module(module_name), attribute)
    globals()[name] = value
    return value


def __dir__() -> list[str]:
    return sorted(__all__)
