#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
if ! command -v python3.12 >/dev/null; then
  echo 'Installa Python 3.12 con brew install python@3.12.' >&2
  exit 2
fi
if [[ ! -e .venv ]]; then
  python3.12 -m venv .venv
fi
py="$PWD/.venv/bin/python"
if [[ ! -x "$py" ]] || ! "$py" -c 'import sys; sys.exit(sys.prefix == sys.base_prefix or sys.version_info[:2] != (3,12))'; then
  echo 'Ambiente .venv incompatibile. Estrai il progetto in una cartella nuova.' >&2
  exit 2
fi
export PIP_DISABLE_PIP_VERSION_CHECK=1
"$py" -m pip install --only-binary=:all: -r scripts/requirements.lock
"$py" -m pip install --no-build-isolation --no-deps -e .
"$py" -m pip check
"$py" -m studio --version
echo 'Installazione completata. Avvia con bash scripts/start.sh "/percorso/YT".'
