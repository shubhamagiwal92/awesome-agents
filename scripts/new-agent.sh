#!/usr/bin/env bash
# Create an agent from the templates. Run with --help for options.
set -euo pipefail
exec python3 "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/lib/new_agent.py" "$@"
