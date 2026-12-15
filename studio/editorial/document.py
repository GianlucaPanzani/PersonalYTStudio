"""Esportazione locale del prompt, con immagini in appendice."""
from pathlib import Path
from secrets import randbelow
from xml.sax.saxutils import escape

import reportlab
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Image, PageBreak, Paragraph, SimpleDocTemplate

from studio.core import ErrorCode, PromptResult, StudioError
from studio.media import frame_at, probe
from studio.media.runner import check_cancel
from studio.thumbnails import read_reference
from .prompt import compose, timestamp


def screenshots(catalog, video, cancel):
    if not video.duration_ms:
        raise StudioError(ErrorCode.INVALID_INPUT, "Durata sconosciuta. Disattiva i fotogrammi.")
    for i in range(5):
        start = i * video.duration_ms // 5
        end = (i + 1) * video.duration_ms // 5
        choice = start + randbelow(max(1, end - start))
        for ms in dict.fromkeys((choice, start, 0)):
            try:
                frame = frame_at(catalog, video, ms, cancel=cancel)
            except StudioError as exc:
                if exc.code != ErrorCode.NOT_FOUND:
                    raise
                continue
            yield f"Fotogramma {i+1} · {timestamp(ms)}", frame.image
            break
        else:
            raise StudioError(ErrorCode.NOT_FOUND, "Fotogrammi non disponibili. Disattiva l’opzione.")


def render_pdf(target, text, images, cancel):
    fonts = Path(reportlab.__file__).parent / "fonts"
    for name, file in (("Studio", "Vera.ttf"), ("StudioBold", "VeraBd.ttf")):
        if name not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont(name, str(fonts / file)))
    body = ParagraphStyle("body", fontName="Studio", fontSize=10, leading=15,
                          textColor="#203046", spaceAfter=6)
    heading = ParagraphStyle("heading", parent=body, fontName="StudioBold", fontSize=14,
                             leading=19, spaceBefore=9, textColor="#14625d", keepWithNext=True)
    doc = SimpleDocTemplate(str(target), pagesize=A4, title="Prompt YouTube",
                            leftMargin=45, rightMargin=45, topMargin=46, bottomMargin=46)
    story = []
    for line in text.splitlines():
        if line.strip():
            title = line.startswith(("# ", "## "))
            story.append(Paragraph(escape(line.lstrip("# ") if title else line),
                                   heading if title else body))
    for i, (caption, path, size) in enumerate(images):
        if i % 2 == 0:
            story.append(PageBreak())
        width, height = size
        scale = min(490 / width, 310 / height, 1)
        story.extend([Paragraph(escape(caption), heading),
                      Image(str(path), width * scale, height * scale, lazy=2)])

    def footer(canvas, document):
        check_cancel(cancel)
        canvas.setFont("Studio", 9)
        canvas.setFillColor("#557080")
        canvas.drawString(51, 24, "YT Studio   /   Prompt YouTube")
        canvas.drawRightString(A4[0] - 51, 24, str(document.page))

    doc.build(story, onFirstPage=footer, onLaterPages=footer)


def export_prompt(pipeline, asset, req, job_id, folder, stage, cancel):
    stage("analisi")
    video = probe(pipeline.catalog, asset, cancel=cancel)
    stage("trascrizione", 0.0)
    transcript = pipeline.speech.transcribe(
        asset, language=req.language, cancel=cancel,
        progress=lambda value: stage("trascrizione", value))
    if not transcript.segments:
        raise StudioError(ErrorCode.NO_SPEECH, "Nessun parlato attendibile.")
    images = []

    def attach(caption, image):
        check_cancel(cancel)
        path = folder.parent / f"{len(images)}.jpg"
        image.thumbnail((1600, 1600))
        image.save(path, quality=90)
        images.append((caption, path, image.size))

    if req.screenshots or req.reference_ids:
        stage("immagini")
    if req.screenshots:
        for caption, image in screenshots(pipeline.catalog, video, cancel):
            attach(caption, image)
    for i, uid in enumerate(req.reference_ids, 1):
        role = "Persona da rappresentare" if uid in req.person_ids else "Ispirazione"
        attach(f"Riferimento {i} · {role}", read_reference(pipeline.reference(uid)).image)
    stage("documento")
    text = compose(transcript, video.duration_ms, req.prompt, [item[0] for item in images])
    (folder / "prompt.txt").write_text(text, encoding="utf-8", newline="\n")
    render_pdf(folder / "prompt.pdf", text, images, cancel)
    return PromptResult(document_id=job_id, image_count=len(images))
