import re

from studio.core import Draft, ErrorCode, StudioError
from studio.llm import Description, Overview, Selection, Titles
from .chapters import build_chapters
from .chunking import chapter_data, prepare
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


def summarize(model, transcript):
    data = prepare(transcript, model)
    return model.generate(Overview, data, language=transcript.language)


def generate(model, transcript, duration_ms, *, overview=None, part=None, stage=None):
    if overview is None:
        overview = summarize(model, transcript)
    data = overview.model_dump()
    data["segments"] = data.pop("points")
    titles, description, chapters = [], "", []
    warnings = list(transcript.warnings)
    if part in (None, "titles"):
        if stage:
            stage("titoli")
        titles = clean_titles(model.generate(Titles, data, language=transcript.language).titles)
        if not titles:
            raise StudioError(ErrorCode.INVALID_INPUT, "Nessun titolo valido. Riprova la generazione.")
        if len(titles) < 5:
            warnings.append(FEW)
    if part in (None, "description"):
        if stage:
            stage("descrizione")
        description = join_summary(model.generate(Description, data, language=transcript.language).summary)
    if part in (None, "chapters"):
        if stage:
            stage("capitoli")
        proposals = []
        if duration_ms and duration_ms >= 30000:
            timeline = chapter_data(transcript, overview, duration_ms)
            proposals = model.generate(Selection, timeline, language=transcript.language).chapters
        chapters, notes = build_chapters(proposals, transcript.segments, duration_ms)
        warnings.extend(notes)
    warnings += review(transcript, [*titles, description, *(c.label for c in chapters)])
    return Draft(titles=titles, summary=description, chapters=chapters, warnings=warnings)


def regenerate_titles(model, transcript, draft):
    update = generate(model, transcript, None, part="titles")
    warnings = [w for w in draft.warnings if w != FEW]
    warnings.extend(w for w in update.warnings if w not in warnings)
    return draft.model_copy(deep=True, update={"titles": update.titles, "warnings": warnings})


def review(transcript, texts):
    """Segnala termini potenzialmente nuovi senza giudicare la verità della frase."""
    original = " ".join(s.text for s in transcript.segments).casefold()
    known = set(re.findall(r"\w+", original))
    words = re.findall(r"\w+", " ".join(texts))
    new = sorted({w for w in words if w.casefold() not in known and
                  (len(w) >= 6 or w.isupper() or any(c.isdigit() for c in w))})
    return ["Verifica i termini assenti dal parlato: " + ", ".join(new[:12])] if new else []
