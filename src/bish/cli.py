"""Command-line entry point for bish."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from bish import __version__

__all__ = ["main", "run"]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="bish",
        description="A small, modular, object-oriented shell written in Python.",
    )
    parser.add_argument(
        "-c",
        "--command",
        metavar="COMMAND",
        help="execute COMMAND and exit instead of starting an interactive shell",
    )
    parser.add_argument(
        "--config",
        metavar="PATH",
        type=Path,
        help="path to a config.toml file (default: ./config.toml or ~/.config/bish)",
    )
    parser.add_argument(
        "--no-config",
        action="store_true",
        help="ignore configuration files and use built-in defaults",
    )
    parser.add_argument(
        "--init-config",
        action="store_true",
        help="write a template config.toml to the user config location and exit",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"bish {__version__}",
    )
    return parser


def run(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if args.init_config:
        return _init_config()

    from bish.config.settings import ConfigError, Settings  # noqa: PLC0415

    try:
        settings = Settings() if args.no_config else Settings.load(args.config)
    except ConfigError as exc:
        print(f"bish: {exc}", file=sys.stderr)
        return 2

    from bish.core.shell import Shell  # noqa: PLC0415 - keep --version cheap

    shell = Shell(settings)
    if args.command is not None:
        return shell.execute_line(args.command)
    return shell.run()


def main(argv: Sequence[str] | None = None) -> None:
    raise SystemExit(run(argv))


def _init_config() -> int:
    from bish.config.settings import (  # noqa: PLC0415 - only for this flag
        default_config_path,
        render_default_toml,
    )

    destination = default_config_path()
    if destination.exists():
        print(f"bish: config already exists: {destination}", file=sys.stderr)
        return 1
    try:
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(render_default_toml(), encoding="utf-8")
    except OSError as exc:
        print(f"bish: cannot write {destination}: {exc}", file=sys.stderr)
        return 1
    print(f"wrote {destination}")
    return 0
