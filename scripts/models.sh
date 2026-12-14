#!/bin/bash
set -euo pipefail
umask 077
base="$(cd "$(dirname "$0")/.." && pwd)"
py="$base/.venv/bin/python"
[[ -x "$py" ]] || { echo 'Esegui prima bash scripts/setup.sh.' >&2; exit 2; }
audio() {
  local dir="$HOME/.local/share/YTStudio/models"
  local target="$dir/ggml-small.bin"
  local url="https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-small.bin"
  local sha="1be3a9b2063867b937e64e2ec7483364a79917e157fa98c5d94b5c1fffea987b"
  mkdir -p "$dir"
  verify() {
    "$py" -I -c 'import sys,hashlib
with open(sys.argv[1],"rb") as f:
    sys.exit(hashlib.file_digest(f,"sha256").hexdigest()!=sys.argv[2])' "$1" "$sha"
  }
  if [[ -e "$target" ]]; then
    if verify "$target"; then echo 'Whisper Small già verificato.'; return 0; fi
    echo 'File Whisper esistente diverso da quello previsto. Conservalo con un altro nome prima di riprovare.' >&2
    return 1
  fi
  local partial="$target.part"
  echo "Whisper Small multilingue · 466 MiB · $url"
  if [[ ! -f "$partial" ]] || ! verify "$partial"; then
    if ! curl --fail --location --proto '=https' --retry 2 -C - -o "$partial" "$url"; then
      echo 'Download incompleto. Rilancia il comando. Se la ripresa non è supportata sposta il file .part e riprova.' >&2
      return 1
    fi
  fi
  if ! verify "$partial"; then
    mv "$partial" "$partial.invalid.$$"
    echo 'Checksum Whisper non valido. File isolato. Riprova.' >&2
    return 1
  fi
  mv "$partial" "$target"
  echo 'Whisper Small verificato.'
}
language() {
  local digest="359d7dd4bcdab3d86b87d73ac27966f4dbb9f5efdfcc75d34a8764a09474fae7"
  export OLLAMA_HOST=127.0.0.1:11434
  command -v ollama >/dev/null || { echo 'Installa Ollama.' >&2; return 2; }
  current() {
    "$py" -I -c 'import json,urllib.request
opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
with opener.open("http://127.0.0.1:11434/api/tags",timeout=5) as r:
    print(next((m["digest"] for m in json.load(r)["models"] if m["name"]=="qwen3:4b"),""))'
  }
  local actual
  if ! actual="$(current 2>/dev/null)"; then
    echo 'Avvia ollama serve in un altro terminale, poi riprova.' >&2
    return 2
  fi
  if [[ -z "$actual" ]]; then
    echo 'Qwen3 4B · circa 2,5 GB dal registro Ollama.'
    ollama pull qwen3:4b
    actual="$(current)"
  fi
  if [[ "$actual" != "$digest" ]]; then
    printf 'Manifest Qwen3 diverso dalla versione provata. Digest locale: %s. Verifica prima di usarlo.\n' "$actual" >&2
    return 1
  fi
  echo 'Qwen3 4B verificato.'
}
case "${1:-}" in
  whisper) audio ;;
  ollama) language ;;
  all) audio; language ;;
  *) echo 'Uso: bash scripts/models.sh whisper | ollama | all' >&2; exit 2 ;;
esac
