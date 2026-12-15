import os
from pathlib import Path
from secrets import token_urlsafe
from tempfile import TemporaryDirectory

from studio.core import ErrorCode, StudioError, Task, Kind, EditorialResult, ThumbnailResult
from studio.editorial.document import export_prompt
from studio.editorial import generate, summarize
from studio.llm import Overview
from studio.library import ThumbnailWriter
from studio.media import probe
from studio.media.runner import check_cancel
from studio.thumbnails import propose, read_reference
from .cache import Cache, digest


class CancellableModel:
    def __init__(self, model, event):
        self.model, self.event = model, event

    def generate(self, *args, **kwargs):
        check_cancel(self.event)
        response = self.model.generate(*args, **kwargs)
        check_cancel(self.event)
        return response


class Pipeline:
    def __init__(self, settings, catalog, speech, model):
        self.settings, self.catalog = settings, catalog
        self.speech, self.model = speech, model
        self.cache = Cache(settings.cache_dir)
        self.writer = ThumbnailWriter(catalog)

    def source(self, req):
        asset = self.catalog.get_asset(req.asset_id, req.version)
        if asset.kind != Kind.VIDEO:
            raise StudioError(ErrorCode.INVALID_INPUT, "Seleziona un video.")
        return asset

    def reference(self, uid):
        if uid.startswith("ref-") and len(uid) == 68:
            return self.cache.reference(uid)
        with self.catalog.open_file(uid) as f:
            return f.read(20_000_001)

    def _overview(self, model, transcript, model_id, tmp, cancel):
        # Indipendente da refresh e dalla sezione richiesta. Non include ID di sessione.
        key = digest([1, self.settings.ollama_model, model_id,
                      transcript.model_dump(exclude={"asset_id", "warnings"})])
        target = self.cache.root / "results" / f"overview-{key}.json"
        if target.is_file() and not target.is_symlink():
            try:
                ids = {s.id for s in transcript.segments}
                return Overview.model_validate_json(target.read_bytes(), context={"ids": ids})
            except (OSError, ValueError):
                pass
        overview = summarize(model, transcript)
        check_cancel(cancel)
        staged = Path(tmp) / "overview.json"
        staged.write_text(overview.model_dump_json(), encoding="utf-8")
        os.replace(staged, target)
        return overview

    def run(self, req, job_id, stage, cancel):
        asset = self.source(req)
        stage("verifica")
        if req.task == Task.PROMPT:
            key = digest(["prompt", job_id])
            with TemporaryDirectory(dir=self.cache.root) as tmp:
                folder = Path(tmp) / "document"
                folder.mkdir()
                result = export_prompt(self, asset, req, job_id, folder, stage, cancel)
                check_cancel(cancel)
                self.source(req)
                os.replace(folder, self.cache.root / "results" / key)
            return result, key
        model = CancellableModel(self.model, cancel)
        refs = [self.reference(uid) for uid in req.reference_ids]
        from hashlib import sha256
        params = req.model_dump(exclude={"asset_id", "refresh", "reference_ids", "screenshots", "person_ids"})
        weights = self.settings.whisper_model
        model_id = None
        if req.task == Task.EDITORIAL or req.prompt:
            try:
                model_id = self.model.check()
            except StudioError:
                if req.task == Task.EDITORIAL:
                    raise
        if req.task == Task.THUMBNAILS:
            params.pop("part")
        key = digest([5 if req.task == Task.EDITORIAL else 4, params, self.catalog.content_hash(asset.id, asset.version, cancel=cancel),
                      [sha256(r).hexdigest() for r in refs], self.settings.ollama_model, model_id,
                      str(weights), weights.stat().st_mtime_ns if weights.is_file() else None,
                      job_id if req.refresh else None])
        check_cancel(cancel)
        target = self.cache.root / "results" / key
        schema = EditorialResult if req.task == Task.EDITORIAL else ThumbnailResult
        if not target.exists():
            with TemporaryDirectory(dir=self.cache.root) as tmp:
                folder = Path(tmp) / "result"
                folder.mkdir()
                stage("analisi")
                video = probe(self.catalog, asset, cancel=cancel)
                if req.task == Task.EDITORIAL:
                    stage("trascrizione")
                    transcript = self.speech.transcribe(
                        asset, language=req.language, cancel=cancel,
                        progress=lambda value: stage("trascrizione", value))
                    check_cancel(cancel)
                    if not transcript.segments:
                        raise StudioError(ErrorCode.NO_SPEECH, "Nessun parlato attendibile.")
                    stage("riassunto")
                    overview = self._overview(model, transcript, model_id, tmp, cancel)
                    draft = generate(model, transcript, video.duration_ms, overview=overview,
                                     part=req.part, stage=stage)
                    result = EditorialResult(draft=draft)
                else:
                    stage("miniature")
                    items = propose(self.catalog, video, job_id, title=req.selected_title or "",
                                    overrides=req.graphic.model_dump(exclude_none=True) if req.graphic else None,
                                    prompt=req.prompt or "", model=model, center=req.center,
                                    references=[read_reference(r) for r in refs],
                                    insert_reference=req.insert_reference, cancel=cancel)
                    for i, item in enumerate(items):
                        check_cancel(cancel)
                        item.preview.save(folder / f"{i}.preview.jpg", quality=90)
                        (folder / f"{i}.jpg").write_bytes(item.jpeg())
                    result = ThumbnailResult(candidates=[item.candidate for item in items])
                (folder / "result.json").write_text(result.model_dump_json(), encoding="utf-8")
                check_cancel(cancel)
                self.source(req)
                os.replace(folder, target)
        result = schema.model_validate_json((target / "result.json").read_bytes())
        for c in getattr(result, "candidates", []):
            c.id, c.job_id, c.asset_id = token_urlsafe(18), job_id, asset.id
            c.preview_url = f"/api/v1/candidates/{c.id}/preview"
        return result, key
