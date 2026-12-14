#!/bin/bash
set -eu
printf 'Sistema: %s (%s)\n' "$(uname -s)" "$(uname -m)"
if command -v sw_vers >/dev/null; then sw_vers -productVersion; fi
printf 'Spazio sul volume del progetto e nella home:\n'
df -h "$(dirname "$0")" "$HOME"
printf '\nPer i modelli servono circa 3 GB, oltre allo spazio di lavoro.\n'
for tool in python3.12 ffmpeg ffprobe whisper-cli ollama; do
  if command -v "$tool" >/dev/null; then
    printf '%s: %s\n' "$tool" "$(command -v "$tool")"
    case "$tool" in
      ffmpeg|ffprobe) "$tool" -version 2>&1 | head -n 1 ;;
      whisper-cli) if command -v brew >/dev/null; then brew list --versions whisper.cpp || true; fi ;;
      *) "$tool" --version 2>&1 | head -n 2 ;;
    esac
  else
    printf '%s non trovato.\n' "$tool"
  fi
done
printf '\nCon Homebrew puoi installare i componenti mancanti con\n  brew install python@3.12 ffmpeg whisper.cpp ollama\n'
