from dataclasses import dataclass
from secrets import token_urlsafe
from PIL import Image, ImageChops, ImageStat

from studio.core import Candidate, ErrorCode, StudioError
from studio.llm import Graphic
from studio.media import best_frames
from .brief import interpret
from .quality import encode, usable
from .references import from_catalog, read_reference
from .render import TextTooLong, render


@dataclass
class Proposal:
    candidate: Candidate
    preview: Image.Image
    sources: list
    brief: Graphic
    references: list
    center: tuple
    font_path: str | None

    def jpeg(self):
        image, _ = render(self.candidate.layout, self.sources, self.brief, self.references,
                          self.center, full=True, font_path=self.font_path)
        return encode(image)

    def save(self, writer, video_asset, **options):
        if (video_asset.id, video_asset.version) != (self.candidate.asset_id, self.candidate.version):
            raise StudioError(ErrorCode.ASSET_CHANGED, "Miniatura associata a un altro video.")
        return writer.save(video_asset, self.jpeg(), **options)


def propose(catalog, video, job_id, *, frames=None, references=(), insert_reference=False,
            title="", prompt="", model=None, brief=None, overrides=None, center=(.5, .5), font_path=None, cancel=None):
    if len(center) != 2 or not all(0 <= n <= 1 for n in center):
        raise StudioError(ErrorCode.INVALID_INPUT, "Centro di ritaglio fuori intervallo.")
    catalog.get_asset(video.asset.id, video.asset.version)
    warnings = []
    if brief is None:
        brief, warnings = interpret(title, prompt, model)
    if overrides:
        brief = Graphic(**{**brief.model_dump(), **overrides})
    if frames is None:
        frames = best_frames(catalog, video, cancel=cancel)
    frames = [f for f in frames if usable(f.image)]
    if not frames:
        raise StudioError(ErrorCode.INVALID_INPUT, "Scegli un fotogramma più nitido e luminoso.")
    refs = list(references)
    if insert_reference and not refs:
        raise StudioError(ErrorCode.INVALID_INPUT, "Seleziona prima una foto.")
    primary = frames[0]
    sources = [primary.image]
    if insert_reference:
        sources.append(refs[0].image)
    else:
        for other in frames[1:]:
            diff = ImageChops.difference(primary.image.resize((32, 18)), other.image.resize((32, 18)))
            if sum(ImageStat.Stat(diff).mean) >= 24:
                sources.append(other.image)
                break
    if len(sources) == 1:
        warnings.append("Manca un secondo fotogramma distinto per la vista affiancata.")
    proposals = []
    for layout in ("A", "B", "C"):
        if layout == "B" and len(sources) == 1:
            continue
        current = brief.model_copy()
        if layout == "C" and len(current.headline.split()) > 3:
            keyword = max(current.headline.split(), key=len)
            current.headline = keyword
        try:
            preview, notes = render(layout, sources, current, refs, center, font_path=font_path)
        except TextTooLong:
            warnings.append(f"Variante {layout} omessa. Accorcia la scritta.")
            continue
        uid = token_urlsafe(16)
        candidate = Candidate(id=uid, job_id=job_id, asset_id=video.asset.id,
                              version=video.asset.version, frame_ms=primary.time_ms, layout=layout,
                              headline=current.headline, preview_url=f"/api/v1/candidates/{uid}/preview",
                              warnings=notes)
        proposals.append(Proposal(candidate, preview, sources, current, refs, center, font_path))
    if not proposals:
        raise StudioError(ErrorCode.INVALID_INPUT, "Testo troppo lungo per le anteprime.")
    for item in proposals:
        item.candidate.warnings.extend(warnings)
    return proposals


__all__ = ["Proposal", "propose", "interpret", "from_catalog", "read_reference"]
