from studio.core import Chapter, ErrorCode, StudioError


def validate_chapters(chapters, duration_ms):
    if not chapters:
        return
    starts = [c.start_ms for c in chapters]
    ends = starts[1:] + [duration_ms]
    if (not duration_ms or starts[0] != 0 or len(starts) < 3
            or any(t % 1000 or end - t < 10000 for t, end in zip(starts, ends))
            or any(len(c.label.splitlines()) != 1 for c in chapters)):
        raise StudioError(ErrorCode.INVALID_INPUT, "Servono almeno tre capitoli da 10 secondi, dal tempo 00:00.")


def build_chapters(proposals, segments, duration_ms):
    if not duration_ms or duration_ms < 30000:
        return [], ["Durata ignota o inferiore a 30 secondi. Capitoli omessi."]
    times = {s.id: s.start_ms for s in segments}
    if any(p.segment_id not in times for p in proposals):
        raise StudioError(ErrorCode.INVALID_INPUT, "Riferimento a un segmento inesistente.")
    # Le pause lunghe sono segnali di possibili cambi di argomento.
    # Per evitare di frammentare un monologo, integrare solo gruppi distinti.
    starts = [segments[0]] if segments else []
    starts.extend(b for a, b in zip(segments, segments[1:])
                  if b.start_ms - a.end_ms >= 10000 and duration_ms - b.start_ms >= 10000)
    inferred = False
    labels = {p.segment_id: " ".join(p.text.split()) for p in proposals}
    if 3 <= len(starts) <= 30:
        for seg in starts:
            if seg.id not in labels:
                excerpt = " ".join(seg.text.split())
                if len(excerpt) > 85:
                    excerpt = excerpt[:84].rsplit(" ", 1)[0] + "…"
                labels[seg.id] = excerpt
                inferred = True
    result = []
    for sid in sorted(labels, key=times.get):
        start = times[sid] // 1000 * 1000
        if start >= duration_ms:
            continue
        if not result:
            start = 0
        elif start - result[-1].start_ms < 10000 or duration_ms - start < 10000:
            continue
        result.append(Chapter(segment_id=sid, start_ms=start, label=labels[sid]))
    if len(result) < 3:
        return [], ["Meno di tre sezioni distinte di durata sufficiente. Capitoli omessi."]
    validate_chapters(result, duration_ms)
    return result, (["Alcuni capitoli derivano da pause di almeno 10 secondi. Controlla gli estratti."]
                    if inferred else [])
