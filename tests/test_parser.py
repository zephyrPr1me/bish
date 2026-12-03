"""Tests for the tokenizer and pipeline parser."""

from __future__ import annotations

import pytest

from bish.core.parser import ParseError, parse, tokenize


def test_tokenize_simple() -> None:
    assert tokenize("ls -la /tmp") == ["ls", "-la", "/tmp"]


def test_tokenize_pipe() -> None:
    assert tokenize("cat file | grep x | wc -l") == [
        "cat",
        "file",
        "|",
        "grep",
        "x",
        "|",
        "wc",
        "-l",
    ]


def test_tokenize_quotes_preserve_spaces() -> None:
    assert tokenize('echo "hello world"') == ["echo", "hello world"]
    assert tokenize("echo 'a b'") == ["echo", "a b"]


def test_quoted_pipe_is_not_a_separator() -> None:
    assert tokenize('echo "a|b"') == ["echo", "a|b"]
    assert tokenize("echo 'x|y'") == ["echo", "x|y"]


def test_escapes() -> None:
    assert tokenize(r"echo hello\ world") == ["echo", "hello world"]
    assert tokenize(r'echo "a\"b"') == ["echo", 'a"b']


def test_comment_ignored() -> None:
    assert tokenize("echo hi # this is a comment") == ["echo", "hi"]
    assert tokenize("# whole line") == []


def test_empty_quote_is_a_token() -> None:
    assert tokenize('echo ""') == ["echo", ""]


def test_unterminated_quote_raises() -> None:
    with pytest.raises(ParseError):
        tokenize('echo "oops')


def test_parse_single_command() -> None:
    pipeline = parse("echo hello")
    assert pipeline.commands == (("echo", "hello"),)


def test_parse_multiple_commands() -> None:
    pipeline = parse("cat a | grep b | wc -l")
    assert pipeline.commands == (("cat", "a"), ("grep", "b"), ("wc", "-l"))


def test_parse_blank_is_empty() -> None:
    assert not parse("   ")
    assert not parse("# comment")


@pytest.mark.parametrize("line", ["| echo", "echo |", "echo || wc"])
def test_parse_invalid_pipelines(line: str) -> None:
    with pytest.raises(ParseError):
        parse(line)
