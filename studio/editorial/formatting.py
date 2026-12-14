import re
from studio.core import Draft, ErrorCode, StudioError
from .chapters import validate_chapters


def timestamp(ms):
    h, rem = divmod(ms // 1000, 3600)
    m, s = divmod(rem, 60)
    return (f"{h:02d}:" if h else "") + f"{m:02d}:{s:02d}"


def clean_titles(proposals):
    result, seen = [], set()
    for proposal in proposals:
        text = " ".join(proposal.text.split())
        key = re.sub(r"[\W_]", "", text.casefold())
        if key and key not in seen and len(text) <= 100 and not set("<>") & set(text):
            result.append(text)
            seen.add(key)
    return result[:5]


def intervals(draft, duration_ms):
    validate_chapters(draft.chapters, duration_ms)
    ends = [c.start_ms for c in draft.chapters[1:]] + [duration_ms]
    return [(c.start_ms, end, c.label) for c, end in zip(draft.chapters, ends)]


def clipboard(draft: Draft, duration_ms):
    lines = [f"{timestamp(start)} {label}" for start, _, label in intervals(draft, duration_ms)]
    summary = draft.summary.replace("\r\n", "\n").replace("\r", "\n").strip()
    text = "\n\n".join(filter(None, [summary, "\n".join(lines)]))
    if len(text) > 5000 or set("<>") & set(text):
        raise StudioError(ErrorCode.INVALID_INPUT, "Descrizione troppo lunga o caratteri non ammessi.")
    return text
