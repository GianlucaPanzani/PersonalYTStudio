"""Adattatore per whisper.cpp 1.8.5 e output JSON standard."""
import json
from pathlib import Path

from studio.core import ErrorCode, StudioError
from studio.media.runner import run


class WhisperCLI:
    def __init__(self, model: Path, executable="whisper-cli", timeout=3600):
        self.model = model
        self.executable = executable
        self.timeout = timeout

    def identity(self):
        try:
            info = self.model.stat()
        except OSError as exc:
            raise StudioError(ErrorCode.MODEL_UNAVAILABLE, "Installa il modello Whisper multilingue.") from exc
        if not self.model.is_file() or ".en." in self.model.name or ".en-" in self.model.name:
            raise StudioError(ErrorCode.MODEL_UNAVAILABLE, "Serve un modello Whisper multilingue.")
        return (str(self.executable), str(self.model), info.st_size, info.st_mtime_ns)

    def decode(self, path, language, cancel=None):
        self.identity()
        prefix = path.with_suffix("")
        run([self.executable, "-m", str(self.model), "-l", language, "-f", str(path),
             "-oj", "-of", str(prefix), "-np"], timeout=self.timeout, cancel=cancel)
        try:
            data = json.loads(prefix.with_suffix(".json").read_text(encoding="utf-8"))
            if not isinstance(data, dict) or not isinstance(data.get("transcription"), list):
                raise ValueError
            return data["transcription"]
        except (ValueError, OSError) as exc:
            raise StudioError(ErrorCode.INVALID_INPUT, "Risposta JSON di Whisper non valida.") from exc
