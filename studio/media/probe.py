"""Metadati della prima traccia video reale e di tutte le tracce audio."""
import json
from dataclasses import dataclass
from fractions import Fraction

from studio.core import Asset, ErrorCode, StudioError
from .runner import media_command


@dataclass(frozen=True)
class Track:
    index: int
    offset_ms: int
    codec: str


@dataclass(frozen=True)
class Video:
    asset: Asset
    index: int
    width: int
    height: int
    rotation: int
    duration_ms: int | None
    tracks: tuple[Track, ...]


def parse_probe(asset, data):
    try:
        streams = data["streams"]
        video = next(s for s in streams if s["codec_type"] == "video"
                     and not s.get("disposition", {}).get("attached_pic"))
        fmt = data.get("format", {})
        start = float(video.get("start_time", fmt.get("start_time", 0)))
        length = video.get("duration", fmt.get("duration"))
        duration = None if length in (None, "N/A") else round(float(length) * 1000)
        angle = next((s["rotation"] for s in video.get("side_data_list", []) if "rotation" in s),
                     video.get("tags", {}).get("rotate", 0))
        angle = round(float(angle)) % 360
        ratio = video.get("sample_aspect_ratio", "1:1")
        sar = Fraction(ratio.replace(":", "/")) if ratio not in ("N/A", "0:1") else 1
        w, h = round(video["width"] * sar), video["height"]
        if angle in (90, 270):
            w, h = h, w
        if min(w, h) <= 0 or w * h > 64_000_000:
            raise ValueError
        tracks = tuple(Track(s["index"], round(1000 * (float(s.get("start_time", start)) - start)),
                             s.get("codec_name", "unknown"))
                       for s in streams if s["codec_type"] == "audio")
        return Video(asset, video["index"], w, h, angle, duration, tracks)
    except (ValueError, KeyError, TypeError, StopIteration, ArithmeticError) as exc:
        raise StudioError(ErrorCode.INVALID_INPUT, "Traccia video assente o metadati illeggibili.") from exc


def probe(catalog, asset, *, cancel=None):
    raw = media_command(catalog, asset, probe=True, cancel=cancel,
                        after=["-show_streams", "-show_format", "-of", "json"])
    return parse_probe(asset, json.loads(raw))
