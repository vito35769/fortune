#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
action=${1:-check}
if [[ $# -gt 1 || ! "$action" =~ ^(check|up)$ ]]; then
  echo 'Usage: ./start.sh [check|up]' >&2
  exit 2
fi
if [[ "$action" == up ]]; then
  export FORTUNE_UID=${FORTUNE_UID:-$(id -u)}
  export FORTUNE_GID=${FORTUNE_GID:-$(id -g)}
  docker compose config --quiet
  mkdir -p -m 700 data data/reports data/cache
  docker compose pull
  exec docker compose up -d --no-build --wait --wait-timeout 600
fi

python=.venv/bin/python
[[ -x "$python" ]] || python=python3
"$python" scripts/privacy_check.py
"$python" scripts/audit.py --check
"$python" -m unittest discover -s tests -v
if [[ -e .git ]]; then git diff --check; fi
