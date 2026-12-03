"""Pluggable shell modules.

Importing this package registers every concrete :class:`BaseShellModule`
subclass that lives in the bundled modules. Third-party modules register
themselves automatically as soon as they are imported.
"""

from __future__ import annotations

from bish.modules import aliases as _aliases  # noqa: F401  (registers alias commands)
from bish.modules import builtins as _builtins  # noqa: F401  (registers built-ins)
from bish.modules import external as _external  # noqa: F401  (registers fallback)
from bish.modules.base import (
    BaseShellModule,
    ExecutionContext,
    ModuleError,
    ModuleRegistry,
    ShellExit,
    default_registry,
)

__all__ = [
    "BaseShellModule",
    "ExecutionContext",
    "ModuleError",
    "ModuleRegistry",
    "ShellExit",
    "default_registry",
]
