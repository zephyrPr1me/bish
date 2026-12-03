"""Tests for user-defined alias storage and expansion."""

from __future__ import annotations

import pytest

from bish.aliasing import AliasError, AliasTable


def test_set_get_and_remove() -> None:
    table = AliasTable()
    table.set("ll", "ls -l")
    assert table.get("ll") == "ls -l"
    assert "ll" in table
    assert table.items() == [("ll", "ls -l")]
    assert table.remove("ll") is True
    assert table.remove("ll") is False
    assert len(table) == 0


def test_invalid_names_and_values() -> None:
    table = AliasTable()
    with pytest.raises(AliasError):
        table.set("", "ls")
    with pytest.raises(AliasError):
        table.set("a b", "ls")
    with pytest.raises(AliasError):
        table.set("a|b", "ls")
    with pytest.raises(AliasError):
        table.set("ll", "   ")
    with pytest.raises(AliasError):
        table.set("ll", "echo 'unterminated")


def test_initial_mapping() -> None:
    table = AliasTable({"ll": "ls -l", "la": "ls -la"})
    assert table.get("la") == "ls -la"


def test_expand_only_at_command_start() -> None:
    table = AliasTable({"ll": "ls -l"})
    assert table.expand(["ll", "/tmp"]) == ["ls", "-l", "/tmp"]
    # The second occurrence is an argument, not a command.
    assert table.expand(["echo", "ll"]) == ["echo", "ll"]


def test_expand_after_pipe() -> None:
    table = AliasTable({"up": "tr a-z A-Z"})
    assert table.expand(["echo", "hi", "|", "up"]) == [
        "echo",
        "hi",
        "|",
        "tr",
        "a-z",
        "A-Z",
    ]


def test_expand_recursively() -> None:
    table = AliasTable({"l": "ls", "ll": "l -l"})
    assert table.expand(["ll", "/tmp"]) == ["ls", "-l", "/tmp"]


def test_expand_cycle_terminates() -> None:
    table = AliasTable({"a": "b", "b": "a"})
    assert table.expand(["a"]) == ["a"]


def test_expand_quoted_value() -> None:
    table = AliasTable({"greet": 'echo "hello world"'})
    assert table.expand(["greet"]) == ["echo", "hello world"]


def test_expand_empty_tokens() -> None:
    assert AliasTable().expand([]) == []
