"""Utility helpers: path handling and script discovery.

Names are re-exported lazily (PEP 562) to keep ``import bish.utils.paths``
from loading the discovery machinery.
"""

from __future__ import annotations

import importlib
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from bish.utils.discovery import ScriptLocator, is_path_like
    from bish.utils.paths import (
        abbreviate_home,
        ensure_directory,
        is_executable,
        resolve_against,
    )

__all__ = [
    "ScriptLocator",
    "abbreviate_home",
    "ensure_directory",
    "is_executable",
    "is_path_like",
    "resolve_against",
]

_LAZY: dict[str, tuple[str, str]] = {
    "ScriptLocator": ("bish.utils.discovery", "ScriptLocator"),
    "abbreviate_home": ("bish.utils.paths", "abbreviate_home"),
    "ensure_directory": ("bish.utils.paths", "ensure_directory"),
    "is_executable": ("bish.utils.paths", "is_executable"),
    "is_path_like": ("bish.utils.discovery", "is_path_like"),
    "resolve_against": ("bish.utils.paths", "resolve_against"),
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
