"""Base classes for the inheritance-driven module (plugin) system.

Adding a feature is intentionally tiny: subclass :class:`BaseShellModule`,
give it a ``name``, implement :meth:`run`, and import the module once. The
subclass registers itself automatically via :meth:`__init_subclass__`.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import TYPE_CHECKING, ClassVar, TextIO

if TYPE_CHECKING:
    from pathlib import Path

    from bish.core.state import ShellState

__all__ = [
    "BaseShellModule",
    "ExecutionContext",
    "ModuleError",
    "ModuleRegistry",
    "ShellExit",
    "default_registry",
]


class ModuleError(RuntimeError):
    """A recoverable error raised while executing a module."""


class ShellExit(Exception):
    """Raised by modules that want to terminate the shell."""

    def __init__(self, code: int = 0) -> None:
        super().__init__(f"shell exit with status {code}")
        self.code = code


@dataclass(slots=True)
class ExecutionContext:
    """Everything a module needs in order to run one command."""

    state: ShellState
    stdin: TextIO
    stdout: TextIO
    stderr: TextIO

    @property
    def cwd(self) -> Path:
        return self.state.cwd

    @property
    def env(self) -> dict[str, str]:
        return self.state.env


class BaseShellModule(ABC):
    """Abstract base class for every built-in command and feature."""

    name: ClassVar[str] = ""
    aliases: ClassVar[tuple[str, ...]] = ()
    description: ClassVar[str] = ""
    usage: ClassVar[str] = ""
    auto_register: ClassVar[bool] = True

    _instances: ClassVar[dict[str, BaseShellModule]] = {}

    def __init_subclass__(cls, **kwargs: object) -> None:
        super().__init_subclass__(**kwargs)
        # Only concrete classes that declare their own ``name`` register.
        if not cls.__dict__.get("name"):
            return
        if not cls.__dict__.get("auto_register", True):
            return
        if getattr(cls, "__abstractmethods__", None):
            return
        cls.register()

    @classmethod
    def register(cls) -> None:
        """Instantiate this module and record it under its name and aliases."""
        instance = cls()
        for key in (cls.name, *cls.aliases):
            BaseShellModule._instances[key] = instance

    @classmethod
    def registered(cls) -> dict[str, BaseShellModule]:
        """Return a shallow copy of the global name → instance mapping."""
        return dict(BaseShellModule._instances)

    def matches(self, argv: tuple[str, ...]) -> bool:
        return bool(argv) and argv[0] in (self.name, *self.aliases)

    @abstractmethod
    def run(self, argv: tuple[str, ...], ctx: ExecutionContext) -> int:
        """Execute the command and return a process-style exit status."""

    def help_text(self) -> str:
        text = f"{self.name:<10} {self.description}"
        if self.usage:
            text += f"\n           usage: {self.usage}"
        return text


class ModuleRegistry:
    """Lookup table for registered modules plus an optional fallback."""

    def __init__(
        self,
        modules: dict[str, BaseShellModule] | None = None,
        *,
        fallback: BaseShellModule | None = None,
    ) -> None:
        self._modules = modules if modules is not None else BaseShellModule.registered()
        self._fallback = fallback

    @property
    def fallback(self) -> BaseShellModule | None:
        return self._fallback

    def get(self, name: str) -> BaseShellModule | None:
        return self._modules.get(name)

    def resolve(self, argv: tuple[str, ...]) -> BaseShellModule | None:
        """Return the module for *argv*, falling back when nothing matches."""
        if argv:
            module = self._modules.get(argv[0])
            if module is not None:
                return module
        return self._fallback

    def unique_modules(self) -> list[BaseShellModule]:
        seen: dict[int, BaseShellModule] = {}
        for module in self._modules.values():
            seen[id(module)] = module
        return sorted(seen.values(), key=lambda module: module.name)


def default_registry() -> ModuleRegistry:
    """Build a registry from all registered modules and the external fallback."""
    from bish.modules.external import ExternalCommandModule  # noqa: PLC0415 - break cycle

    return ModuleRegistry(fallback=ExternalCommandModule())
