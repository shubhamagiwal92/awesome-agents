#!/usr/bin/env bash
# Run every repo check. CI runs this too, and there all tools are required.
#   --staged  scan only staged changes for secrets (used by the pre-commit hook)
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."

staged=false
case "${1:-}" in
  "") ;;
  --staged) staged=true ;;
  *) echo "Usage: validate.sh [--staged]" >&2; exit 2 ;;
esac

status=0

have() {
  command -v "$1" >/dev/null 2>&1 && return 0
  if [ -n "${CI:-}" ]; then
    echo "ERROR: $1 is required in CI" >&2
    status=1
  else
    echo "SKIPPED: $2 ($1 is not installed)" >&2
  fi
  return 1
}

python3 scripts/lib/validate.py || status=1

if have claude "Claude Code manifest check"; then
  # An empty catalog is only a warning, so strict mode starts with the first agent.
  strict=--strict
  if python3 -c 'import json,sys; sys.exit(bool(json.load(open(".claude-plugin/marketplace.json"))["plugins"]))' 2>/dev/null; then
    strict=
  fi
  claude plugin validate $strict . || status=1
  for dir in plugins/*/; do
    [ -d "$dir" ] || continue
    claude plugin validate --strict "$dir" || status=1
  done
fi

if have gitleaks "secret scan"; then
  if $staged; then
    gitleaks git --staged --redact --no-banner . || status=1
  else
    gitleaks git --redact --no-banner . || status=1
  fi
fi

if [ "$status" -eq 0 ]; then echo "Validation passed"; else echo "Validation failed" >&2; fi
exit "$status"
