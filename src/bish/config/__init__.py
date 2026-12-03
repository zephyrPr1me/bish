"""TOML-backed configuration and prompt rendering.

Names are re-exported lazily (PEP 562) so importing one submodule does not
eagerly import the prompt machinery or the TOML parser.
"""

from __future__ import annotations

import importlib
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from bish.config.prompt import PromptRenderer
    from bish.config.settings import (
        ConfigError,
        Settings,
        ShellSettings,
        default_config_path,
        find_config,
        render_default_toml,
    )

__all__ = [
    "ConfigError",
    "PromptRenderer",
    "Settings",
    "ShellSettings",
    "default_config_path",
    "find_config",
    "render_default_toml",
]

_LAZY: dict[str, tuple[str, str]] = {
    "ConfigError": ("bish.config.settings", "ConfigError"),
    "PromptRenderer": ("bish.config.prompt", "PromptRenderer"),
    "Settings": ("bish.config.settings", "Settings"),
    "ShellSettings": ("bish.config.settings", "ShellSettings"),
    "default_config_path": ("bish.config.settings", "default_config_path"),
    "find_config": ("bish.config.settings", "find_config"),
    "render_default_toml": ("bish.config.settings", "render_default_toml"),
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
