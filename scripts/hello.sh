#!/usr/bin/env bash
# Example script discovered by bish through script_paths.
set -euo pipefail

name="${1:-world}"
echo "Hello, ${name}! This ran as a bash script."
echo "Arguments: $*"
echo "Working directory: $(pwd)"
