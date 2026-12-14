"""Trascrizione a blocchi con cache locale riutilizzabile."""
import json
import os
import wave
from array import array
from hashlib import sha256
from threading import Lock

from studio.core import ErrorCode, StudioError, Transcript
from studio.media import extract_audio, probe
from studio.media.runner import check_cancel, workspace
from .normalize import normalize
from .whisper import WhisperCLI

_LOCK = Lock()


def _regions(wav, total, cancel):
    """Ignora lunghe pause digitali conservando i tempi assoluti in campioni."""
    begin = end = None
    for pos in range(0, total, 16000):
        check_cancel(cancel)
        wav.setpos(pos)
        data = wav.readframes(16000)
        if data.count(b"\x00") == len(data):
            continue
        if begin is not None and pos - end >= 64000:
            yield begin, end
            begin = None
        if begin is None:
            begin = pos
        end = min(total, pos + 16000)
    if begin is not None:
        yield begin, end


def blocks(path, tmp, engine, language, seconds, overlap, cancel, progress=None):
    with wave.open(str(path), "rb") as wav:
        if wav.getparams()[:3] != (1, 2, 16000):
            raise StudioError(ErrorCode.INVALID_INPUT, "Formato audio inatteso.")
        total = wav.getnframes()
        last = -1

        def report(samples):
            nonlocal last
            percent = min(99, int(samples * 100 / max(total, 1)))
            if progress and percent > last:
                progress(percent / 100)
                last = percent

        report(0)
        for begin, stop in _regions(wav, total, cancel):
            pos = begin
            while pos < stop:
                check_cancel(cancel)
                wav.setpos(pos)
                size = min(stop - pos, seconds * 16000)
                part = tmp / f"part-{pos}.wav"
                audible = False
                with wave.open(str(part), "wb") as out:
                    out.setparams((1, 2, 16000, 0, "NONE", ""))
                    for i in range(0, size, 16000):
                        check_cancel(cancel)
                        data = wav.readframes(min(16000, size - i))
                        if not audible:
                            audible = any(abs(x) > 65 for x in array("h", data))
                        out.writeframesraw(data)
                report(pos)
                options = {}
                if progress:
                    options["progress"] = lambda fraction: report(pos + fraction * size)
                rows = engine.decode(part, language, cancel, **options) if audible else []
                report(pos + size)
                part.unlink()
                part.with_suffix(".json").unlink(missing_ok=True)
                yield pos // 16, size // 16, rows
                if pos + size >= stop:
                    break
                pos += size - overlap * 16000


class SpeechService:
    def __init__(self, settings, catalog, *, engine=None, seconds=600, overlap=2):
        if not isinstance(seconds, int) or not isinstance(overlap, int) or not 0 <= overlap < seconds:
            raise ValueError("Durata e sovrapposizione devono essere secondi interi compatibili.")
        self.settings = settings
        self.catalog = catalog
        self.engine = engine or WhisperCLI(settings.whisper_model)
        self.seconds = seconds
        self.overlap = overlap

    def transcribe(self, asset, *, track_index=None, language=None, cancel=None, progress=None):
        lang = language or self.settings.language
        if not lang.isalpha() or not 2 <= len(lang) <= 3:
            raise StudioError(ErrorCode.INVALID_INPUT, "Lingua non valida.")
        video = probe(self.catalog, asset, cancel=cancel)
        base = dict(asset_id=asset.id, version=asset.version, language=lang,
                    model=self.settings.whisper_model.name)
        if not video.tracks:
            return Transcript(**base, segments=[], warnings=["Traccia audio assente. Nessuna bozza automatica."])
        index = video.tracks[0].index if track_index is None else track_index
        if not any(t.index == index for t in video.tracks):
            raise StudioError(ErrorCode.INVALID_INPUT, "Traccia audio sconosciuta.")
        root = self.settings.cache_dir / "speech"
        with _LOCK:
            check_cancel(cancel)
            digest = self.catalog.content_hash(asset.id, asset.version, cancel=cancel)
            params = [2, digest, asset.version, index, lang, self.engine.identity(), self.seconds, self.overlap]
            key = sha256(json.dumps(params).encode()).hexdigest()
            target = root / (key + ".json")
            check_cancel(cancel)
            if target.is_file() and not target.is_symlink():
                try:
                    cached = Transcript.model_validate_json(target.read_bytes())
                    if cached.version == asset.version:
                        if progress:
                            progress(1.0)
                        return cached.model_copy(update={"asset_id": asset.id})
                except (ValueError, OSError):
                    pass
            with workspace(root) as tmp:
                with extract_audio(self.catalog, video, tmp, track_index=index, cancel=cancel) as audio:
                    chunks = blocks(audio.path, tmp, self.engine, lang, self.seconds, self.overlap, cancel, progress)
                    segments, warnings = normalize(chunks, audio.track.offset_ms, video.duration_ms)
                if len(video.tracks) > 1:
                    warnings.append(f"Usata traccia audio con indice {index}.")
                result = Transcript(**base, segments=segments, warnings=warnings)
                check_cancel(cancel)
                self.catalog.get_asset(asset.id, asset.version)
                staged = tmp / "result.json"
                staged.write_text(result.model_dump_json(), encoding="utf-8")
                os.replace(staged, target)
                if progress:
                    progress(1.0)
                return result
