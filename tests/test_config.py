"""Tests for TOML configuration loading."""

from __future__ import annotations

from pathlib import Path

import pytest

from bish.config.settings import ConfigError, Settings, find_config


def test_defaults_when_no_config(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))
    settings = Settings.load()
    assert settings.config_path is None
    assert "{cwd}" in settings.shell.prompt
    assert settings.shell.default_shell == "bash"


def test_load_explicit_config(tmp_path: Path) -> None:
    config = tmp_path / "config.toml"
    config.write_text(
        """
        [shell]
        prompt = "> "
        default_shell = "sh"
        script_paths = ["bin", "~/extra"]
        history_file = "~/.h"
        history_size = 42

        [aliases]
        ll = "ls -l"
        gs = "git status"
        """,
        encoding="utf-8",
    )
    settings = Settings.load(config)
    assert settings.config_path == config
    assert settings.shell.prompt == "> "
    assert settings.shell.default_shell == "sh"
    assert settings.shell.script_paths[0] == (tmp_path / "bin").resolve()
    assert settings.shell.script_paths[1] == (Path.home() / "extra").resolve()
    assert settings.shell.history_size == 42
    assert settings.aliases == {"ll": "ls -l", "gs": "git status"}


def test_invalid_alias_in_config_raises(tmp_path: Path) -> None:
    config = tmp_path / "bad.toml"
    config.write_text('[aliases]\n"a b" = "ls"\n', encoding="utf-8")
    with pytest.raises(ConfigError):
        Settings.load(config)


def test_missing_explicit_config_raises(tmp_path: Path) -> None:
    with pytest.raises(ConfigError):
        Settings.load(tmp_path / "nope.toml")


def test_invalid_toml_raises(tmp_path: Path) -> None:
    config = tmp_path / "bad.toml"
    config.write_text("[shell\nbroken", encoding="utf-8")
    with pytest.raises(ConfigError):
        Settings.load(config)


def test_invalid_field_type_raises(tmp_path: Path) -> None:
    config = tmp_path / "bad.toml"
    config.write_text("[shell]\nprompt = 3\n", encoding="utf-8")
    with pytest.raises(ConfigError):
        Settings.load(config)


def test_find_config_prefers_cwd(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    config = tmp_path / "config.toml"
    config.write_text("[shell]\n", encoding="utf-8")
    assert find_config() == config
