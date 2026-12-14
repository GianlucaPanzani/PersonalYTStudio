"""Blocchi interi e riduzione delle sintesi mantenendo gli ID di origine."""
import json
from studio.core import ErrorCode, StudioError
from studio.llm import Summary


def chunks(rows, budget=4900):
    group, size = [], 0
    for row in rows:
        cost = len(json.dumps(row, ensure_ascii=False, separators=(",", ":")).encode()) + 1
        if cost > budget:
            raise StudioError(ErrorCode.INVALID_INPUT, "Segmento troppo lungo. Suddividerlo prima della sintesi.")
        if size + cost > budget:
            yield group
            group, size = [], 0
        group.append(row)
        size += cost
    if group:
        yield group


def prepare(transcript, model):
    rows = [{"segment_id": s.id, "text": s.text} for s in transcript.segments]
    if not rows:
        raise StudioError(ErrorCode.NO_SPEECH, "Nessun parlato. Inserisci una trascrizione.")
    order = {s.id: i for i, s in enumerate(transcript.segments)}
    for _ in range(10):
        groups = list(chunks(rows))
        if len(groups) == 1:
            return {"segments": rows}
        reduced = []
        for group in groups:
            result = model.generate(Summary, {"segments": group}, language=transcript.language)
            reduced.extend(p.model_dump() for p in result.points)
        rows = sorted(reduced, key=lambda p: order[p["segment_id"]])
        if len(list(chunks(rows))) >= len(groups):
            raise StudioError(ErrorCode.INVALID_INPUT, "La sintesi non riduce abbastanza il testo.")
    raise StudioError(ErrorCode.INVALID_INPUT, "Trascrizione troppo estesa.")


def chapter_data(transcript, overview, duration_ms):
    """Privilegia gli inizi degli argomenti e copri anche la fine del filmato."""
    segments = transcript.segments
    positions = {s.id: i for i, s in enumerate(segments)}
    priority = [0, *(positions[p.segment_id] for p in overview.points)]
    priority.extend(i for i in range(1, len(segments))
                    if segments[i].start_ms - segments[i-1].end_ms >= 10000)
    # Aggiungere estratti distribuiti lungo la registrazione, anche senza pause.
    priority.extend(round(i * (len(segments)-1) / 29) for i in range(30))
    data = {"overview": overview.model_dump(exclude={"points"}),
            "topics": [p.text for p in overview.points], "duration_ms": duration_ms, "segments": []}
    budget = 5200 - len(json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode())
    for i in dict.fromkeys(priority):
        segment = segments[i]
        row = {"segment_id": segment.id, "start_ms": segment.start_ms, "text": segment.text[:90]}
        cost = len(json.dumps(row, ensure_ascii=False, separators=(",", ":")).encode()) + 1
        if cost <= budget:
            data["segments"].append(row)
            budget -= cost
        if len(data["segments"]) == 30 or budget < 50:
            break
    data["segments"].sort(key=lambda row: row["start_ms"])
    return data
