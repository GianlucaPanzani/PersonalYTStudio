"""WAV senza padding. L'offset verrà applicato solo nella normalizzazione."""
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

from studio.core import ErrorCode, StudioError
from .probe import Track
from .runner import media_command, workspace


@dataclass(frozen=True)
class Audio:
    path: Path
    track: Track


@contextmanager
def extract_audio(catalog, video, cache, *, track_index=None, cancel=None, timeout=1800):
    if not video.tracks:
        raise StudioError(ErrorCode.NO_SPEECH, "Il video non ha una traccia audio.")
    track = next((t for t in video.tracks if track_index in (None, t.index)), None)
    if track is None:
        raise StudioError(ErrorCode.INVALID_INPUT, "Traccia audio sconosciuta.")
    with workspace(cache) as tmp:
        wav = tmp / "audio.wav"
        media_command(catalog, video.asset, cancel=cancel, timeout=timeout,
                      after=["-map", f"0:{track.index}", "-vn", "-ar", "16000", "-ac", "1",
                             "-c:a", "pcm_s16le", "-map_metadata", "-1", str(wav)])
        yield Audio(wav, track)
