"""Testo del documento e degli appunti, senza richieste a un modello."""
from importlib.resources import files
from string import Template


def timestamp(ms):
    minutes, seconds = divmod(ms // 1000, 60)
    return f"{minutes:02d}:{seconds:02d}"


def compose(transcript, duration_ms, instructions=None, captions=()):
    template = files("studio.editorial").joinpath("prompt.md").read_text(encoding="utf-8")
    lines = (f"[{timestamp(s.start_ms)}] {' '.join(s.text.split())}" for s in transcript.segments)
    return Template(template).substitute(
        language=transcript.language,
        duration=timestamp(duration_ms) if duration_ms else "non disponibile",
        instructions=(instructions or "").strip() or "Nessuna.",
        transcript="\n".join(lines),
        images="\n".join(captions) or "Nessuna immagine allegata.",
    ).strip()
