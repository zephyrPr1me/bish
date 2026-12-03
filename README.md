# bish

**bish** (a *b*atteries-*i*ncluded *sh*ell) is a small, fully functional
command-line shell written from scratch in Python. It is designed as a
teaching-quality systems project: small enough to read end to end, yet
structured like production software with typed code, a real parser, a
streaming pipeline engine, TOML configuration, and an inheritance-based
module system.

The core philosophy is simple:

> **Everything is a module.** Built-in commands, external program
> execution, and script discovery all enter through the same abstract base
> class. Adding a feature means adding a class — not editing the event loop.

---

## Table of Contents

1. [Project Overview](#project-overview)
2. [Features](#features)
3. [Architecture & Internals](#architecture--internals)
4. [Project Structure](#project-structure)
5. [Setup & Usage](#setup--usage)
6. [Configuration](#configuration)
7. [Command Aliases](#command-aliases)
8. [Adding a New Feature](#adding-a-new-feature)
9. [Testing & Development](#testing--development)
10. [Design Notes & Limitations](#design-notes--limitations)

---

## Project Overview

bish is an interactive REPL with a handful of familiar amenities:

- A tokenizer and parser that understand quoting, escapes, comments, and
  pipelines.
- A streaming executor that can connect built-ins and external processes
  with real OS pipes (`builtin | external | builtin` all work).
- Bash scripts, shebang scripts, and custom scripts discovered through
  configurable directories — not just `$PATH`.
- A prompt rendered from a user-editable template in `config.toml`.
- Persistent command history through Python's `readline` bindings.
- A module system where every command registers itself automatically.

It is intentionally *not* a POSIX-complete shell: it does not implement
globbing, command substitution, redirection, or shell variable expansion.
Those are left as well-scoped extension exercises on top of the module
system.

---

## Features

| Feature | Description |
| --- | --- |
| **TOML configuration** | Uses the standard-library `tomllib`. Configures prompt, script search paths, default shell, and history. |
| **Pipeline execution** | Full `a \| b \| c` support with streaming OS pipes and per-stage threads. |
| **Bash script execution** | `.sh` / `.bash` files run through `bash`; shebang scripts run directly or through their interpreter. |
| **Script discovery** | Searches configurable `script_paths` first, then `$PATH`, so custom tools live beside the project. |
| **Custom prompt** | Template placeholders such as `{user}`, `{host}`, `{cwd}`, `{time}`, and `{status}`. |
| **User-defined aliases** | Define aliases in `config.toml` or at runtime with `alias` / `unalias`; recursively expanded before parsing. |
| **Pluggable modules** | Subclass `BaseShellModule`; registration happens automatically on import. |
| **History** | GNU readline history persisted to a configurable file. |
| **Typed & linted** | Modern Python 3.15 type hints, Ruff, and a Pytest suite. |

---

## Architecture & Internals

bish separates concerns into four layers:

```
┌─────────────────────────────────────────────────────┐
│ cli.py            argument parsing, startup         │
├─────────────────────────────────────────────────────┤
│ core/             parser → executor → shell loop    │
│   parser.py       tokens → Pipeline AST             │
│   executor.py     pipeline wiring, module dispatch  │
│   shell.py        REPL, history, prompt rendering   │
│   state.py        cwd / env / last status           │
├─────────────────────────────────────────────────────┤
│ modules/          the plugin system                 │
│   base.py         BaseShellModule, registry         │
│   builtins.py     cd, pwd, echo, export, help, exit │
│   external.py     programs, bash and user scripts   │
├─────────────────────────────────────────────────────┤
│ config/ + utils/  TOML, prompt, discovery, paths    │
└─────────────────────────────────────────────────────┘
```

### The parser

`core/parser.py` hand-writes a character scanner rather than using
`shlex`, because `shlex` loses the distinction between a literal `|` and
an unquoted pipe. The scanner handles:

- single and double quotes,
- backslash escapes (`\"`, `\\`, `\$`, `` \` `` inside double quotes),
- comments beginning with `#`,
- `|` separators only when unquoted.

It produces an immutable `Pipeline` of command tuples:

```python
Pipeline(commands=(("cat", "file"), ("grep", "x"), ("wc", "-l")))
```

### The executor

`core/executor.py` resolves each command through the module registry and
runs pipelines concurrently:

1. For `N` commands it creates `N - 1` OS pipes with `os.pipe()`.
2. Each stage runs in its own thread.
3. A stage receives its input file descriptor from the previous pipe and
   writes to the next one; the first reads the shell's stdin and the last
   writes the shell's stdout.
4. External programs get the real file descriptors, so Unix utilities
   stream data normally. Built-ins receive text streams.
5. The exit status of a pipeline is the status of its last command.

Because every stage — built-in or external — is described by the same
`ExecutionContext`, arbitrary mixtures work:

```console
$ echo hello | tr a-z A-Z | rev
OLLEH
```

### The event loop

`core/shell.py` is the REPL:

```
render prompt → read line → parse → execute → store status → repeat
```

`ShellExit` is the single control-flow exception used to leave the loop;
`Shell.execute_line()` is also the API used by `bish -c "..."`.

### The module system

`modules/base.py` defines the contract:

```python
class BaseShellModule(ABC):
    name: ClassVar[str]  # command name
    aliases: ClassVar[tuple[str, ...]]
    description: ClassVar[str]

    @abstractmethod
    def run(self, argv: tuple[str, ...], ctx: ExecutionContext) -> int: ...
```

The key trick is `__init_subclass__`. When a concrete subclass that
declares its own `name` is defined, Python calls `__init_subclass__`,
which instantiates the class and stores it in the global registry:

```python
def __init_subclass__(cls, **kwargs):
    super().__init_subclass__(**kwargs)
    if not cls.__dict__.get("name"):
        return
    if not cls.__dict__.get("auto_register", True):
        return
    if inspect.isabstract(cls):
        return
    cls.register()
```

The registry maps both the primary name and aliases to the shared
instance. `ModuleRegistry.resolve()` looks up built-ins first and falls
back to `ExternalCommandModule`, the catch-all that runs programs and
scripts.

This is why adding a command is a two-line change: define the subclass,
and make sure the module is imported so registration runs.

### External execution and discovery

`modules/external.py` handles everything the registry does not:

1. **Path-like tokens** (`./build.sh`, `/usr/bin/ls`, `~/tool`) are
   resolved against the shell's current directory.
2. **Custom scripts** are searched in `script_paths` in order.
3. **`$PATH`** lookups mirror normal shell behaviour, including
   executable-only filtering.
4. **Bash scripts** (`.sh`, `.bash`) are launched as
   `bash <script> <args>`.
5. **Shebang scripts** are executed directly when executable, otherwise
   through the interpreter named in their shebang.

`utils/discovery.py` implements this as the reusable `ScriptLocator`.

### Configuration and state

`config/settings.py` parses `config.toml` with `tomllib`, validates types,
expands `~`, and resolves relative paths against the config file's
directory. `core/state.py` holds the mutable session state — current
directory, environment, previous directory, and last exit status — shared
by every module.

---

## Project Structure

```
bish/
├── BUILD.md
├── README.md
├── config.toml
├── pyproject.toml
├── uv.lock
├── scripts/
│   └── hello.sh
├── src/
│   └── bish/
│       ├── __init__.py
│       ├── __main__.py
│       ├── cli.py
│       ├── aliasing.py
│       ├── config/
│       │   ├── __init__.py
│       │   ├── prompt.py
│       │   └── settings.py
│       ├── core/
│       │   ├── __init__.py
│       │   ├── executor.py
│       │   ├── parser.py
│       │   ├── shell.py
│       │   └── state.py
│       ├── modules/
│       │   ├── __init__.py
│       │   ├── aliases.py
│       │   ├── base.py
│       │   ├── builtins.py
│       │   └── external.py
│       └── utils/
│           ├── __init__.py
│           ├── discovery.py
│           └── paths.py
└── tests/
    ├── __init__.py
    ├── support.py
    ├── test_aliasing.py
    ├── test_cli.py
    ├── test_config.py
    ├── test_discovery.py
    ├── test_executor.py
    ├── test_lazy_imports.py
    ├── test_parser.py
    ├── test_prompt.py
    └── test_shell.py
```

---

## Setup & Usage

### 1. Install `uv`

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### 2. Initialize and install the project

The repository is already a `uv` project (`pyproject.toml` +
`uv.lock`). From a fresh checkout:

```bash
uv python install 3.15
uv sync --dev
```

If you are recreating the project from scratch, these are the equivalent
commands:

```bash
uv init --python 3.15 --package --name bish .
uv python install 3.15
uv add --dev ruff pytest
uv sync
```

### 3. Activate the environment (optional)

```bash
source .venv/bin/activate
```

`uv run` works without activation, which is the recommended workflow.

### 4. Run the shell

```bash
uv run bish
```

Or run one command and exit:

```bash
uv run bish -c 'echo hello | tr a-z A-Z'
```

Start with built-in defaults, ignoring any config file:

```bash
uv run bish --no-config
```

Use a specific config file:

```bash
uv run bish --config ./config.toml
```

### 5. A quick session

```console
$ uv run bish
arthas@laptop:~/Projects/bish$ echo hello | tr a-z A-Z
HELLO
arthas@laptop:~/Projects/bish$ hello bish
Hello, bish! This ran as a bash script.
Arguments: bish
Working directory: /home/arthas/Projects/bish
arthas@laptop:~/Projects/bish$ cd /tmp
arthas@laptop:/tmp$ pwd
/tmp
arthas@laptop:/tmp$ exit
```

The `hello` command works because `scripts/` is listed in
`script_paths`; bish finds `scripts/hello.sh` and runs it with `bash`.

### CLI reference

| Flag | Meaning |
| --- | --- |
| `-c, --command COMMAND` | Execute `COMMAND` and exit. |
| `--config PATH` | Use a specific `config.toml`. |
| `--no-config` | Ignore config files and use defaults. |
| `--init-config` | Write a template config to `~/.config/bish/config.toml`. |
| `--version` | Print the version. |

---

## Configuration

bish reads `./config.toml` first, then
`$XDG_CONFIG_HOME/bish/config.toml` (default
`~/.config/bish/config.toml`).

```toml
[shell]
# Placeholders: {user} {host} {cwd} {cwd_base} {time} {date} {status}
prompt = "{user}@{host}:{cwd}$ "
default_shell = "bash"

# Searched before $PATH, in order.
script_paths = ["scripts", "~/.config/bish/scripts"]

history_file = "~/.bish_history"
history_size = 1000

# User-defined aliases (see "Command Aliases" below).
[aliases]
ll = "ls -l"
la = "ls -la"
gs = "git status"
recent = "ls -lt | head -n 10"
```

### Prompt placeholders

| Placeholder | Value |
| --- | --- |
| `{user}` | Current user name. |
| `{host}` | Short hostname. |
| `{cwd}` | Current directory, with `~` abbreviating the home directory. |
| `{cwd_base}` | Basename of the current directory. |
| `{time}` | Local time (`HH:MM:SS`). |
| `{date}` | Local date (`YYYY-MM-DD`). |
| `{status}` | Exit status of the previous command. |

Unknown placeholders are preserved verbatim rather than crashing the
prompt.

---

## Command Aliases

Aliases are command-line shortcuts. They are expanded at the token level,
before parsing, so they work with built-ins, external programs, scripts,
and pipelines.

### Defined in `config.toml`

```toml
[aliases]
ll = "ls -l"
la = "ls -la"
gs = "git status"
recent = "ls -lt | head -n 10"
```

### Defined at runtime

```console
$ alias ll='ls -l'
$ alias gs='git status'
$ alias                 # list all aliases
alias gs='git status'
alias ll='ls -l'
$ alias ll              # show one alias
alias ll='ls -l'
$ unalias gs            # remove one
$ unalias -a            # remove them all
```

Argument quoting works as expected, and extra arguments are appended to the
expanded command:

```console
$ alias ll='ls -l'
$ ll /tmp               # becomes: ls -l /tmp
```

Aliases are expanded at the start of every pipeline command, so this works:

```console
$ alias up='tr a-z A-Z'
$ echo hello | up
HELLO
```

Expansion is recursive (`l = "ls"`, `ll = "l -l"`) and cycle-safe
(`a = "b"`, `b = "a"` stops instead of looping). Alias names may not
contain whitespace, `=`, or `|`, and values may not be empty. Invalid
definitions are rejected both at config load time and by the `alias`
command.

Runtime aliases live for the current session only; put persistent ones in
`config.toml`.

---

## Adding a New Feature

### A built-in command

Create a subclass anywhere under `modules/` (or in your own package) and
import it once:

```python
# src/bish/modules/greet.py
from __future__ import annotations

from bish.modules.base import BaseShellModule, ExecutionContext


class GreetModule(BaseShellModule):
    name = "greet"
    aliases = ("hi",)
    description = "Print a friendly greeting."
    usage = "greet [name]"

    def run(self, argv: tuple[str, ...], ctx: ExecutionContext) -> int:
        name = argv[1] if len(argv) > 1 else "world"
        print(f"Hello, {name}!", file=ctx.stdout)
        return 0
```

Register it by importing the module from `bish/modules/__init__.py`:

```python
from bish.modules import greet as _greet  # noqa: F401
```

That's it — no edits to the parser, executor, or shell loop. The command
is immediately available and appears in `help` output:

```console
$ uv run bish -c 'greet bish'
Hello, bish!
```

`ctx` gives the module access to `ctx.state` (cwd, env, last status),
`ctx.stdin`, `ctx.stdout`, and `ctx.stderr`, so the same command works
inside pipelines.

### A discovered script

Drop an executable or a `.sh` file into a directory listed in
`script_paths`:

```bash
cat > scripts/deploy.sh <<'EOF'
#!/usr/bin/env bash
set -euo pipefail
echo "deploying $1"
EOF
chmod +x scripts/deploy.sh
uv run bish -c 'deploy staging'
```

No Python code required: `ScriptLocator` finds the script and
`ExternalCommandModule` selects the right interpreter.

### Extending the executor

The module contract is the extension point for behaviour as well as
commands. A module can:

- write to `ctx.stdout` to participate in pipelines,
- raise `ShellExit` to terminate the shell,
- mutate `ctx.state` to persist state between commands,
- raise `ModuleError` for a clean, user-facing error.

---

## Testing & Development

```bash
uv run pytest            # run the test suite
uv run ruff check .      # lint
uv run ruff format .     # format
```

The tests cover tokenization edge cases, pipeline execution, config
loading, prompt rendering, script discovery, bash execution, and the REPL
loop. Integration tests invoke the real CLI through `python -m bish`.

CI-friendly one-liner:

```bash
uv run ruff check . && uv run ruff format --check . && uv run pytest
```

---

## Design Notes & Limitations

- **Streaming, not buffering:** pipelines use real OS pipes. This means
  `yes | head` terminates correctly, and `builtin | external | builtin`
  works.
- **Lazy imports:** package `__init__` files use PEP 562 `__getattr__`, and
  optional stdlib modules (`subprocess`, `shutil`, `getpass`, `socket`,
  `shlex`, `threading`) load on first use. `bish --version` and
  builtin-only commands avoid loading the engine or external runner.
- **Thread-per-stage:** stages are independent threads, so a slow reader
  does not block a fast writer.
- **No globbing or expansion:** `*`, `$VAR`, `$(...)`, `&&`, `;`, and `>`
  are intentionally out of scope. They are natural next modules.
- **Linux/macOS first:** `os.fork`-free pipeline wiring is portable, but
  `readline` history and shebang handling are most heavily exercised on
  Unix-like systems.
- **Python 3.15:** the project targets modern syntax (`X | None`,
  `tomllib`, `except A, B` formatting). Adjust `requires-python` if you
  need to run on older interpreters.

bish is meant to be read, run, and extended. If you can write a class,
you can add a feature.
