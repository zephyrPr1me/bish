"""User-defined command aliases.

Aliases are expanded at the token level, before the pipeline is parsed, so
they work with built-ins, external programs, scripts, and pipelines alike.
Expansion is recursive with cycle detection.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping, Sequence

from bish.core.parser import tokenize

__all__ = ["AliasError", "AliasTable"]

_NAME_RE = re.compile(r"^[^\s|=]+$")


class AliasError(ValueError):
    """Raised when an alias definition is invalid."""


class AliasTable:
    """A mutable mapping of alias name to replacement command text."""

    def __init__(self, initial: Mapping[str, str] | Iterable[tuple[str, str]] | None = None) -> None:
        self._aliases: dict[str, str] = {}
        if initial is not None:
            items = initial.items() if isinstance(initial, Mapping) else initial
            for name, value in items:
                self.set(name, value)

    def __contains__(self, name: object) -> bool:
        return name in self._aliases

    def __len__(self) -> int:
        return len(self._aliases)

    def get(self, name: str) -> str | None:
        return self._aliases.get(name)

    def items(self) -> list[tuple[str, str]]:
        return sorted(self._aliases.items())

    def set(self, name: str, value: str) -> None:
        """Define (or redefine) an alias after validating both parts."""
        cleaned_name = name.strip()
        cleaned_value = value.strip()
        if not cleaned_name:
            raise AliasError("alias name cannot be empty")
        if not _NAME_RE.match(cleaned_name):
            raise AliasError(f"invalid alias name: {name!r}")
        if not cleaned_value:
            raise AliasError("alias value cannot be empty")
        # Ensure the replacement tokenizes; a malformed quote would only
        # surface later, at expansion time.
        try:
            tokenize(cleaned_value)
        except ValueError as exc:
            raise AliasError(f"invalid alias value for {cleaned_name!r}: {exc}") from exc
        self._aliases[cleaned_name] = cleaned_value

    def remove(self, name: str) -> bool:
        """Remove *name*; return whether it existed."""
        return self._aliases.pop(name, None) is not None

    def clear(self) -> None:
        self._aliases.clear()

    def expand(self, tokens: Sequence[str]) -> list[str]:
        """Expand aliases at the start of every pipeline command."""
        expanded: list[str] = []
        at_command_start = True

        for token in tokens:
            if token == "|":
                expanded.append(token)
                at_command_start = True
                continue

            if at_command_start:
                expanded.extend(self._resolve(token, frozenset()))
                at_command_start = False
            else:
                expanded.append(token)

        return expanded

    def _resolve(self, token: str, seen: frozenset[str]) -> list[str]:
        value = self._aliases.get(token)
        if value is None or token in seen:
            return [token]

        replacement = tokenize(value)
        if not replacement:
            return []

        head, *rest = replacement
        return [*self._resolve(head, seen | {token}), *rest]
