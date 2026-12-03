"""Tokenisation and parsing of a command line into pipelines.

The grammar implemented here is deliberately small but strict::

    pipeline := command ( "|" command )*
    command  := token+

Tokens honour single quotes, double quotes and backslash escapes. A ``|``
only acts as a separator when it is unquoted. Lines beginning with ``#``
(outside of a token) are treated as comments.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Final

__all__ = ["ParseError", "Pipeline", "parse", "parse_tokens", "tokenize"]

_PIPE: Final = "|"
_DQUOTE_ESCAPABLE: Final = frozenset('"\\$`')


class ParseError(ValueError):
    """Raised when a command line cannot be parsed."""


@dataclass(frozen=True, slots=True)
class Pipeline:
    """A sequence of commands connected by pipes."""

    commands: tuple[tuple[str, ...], ...]

    def __bool__(self) -> bool:
        return bool(self.commands)


def tokenize(line: str) -> list[str]:  # noqa: PLR0912, PLR0915 - explicit scanner
    """Split *line* into tokens, keeping unquoted ``|`` as its own token.

    >>> tokenize('ls -l | grep "a b"')
    ['ls', '-l', '|', 'grep', 'a b']
    """
    tokens: list[str] = []
    buffer: list[str] = []
    quote: str | None = None
    has_token = False

    index = 0
    length = len(line)
    while index < length:
        char = line[index]

        if quote is not None:
            if quote == "'":
                if char == "'":
                    quote = None
                else:
                    buffer.append(char)
            elif quote == '"':
                if char == '"':
                    quote = None
                elif char == "\\" and index + 1 < length and line[index + 1] in _DQUOTE_ESCAPABLE:
                    index += 1
                    buffer.append(line[index])
                else:
                    buffer.append(char)
            index += 1
            continue

        if char in "'\"":
            quote = char
            has_token = True
        elif char == "\\" and index + 1 < length:
            index += 1
            buffer.append(line[index])
            has_token = True
        elif char.isspace():
            if has_token:
                tokens.append("".join(buffer))
                buffer.clear()
                has_token = False
        elif char == _PIPE:
            if has_token:
                tokens.append("".join(buffer))
                buffer.clear()
                has_token = False
            tokens.append(_PIPE)
        elif char == "#" and not has_token:
            # A comment starts a new token; ignore the rest of the line.
            break
        else:
            buffer.append(char)
            has_token = True

        index += 1

    if quote is not None:
        raise ParseError(f"unterminated {quote} quote")

    if has_token:
        tokens.append("".join(buffer))

    return tokens


def parse(line: str) -> Pipeline:
    """Parse *line* into a :class:`Pipeline`, raising :class:`ParseError`."""
    return parse_tokens(tokenize(line))


def parse_tokens(tokens: Sequence[str]) -> Pipeline:
    """Build a :class:`Pipeline` from an already-tokenized command line."""
    if not tokens:
        return Pipeline(())

    commands: list[tuple[str, ...]] = []
    current: list[str] = []

    for token in tokens:
        if token == _PIPE:
            if not current:
                raise ParseError("syntax error near unexpected token '|'")
            commands.append(tuple(current))
            current = []
        else:
            current.append(token)

    if not current:
        raise ParseError("syntax error: pipeline cannot end with '|'")

    commands.append(tuple(current))
    return Pipeline(tuple(commands))
