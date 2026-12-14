"""Adattatore per whisper.cpp 1.8.5 e output JSON standard."""
import json
import re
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

    def decode(self, path, language, cancel=None, *, progress=None):
        self.identity()
        prefix = path.with_suffix("")
        def report(line):
            match = re.search(rb"\bprogress\s*=\s*(\d{1,3})%", line)
            if match:
                progress(min(int(match[1]), 99) / 100)

        run([self.executable, "-m", str(self.model), "-l", language, "-f", str(path),
             "-oj", "-of", str(prefix), "-pp" if progress else "-np"],
            timeout=self.timeout, cancel=cancel, on_stderr=report if progress else None)
        try:
            data = json.loads(Path(f"{prefix}.json").read_text(encoding="utf-8-sig"))
            if not isinstance(data, dict) or not isinstance(data.get("transcription"), list):
                raise ValueError
            return data["transcription"]
        except (ValueError, OSError) as exc:
            raise StudioError(ErrorCode.INVALID_INPUT, "Risposta JSON di Whisper non valida.") from exc
