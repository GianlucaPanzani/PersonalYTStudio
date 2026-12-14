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
