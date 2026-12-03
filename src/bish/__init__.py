"""bish — a small, modular, object-oriented shell written in Python."""

from __future__ import annotations

__version__ = "0.1.0"
__all__ = ["__version__", "main"]


def main() -> None:
    """Console-script entry point."""
    from bish.cli import main as cli_main  # noqa: PLC0415 - avoids import cycles

    cli_main()
