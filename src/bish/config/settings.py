"""Load and validate ``config.toml`` using the standard-library ``tomllib``."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

__all__ = [
    "ConfigError",
    "Settings",
    "ShellSettings",
    "default_config_path",
    "find_config",
    "render_default_toml",
]

_DEFAULT_PROMPT = "{user}@{host}:{cwd}$ "
_DEFAULT_SCRIPT_DIRS: tuple[str, ...] = ("scripts", "~/.config/bish/scripts")


class ConfigError(RuntimeError):
    """Raised when a configuration file is missing or malformed."""


def default_config_path() -> Path:
    """Return the per-user configuration path following the XDG spec."""
    xdg = os.environ.get("XDG_CONFIG_HOME")
    base = Path(xdg) if xdg else Path.home() / ".config"
    return base / "bish" / "config.toml"


def find_config(explicit: Path | None = None) -> Path | None:
    """Locate a configuration file.

    Order: an explicit path, ``./config.toml``, then the XDG user config.
    Returns ``None`` when no file exists.
    """
    if explicit is not None:
        return explicit.expanduser()
    cwd_config = Path.cwd() / "config.toml"
    if cwd_config.is_file():
        return cwd_config
    user_config = default_config_path()
    if user_config.is_file():
        return user_config
    return None


@dataclass(frozen=True, slots=True)
class ShellSettings:
    """Validated ``[shell]`` table."""

    prompt: str = _DEFAULT_PROMPT
    script_paths: tuple[Path, ...] = ()
    default_shell: str = "bash"
    history_file: Path = field(default_factory=lambda: Path.home() / ".bish_history")
    history_size: int = 1000

    @classmethod
    def from_table(cls, table: dict[str, Any], base_dir: Path) -> ShellSettings:
        prompt = _expect_str(table, "prompt", _DEFAULT_PROMPT)
        default_shell = _expect_str(table, "default_shell", "bash")

        raw_paths = table.get("script_paths", list(_DEFAULT_SCRIPT_DIRS))
        if not isinstance(raw_paths, list) or not all(isinstance(p, str) for p in raw_paths):
            raise ConfigError("[shell].script_paths must be an array of strings")
        script_paths = tuple(_resolve_path(Path(p), base_dir) for p in raw_paths)

        raw_history = table.get("history_file", "~/.bish_history")
        if not isinstance(raw_history, str):
            raise ConfigError("[shell].history_file must be a string")
        history_file = _resolve_path(Path(raw_history), base_dir)

        history_size = table.get("history_size", 1000)
        if not isinstance(history_size, int) or history_size < 0:
            raise ConfigError("[shell].history_size must be a non-negative integer")

        return cls(
            prompt=prompt,
            script_paths=script_paths,
            default_shell=default_shell,
            history_file=history_file,
            history_size=history_size,
        )


@dataclass(frozen=True, slots=True)
class Settings:
    """Top-level application settings."""

    shell: ShellSettings = field(default_factory=ShellSettings)
    aliases: dict[str, str] = field(default_factory=dict)
    config_path: Path | None = None

    @classmethod
    def load(cls, path: Path | None = None) -> Settings:
        """Load settings from *path*, or discover one if ``None``.

        A missing explicit file raises :class:`ConfigError`; a missing
        discoverable file simply yields defaults.
        """
        resolved = find_config(path)
        if resolved is None:
            return cls()

        if not resolved.is_file():
            raise ConfigError(f"configuration file not found: {resolved}")

        import tomllib  # noqa: PLC0415 - only needed when loading a config file

        try:
            raw = tomllib.loads(resolved.read_text(encoding="utf-8"))
        except tomllib.TOMLDecodeError as exc:
            raise ConfigError(f"invalid TOML in {resolved}: {exc}") from exc
        except OSError as exc:
            raise ConfigError(f"cannot read {resolved}: {exc}") from exc

        shell_table = raw.get("shell", {})
        if not isinstance(shell_table, dict):
            raise ConfigError("[shell] must be a table")

        aliases_table = raw.get("aliases", {})
        if not isinstance(aliases_table, dict):
            raise ConfigError("[aliases] must be a table")
        for name, value in aliases_table.items():
            if not isinstance(value, str):
                raise ConfigError(f"[aliases].{name} must be a string")
        if aliases_table:
            from bish.aliasing import AliasError, AliasTable  # noqa: PLC0415

            try:
                AliasTable(aliases_table)
            except AliasError as exc:
                raise ConfigError(str(exc)) from exc
        aliases = dict(aliases_table)

        shell = ShellSettings.from_table(shell_table, resolved.parent)
        return cls(shell=shell, aliases=aliases, config_path=resolved)


def _expect_str(table: dict[str, Any], key: str, default: str) -> str:
    value = table.get(key, default)
    if not isinstance(value, str):
        raise ConfigError(f"[shell].{key} must be a string")
    return value


def _resolve_path(path: Path, base_dir: Path) -> Path:
    expanded = path.expanduser()
    if not expanded.is_absolute():
        expanded = base_dir / expanded
    return expanded.resolve()


_DEFAULT_TOML = """\
# bish configuration
[shell]
# Available placeholders: {user} {host} {cwd} {cwd_base} {time} {date} {status}
prompt = "{user}@{host}:{cwd}$ "
default_shell = "bash"
script_paths = ["scripts", "~/.config/bish/scripts"]
history_file = "~/.bish_history"
history_size = 1000

# User-defined aliases. Values are command lines expanded before parsing.
[aliases]
# ll = "ls -l"
# la = "ls -la"
# gs = "git status"
"""


def render_default_toml() -> str:
    """Return a commented configuration template."""
    return _DEFAULT_TOML
