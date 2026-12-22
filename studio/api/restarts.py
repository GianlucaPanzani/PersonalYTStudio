import re
from difflib import SequenceMatcher

from fastapi import APIRouter, Request
from studio.core import ErrorCode, Kind, StudioError
from studio.core.schemas import Source

router = APIRouter()


def restart_reason(first, second):
    words1 = re.findall(r"\w+", first.casefold())
    words2 = re.findall(r"\w+", second.casefold())

    if len(words1) >= 3 and len(words2) >= 3:
        if SequenceMatcher(None, words1, words2).ratio() >= 0.8:
            return "Ripetizione"

        if words1[:3] == words2[:3]:
            return "Frase ricominciata"

    if len(words1) >= 2 and len(words2) >= 2:
        if words1[:2] == words2[:2]:
            text_joined = " ".join(words1)
            trigger_phrases = ["no aspetta", "scusate", "rifaccio", "ricomincio"]
            if any(phrase in text_joined for phrase in trigger_phrases):
                return "Frase ricominciata"

    return None


def internal_restart(segment):
    tokens = list(re.finditer(r"\w+", segment.text))
    words = [t.group().casefold() for t in tokens]

    for i in range(3, len(words) - 2):
        pattern = words[i:i+3]
        if words[0:3] == pattern:
            duration = segment.end_ms - segment.start_ms
            estimated_end_ms = segment.start_ms + (duration * i / len(words))

            start_offset = tokens[i].start()

            return {
                "start": segment.start_ms / 1000,
                "end": estimated_end_ms / 1000,
                "before": segment.text[:start_offset],
                "after": segment.text[start_offset:],
                "reason": "Ripetizione · tempi stimati"
            }

    return None


@router.post("/assets/{uid}/restarts")
def restarts(uid: str, options: Source, request: Request):
    if options.asset_id != uid:
        raise StudioError(ErrorCode.INVALID_INPUT, "L'ID dell'asset non corrisponde.")

    catalog = request.app.state.catalog
    asset = catalog.get_asset(uid, options.version)

    if asset.kind != Kind.VIDEO:
        raise StudioError(ErrorCode.INVALID_INPUT, "Seleziona un video.")

    segments = request.app.state.jobs.pipeline.speech.transcribe(asset).segments
    results = []

    for index, a in enumerate(segments):
        b = segments[index + 1] if index + 1 < len(segments) else None
        if b and b.start_ms - a.end_ms <= 6000:
            reason = restart_reason(a.text, b.text)
            if reason:
                results.append({
                    "start": a.start_ms / 1000, "end": a.end_ms / 1000,
                    "before": a.text, "after": b.text, "reason": reason,
                    "resume": b.start_ms / 1000,
                })
                continue
        proposal = internal_restart(a)
        if proposal:
            results.append(proposal)
    return results
