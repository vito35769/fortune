#!/usr/bin/env bash
set -euo pipefail
umask 077
cd /app
marker=.venv-astro/.fortune-ready
if [[ -f "$marker" ]] && cmp -s VERSION "$marker"; then
  bash install.sh --offline
  .venv-astro/bin/python -I -c 'import swisseph'
  test -d vendor/fortune-skill/node_modules/lunar-javascript
  exit 0
fi
python3.11 -m venv .venv-astro
bash install.sh --all
.venv-astro/bin/python -I -c 'import swisseph'
cp VERSION "$marker"
