"""Controlli di disponibilità senza scaricare o avviare modelli."""
import os
from shutil import which
from . import __version__
from .core import StudioError
from .llm import Ollama
from .library.paths import OUTPUT


def inspect(settings, catalog):
    tools = {name: bool(which(name)) for name in ("ffmpeg", "ffprobe", "whisper-cli")}
    audio = settings.whisper_model
    weights = (audio.is_file() and os.access(audio, os.R_OK) and audio.stat().st_size > 0
               and ".en." not in audio.name and ".en-" not in audio.name)
    try:
        with Ollama(settings, timeout=2) as model:
            model.check()
        llm = True
    except StudioError as exc:
        llm = False
        llm_hint = exc.message
    paths = {}
    for location in catalog.refresh():
        name = location.relative_path
        if location.error:
            paths[name] = location.error.value
        else:
            paths[name] = "ok" if os.access(settings.yt_root/name, os.R_OK) else "ACCESS_DENIED"
    dest = settings.yt_root / OUTPUT
    while not dest.exists() and dest != settings.yt_root:
        dest = dest.parent
    writable = (paths[OUTPUT] in ("ok", "NOT_FOUND")
                and dest.is_dir() and os.access(dest, os.W_OK | os.X_OK))
    media = tools["ffmpeg"] and tools["ffprobe"]
    speech = media and tools["whisper-cli"] and weights
    hints = []
    if not media:
        hints.append("Installa FFmpeg con ffprobe.")
    if not tools["whisper-cli"]:
        hints.append("Installa whisper.cpp e verifica whisper-cli nel PATH.")
    if not weights:
        hints.append("Indica i pesi multilingue con --whisper-model.")
    if not llm:
        hints.append(llm_hint)
    if not writable:
        hints.append(f"Verifica i permessi di {OUTPUT}.")
    if "NOT_FOUND" in paths.values():
        hints.append("Verifica le voci mancanti nella cartella YT.")
    return {"version":__version__, "locations":paths, "tools":tools, "whisper_weights":weights,
            "ollama_model":llm, "features":{"catalog":True,"thumbnails":media,
            "save":writable, "speech":speech,"editorial":speech and llm}, "suggestions":hints}
