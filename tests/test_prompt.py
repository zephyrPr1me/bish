"""Tests for prompt rendering."""

from __future__ import annotations

from pathlib import Path

from bish.config.prompt import PromptRenderer


def test_render_known_fields() -> None:
    renderer = PromptRenderer("{user}@{host}:{cwd_base} {status}$ ")
    rendered = renderer.render(Path("/tmp/project"), status=7)
    assert rendered.endswith("project 7$ ")
    assert "@" in rendered


def test_cwd_abbreviates_home() -> None:
    renderer = PromptRenderer("{cwd}")
    assert renderer.render(Path.home()) == "~"


def test_unknown_placeholder_is_preserved() -> None:
    renderer = PromptRenderer("{unknown}> ")
    assert renderer.render(Path("/tmp")) == "{unknown}> "


def test_fields() -> None:
    renderer = PromptRenderer("{user}:{cwd}:{status}")
    assert renderer.fields() == {"user", "cwd", "status"}


def test_malformed_template_falls_back() -> None:
    renderer = PromptRenderer("bad } { template")
    assert renderer.render(Path("/tmp")) == "bad } { template"
