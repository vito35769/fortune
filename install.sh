#!/usr/bin/env bash
# Prepare local Fortune calculators without registering a global skill.
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
umask 077

usage() {
  echo 'Usage: ./install.sh [--all|--chinese|--astrology|--offline]'
}
if (( $# > 1 )); then usage >&2; exit 2; fi
mode=${1:---base}
case "$mode" in
  --help|-h) usage; exit 0 ;;
  --offline) exec python3 scripts/audit.py --check ;;
  --base|--all|--chinese|--astrology) ;;
  *) usage >&2; exit 2 ;;
esac

if [[ "$mode" == --astrology || "$mode" == --all ]]; then
  astro_python=python3.11
  if [[ -L .venv-astro || ( -e .venv-astro && ! -f .venv-astro/pyvenv.cfg ) ]]; then
    echo 'Expected a local virtual environment at .venv-astro' >&2
    exit 1
  fi
  if [[ -e .venv-astro ]]; then
    astro_python=.venv-astro/bin/python
  elif ! command -v python3.11 >/dev/null; then
    astro_python=python3
  fi
  if ! "$astro_python" -c 'import sys; sys.exit(sys.version_info[:2] != (3, 11))'; then
    echo 'Astrology requires CPython 3.11 on PATH or in .venv-astro (pinned wheels).' >&2
    exit 1
  fi
fi

python3 scripts/fetch_sources.py
python3 scripts/audit.py --check
if [[ "$mode" == --chinese || "$mode" == --all ]]; then
  node -e 'if (parseInt(process.versions.node) < 18) throw Error("Node.js 18+ required")'
  npm ci --prefix vendor/fortune-skill --ignore-scripts --no-audit --no-fund
fi
if [[ "$mode" == --astrology || "$mode" == --all ]]; then
  if [[ ! -e .venv-astro ]]; then
    "$astro_python" -m venv .venv-astro
  fi
  .venv-astro/bin/python -m pip --isolated install --require-virtualenv \
    --only-binary=:all: --require-hashes -r requirements-astrology.txt
fi
echo 'Fortune is ready. Ask your agent to read SKILL.md in this directory.'
