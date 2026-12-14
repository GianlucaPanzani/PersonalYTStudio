import re

from studio.core import Draft
from studio.llm import Plan, Titles
from .chapters import build_chapters
from .chunking import prepare
from .formatting import clean_titles

FEW = "Sono disponibili meno di cinque titoli distinti."


def join_summary(points):
    sentences = []
    for item in points:
        text = " ".join(item.text.split())
        if text and text[-1] not in ".!?…:;":
            text += "."
        if text and text not in sentences:
            sentences.append(text)
    return " ".join(sentences)


def generate(model, transcript, duration_ms):
    data = prepare(transcript, model)
    plan = model.generate(Plan, data, language=transcript.language)
    chapters, warnings = build_chapters(plan.chapters, transcript.segments, duration_ms)
    titles = clean_titles(plan.titles)
    summary = join_summary(plan.summary)
    warnings += review(transcript, [*titles, summary, *(c.label for c in chapters)])
    return Draft(titles=titles, summary=summary, chapters=chapters,
                 warnings=transcript.warnings + warnings + ([FEW] if len(titles) < 5 else []))


def regenerate_titles(model, transcript, draft):
    data = prepare(transcript, model)
    titles = clean_titles(model.generate(Titles, data, language=transcript.language).titles)
    warnings = [w for w in draft.warnings if w != FEW]
    if len(titles) < 5:
        warnings.append(FEW)
    warnings += review(transcript, titles)
    return draft.model_copy(deep=True, update={"titles": titles, "warnings": warnings})


def review(transcript, texts):
    """Segnala termini potenzialmente nuovi senza giudicare la verità della frase."""
    original = " ".join(s.text for s in transcript.segments).casefold()
    known = set(re.findall(r"\w+", original))
    words = re.findall(r"\w+", " ".join(texts))
    new = sorted({w for w in words if w.casefold() not in known and
                  (len(w) >= 6 or w.isupper() or any(c.isdigit() for c in w))})
    return ["Verifica i termini assenti dal parlato: " + ", ".join(new[:12])] if new else []
