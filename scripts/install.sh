#!/usr/bin/env bash
# Install an agent from this clone. Run with --help for options.
set -euo pipefail
exec node "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/../bin/cli.js" install "$@"
