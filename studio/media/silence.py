import re
from math import ceil

from studio.core import ErrorCode, StudioError
from .runner import media_command


def parse_silences(log: str, duration: float) -> list[tuple[float, float]]:
    pattern = r"(silence_start|silence_end):\s*([-+]?\d*\.?\d+(?:[eE][-+]?\d+)?)"
    matches = re.finditer(pattern, log)

    silences = []
    current_start = None

    for match in matches:
        label = match.group(1)
        timestamp = max(0.0, min(duration, float(match.group(2))))

        if label == "silence_start":
            current_start = timestamp
        elif label == "silence_end" and current_start is not None:
            if timestamp > current_start:
                silences.append((current_start, timestamp))
            current_start = None

    if current_start is not None and current_start < duration:
        silences.append((current_start, duration))

    return silences


def cut_plan(silences: list[tuple[float, float]], duration: float, margin: float, *, minimum_cut=0.05) -> dict:
    cuts = []
    removed_duration = 0.0
    for start, end in silences:
        cut_start = start + margin if start > 0 else 0.0
        cut_end = end - margin if end < duration else duration
        if cut_end - cut_start >= minimum_cut or (cut_start == 0 and cut_end == duration):
            cuts.append((cut_start, cut_end))
            removed_duration += cut_end - cut_start

    keep = []
    current_pos = 0.0
    for cut_start, cut_end in cuts:
        if cut_start > current_pos:
            keep.append((current_pos, cut_start))
        current_pos = cut_end
    if current_pos < duration:
        keep.append((current_pos, duration))
    return {"cuts": cuts, "keep": keep, "removed": removed_duration}


def explicit_plan(cuts, duration):
    valid = []
    for s, e in sorted(cuts):
        if not (0 <= s < e <= duration + 0.1 and s < duration):
            raise StudioError(ErrorCode.INVALID_INPUT, "Taglio fuori durata.")
        valid.append([s, min(e, duration)])
    merged = []
    for s, e in valid:
        if not merged or s > merged[-1][1]:
            merged.append([s, e])
        else:
            merged[-1][1] = max(merged[-1][1], e)
    return cut_plan(merged, duration, 0, minimum_cut=0)


def audio_filter(video) -> str:
    offset_ms = video.tracks[0].offset_ms
    duration_s = video.duration_ms / 1000.0

    filters = ["asetpts=PTS-STARTPTS"]

    if offset_ms > 0:
        filters.append(f"adelay={offset_ms}:all=1")
    elif offset_ms < 0:
        filters.append(f"atrim=start={-offset_ms / 1000},asetpts=PTS-STARTPTS")

    filters.append(f"apad,atrim=duration={duration_s}")

    return ",".join(filters)


def waveform(video, catalog, folder):
    if not video.tracks or not video.duration_ms:
        return []

    path = folder / "wave.raw"

    media_command(
        catalog,
        video.asset,
        after=[
            "-map", f"0:{video.tracks[0].index}",
            "-af", audio_filter(video),
            "-ac", "1",
            "-ar", "8000",
            "-f", "u8",
            str(path)
        ],
        timeout=600
    )

    peaks = []
    n = max(400, ceil(video.duration_ms * 8 / 60000))

    with open(path, "rb") as stream:
        while chunk := stream.read(n):
            peaks.append(max(max(chunk) - 128, 128 - min(chunk)))

    return {"peaks": peaks, "step": n / 8000}


def analyze(video, catalog, threshold, minimum, margin):
    if not video.duration_ms or video.duration_ms <= 0 or not video.tracks:
        raise StudioError(ErrorCode.INVALID_INPUT, "Durata non valida o tracce assenti")

    duration = video.duration_ms / 1000.0
    t = video.tracks[0]
    log_lines = []

    def callback(data: bytes):
        for line in data.decode('utf-8', errors='ignore').splitlines():
            if "silence_" in line:
                log_lines.append(line)

    media_command(
        catalog,
        video.asset,
        before=["-v", "info", "-nostats"],
        after=[
            "-map", f"0:{t.index}",
            "-af", f"{audio_filter(video)},silencedetect=noise={threshold}dB:d={minimum}",
            "-f", "null", "-"
        ],
        timeout=3600,
        on_stderr=callback
    )

    log = "\n".join(log_lines)
    return cut_plan(parse_silences(log, duration), duration, margin)



def edit_graph(video, keep) -> str:
    filters = []
    for i, (start, end) in enumerate(keep):
        filters.append(
            f"[0:{video.index}]setpts=PTS-STARTPTS,trim=start={start}:end={end},"
            f"setpts=PTS-STARTPTS[v{i}]"
        )
        filters.append(
            f"[0:{video.tracks[0].index}]{audio_filter(video)},atrim=start={start}:end={end},"
            f"asetpts=PTS-STARTPTS[a{i}]"
        )
    inputs = "".join(f"[v{i}][a{i}]" for i in range(len(keep)))
    filters.append(f"{inputs}concat=n={len(keep)}:v=1:a=1[v][a]")
    return ";".join(filters)


ENCODING = [
    "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
    "-c:a", "aac", "-b:a", "192k", "-movflags", "faststart",
]


def estimate_size(video, catalog, keep, folder):
    total = sum(end - start for start, end in keep)
    if total <= 0:
        return 0

    duration = video.duration_ms / 1000
    length = min(8, duration)
    offset = (duration - length) / 2
    sample = folder / "sample.mp4"

    media_command(
        catalog, video.asset,
        before=["-ss", str(offset)],
        after=["-t", str(length), "-map", f"0:{video.index}", "-map", f"0:{video.tracks[0].index}", *ENCODING, str(sample)],
        timeout=90
    )

    return round(sample.stat().st_size * total / length)


def render(video, catalog, keep, folder):
    if not keep:
        raise StudioError(ErrorCode.INVALID_INPUT, "Nessun segmento da esportare.")

    graph_path = folder / "graph.txt"
    output_path = folder / "montaggio.mp4"
    if not video.tracks:
        media_command(catalog, video.asset, timeout=14400, after=["-map", f"0:{video.index}", *ENCODING, str(output_path)])
        return output_path
    graph_path.write_text(edit_graph(video, keep), encoding="utf-8")
    media_command(
        catalog, video.asset, timeout=14400,
        after=[
            "-/filter_complex", graph_path, "-map", "[v]", "-map", "[a]",
            *ENCODING, output_path
        ]
    )
    return output_path
