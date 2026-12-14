"""Controlli di disponibilità senza scaricare o avviare modelli."""
import os
from shutil import which
from . import __version__
from .core import StudioError
from .llm import Ollama


def inspect(settings, catalog):
    tools = {name: bool(which(name)) for name in ("ffmpeg", "ffprobe", "whisper-cli")}
    audio = settings.whisper_model
    weights = (audio.is_file() and os.access(audio, os.R_OK) and audio.stat().st_size > 0
               and ".en." not in audio.name and ".en-" not in audio.name)
    try:
        with Ollama(settings, timeout=2) as model:
            model.check()
        llm = True
    except StudioError:
        llm = False
    paths = {}
    for location in catalog.refresh():
        name = location.relative_path
        if location.error:
            paths[name] = location.error.value
        else:
            paths[name] = "ok" if os.access(settings.yt_root/name, os.R_OK) else "ACCESS_DENIED"
    dest = settings.yt_root / "images/miniatures"
    while not dest.exists() and dest != settings.yt_root:
        dest = dest.parent
    writable = (paths["images/miniatures"] in ("ok", "NOT_FOUND")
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
        hints.append("Avvia Ollama e verifica il modello con ollama list.")
    if not writable:
        hints.append("Verifica i permessi di images/miniatures.")
    if "NOT_FOUND" in paths.values():
        hints.append("Verifica le voci mancanti nella cartella YT.")
    return {"version":__version__, "locations":paths, "tools":tools, "whisper_weights":weights,
            "ollama_model":llm, "features":{"catalog":True,"thumbnails":media,
            "save":writable, "speech":speech,"editorial":speech and llm}, "suggestions":hints}
