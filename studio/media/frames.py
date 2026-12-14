"""Campionamento e selezione a risoluzione ridotta."""
from dataclasses import dataclass
from io import BytesIO

from PIL import Image, ImageChops, ImageFilter, ImageStat

from studio.core import ErrorCode, StudioError
from .runner import media_command


@dataclass
class Frame:
    time_ms: int
    image: Image.Image


def frame_at(catalog, video, time_ms, *, preview=False, cancel=None):
    if time_ms < 0 or (video.duration_ms is not None and time_ms >= video.duration_ms):
        raise StudioError(ErrorCode.INVALID_INPUT, "Tempo fuori dal video.")
    factor = min(1, 320 / max(video.width, video.height)) if preview else 1
    w, h = (max(1, round(n * factor)) for n in (video.width, video.height))
    raw = media_command(catalog, video.asset, cancel=cancel,
                        before=["-ss", f"{time_ms / 1000:.3f}"],
                        after=["-map", f"0:{video.index}", "-frames:v", "1", "-vf",
                               f"scale={w}:{h},setsar=1", "-c:v", "png", "-f", "image2pipe", "-"])
    if not raw:
        raise StudioError(ErrorCode.NOT_FOUND, "Nessun fotogramma al tempo richiesto.")
    with Image.open(BytesIO(raw)) as im:
        return Frame(time_ms, im.convert("RGB"))


def best_frames(catalog, video, *, samples=12, limit=3, cancel=None):
    if not video.duration_ms or not 1 <= samples <= 100 or not 1 <= limit <= 12:
        raise StudioError(ErrorCode.INVALID_INPUT, "Durata o parametri di campionamento non validi.")
    ranked = []
    for i in range(samples):
        ms = video.duration_ms * (2 * i + 1) // (2 * samples)
        try:
            image = frame_at(catalog, video, ms, preview=True, cancel=cancel).image
        except StudioError as exc:
            if exc.code != ErrorCode.NOT_FOUND:
                raise
            continue
        gray = image.convert("L")
        light = ImageStat.Stat(gray).mean[0]
        if light < 14 or min(gray.size) < 4:
            continue
        edges = gray.filter(ImageFilter.FIND_EDGES).crop((1, 1, gray.width - 1, gray.height - 1))
        detail = ImageStat.Stat(edges).rms[0]
        if detail >= 6:
            ranked.append((detail - abs(light - 128) / 20, ms, image.resize((32, 18))))
    chosen = []
    for _, ms, thumb in sorted(ranked, key=lambda row: -row[0]):
        if any(sum(ImageStat.Stat(ImageChops.difference(thumb, t)).mean) < 24 for _, t in chosen):
            continue
        chosen.append((ms, thumb))
        if len(chosen) == limit:
            break
    return [frame_at(catalog, video, ms, cancel=cancel) for ms, _ in chosen]
