#!/usr/bin/env bash
# Install an agent into a Cursor or Copilot project. Run with --help for options.
set -euo pipefail
exec python3 "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/lib/install.py" "$@"
