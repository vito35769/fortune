#!/bin/bash
set -euo pipefail
umask 077
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
export PATH="$HOME/.local/bin:/usr/local/bin:/usr/bin:/bin"
LOG_DIR="${LOG_DIR:-$ROOT/data/runtime/logs}"
mkdir -p "$LOG_DIR"
exec /usr/bin/timeout --kill-after=30s 25m "$ROOT/.venv/bin/python" "$ROOT/scripts/generate_reports.py" "$@" >> "$LOG_DIR/generation-$(date -u +%Y-%m).log" 2>&1
