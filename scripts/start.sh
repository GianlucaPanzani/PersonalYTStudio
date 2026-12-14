#!/bin/bash
set -euo pipefail
base="$(cd "$(dirname "$0")/.." && pwd)"
py="$base/.venv/bin/python"
if [[ ! -x "$py" ]]; then
  echo 'Esegui prima bash scripts/setup.sh.' >&2
  exit 2
fi
if [[ $# -lt 1 || -z "$1" ]]; then
  echo 'Uso: bash scripts/start.sh "/percorso/YT" [--whisper-model FILE] [--cache-base CARTELLA]' >&2
  exit 2
fi
root="$1"
shift
exec "$py" -I -m studio serve --root "$root" "$@"
