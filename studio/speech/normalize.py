"""Unisce blocchi temporizzati senza aggiungere due volte il ritardo audio."""
import re
from studio.core import Segment

NOISE = re.compile(r"^[\s♪♫🎵]*(?:[\[(](?:musica|music|silenzio|silence|applause|applausi|blank_audio|inaudible)[\])])?[\s♪♫🎵.]*$", re.I)


def normalize(blocks, offset_ms, duration_ms):
    segments = []
    warnings = set()
    for origin, length, rows in blocks:
        for row in rows:
            try:
                a, b = row["offsets"]["from"], row["offsets"]["to"]
                text = row["text"]
                if type(a) is not int or type(b) is not int or not isinstance(text, str) or a < 0 or b <= a:
                    raise ValueError
            except (TypeError, KeyError, ValueError):
                warnings.add("Segmenti con dati non validi esclusi.")
                continue
            text = text.strip()
            if NOISE.fullmatch(text) or not any(c.isalpha() for c in text):
                continue
            start = max(0, origin + offset_ms + a)
            end = origin + offset_ms + min(b, length)
            if duration_ms is not None:
                end = min(end, duration_ms)
            if end <= start:
                warnings.add("Segmenti fuori durata esclusi.")
                continue
            if segments and start < segments[-1].end_ms:
                last = segments[-1]
                warnings.add("Sovrapposizioni temporali corrette.")
                if text.casefold() == last.text.casefold():
                    last.end_ms = max(last.end_ms, end)
                    continue
                start = last.end_ms
                if end <= start:
                    continue
                old, new = last.text.split(), text.split()
                for n in range(min(len(old), len(new)), 1, -1):
                    if [s.casefold() for s in old[-n:]] == [s.casefold() for s in new[:n]]:
                        text = " ".join(new[n:])
                        break
                if not text:
                    continue
            segments.append(Segment(id=f"s{len(segments)+1}", start_ms=start, end_ms=end, text=text))
    if not segments:
        warnings.add("Nessun parlato attendibile. Non generare una bozza automatica.")
    return segments, sorted(warnings)
