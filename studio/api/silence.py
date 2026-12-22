import os
from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi import APIRouter, Request
from fastapi.responses import FileResponse
from pydantic import Field

from studio.core import ErrorCode, Kind, StudioError
from studio.core.schemas import Contract, Text
from studio.library.paths import directory
from studio.library.video_export import export_target, publish_video
from studio.media import probe
from studio.media.silence import analyze, estimate_size, explicit_plan, render, waveform

router = APIRouter()


class SilenceOptions(Contract):
    version: Text
    cuts: list[tuple[float, float]] | None = Field(None, max_length=5000)
    threshold: float = Field(-35, ge=-80, le=-5)
    minimum: float = Field(0.6, ge=0.1, le=10)
    margin: float = Field(0.15, ge=0, le=2)


def plan_for(uid, options, request):
    catalog = request.app.state.catalog
    asset = catalog.get_asset(uid, options.version)
    if asset.kind != Kind.VIDEO:
        raise StudioError(ErrorCode.INVALID_INPUT, "Seleziona un video.")
    video = probe(catalog, asset)
    if options.cuts is not None:
        if not video.duration_ms or video.duration_ms <= 0:
            raise StudioError(ErrorCode.INVALID_INPUT, "Durata video non valida.")
        if len(options.cuts) > 0 and not video.tracks:
            raise StudioError(ErrorCode.INVALID_INPUT, "Video senza tracce per elaborare tagli.")
        return video, explicit_plan(options.cuts, video.duration_ms / 1000)
    plan = analyze(video, catalog, options.threshold, options.minimum, options.margin)
    return video, plan


class TemporaryVideo(FileResponse):
    def __init__(self, path, tmp):
        self.tmp = tmp
        super().__init__(path, media_type="video/mp4", filename="montaggio.mp4")

    async def __call__(self, scope, receive, send):
        try:
            await super().__call__(scope, receive, send)
        finally:
            self.tmp.cleanup()


@router.post("/assets/{uid}/waveform")
def audio_levels(uid: str, options: SilenceOptions, request: Request):
    catalog = request.app.state.catalog
    asset = catalog.get_asset(uid, options.version)
    if asset.kind != Kind.VIDEO:
        raise StudioError(ErrorCode.INVALID_INPUT, "Seleziona un video.")
    with TemporaryDirectory(dir=request.app.state.jobs.pipeline.cache.root) as tmp:
        return waveform(probe(catalog, asset), catalog, Path(tmp))


@router.post("/assets/{uid}/silence")
def silence(uid: str, options: SilenceOptions, request: Request):
    video, plan = plan_for(uid, options, request)
    plan["duration"] = sum(end - start for start, end in plan["keep"])
    plan["estimated_bytes"] = None
    if video.tracks and plan["keep"] and (plan["cuts"] or options.cuts is not None):
        try:
            with TemporaryDirectory(dir=request.app.state.jobs.pipeline.cache.root) as tmp:
                plan["estimated_bytes"] = estimate_size(
                    video, request.app.state.catalog, plan["keep"], Path(tmp)
                )
        except (StudioError, OSError):
            # Una stima non disponibile non deve impedire l'anteprima.
            pass
    return plan


@router.post("/assets/{uid}/silence/export")
def silence_export(uid: str, options: SilenceOptions, request: Request):
    video, plan = plan_for(uid, options, request)
    if not plan["keep"] or (options.cuts is None and not plan["cuts"]):
        raise StudioError(ErrorCode.INVALID_INPUT, "Nessun taglio esportabile.")

    tmp = TemporaryDirectory(dir=request.app.state.jobs.pipeline.cache.root)
    try:
        path = render(video, request.app.state.catalog, plan["keep"], Path(tmp.name))
        return TemporaryVideo(path, tmp)
    except BaseException:
        tmp.cleanup()
        raise



class SaveOptions(SilenceOptions):
    folder: str
    filename: str


@router.post("/assets/{uid}/silence/save")
def save_video(uid: str, options: SaveOptions, request: Request):
    catalog = request.app.state.catalog
    folder, name = export_target(options.folder, options.filename)
    catalog.get_asset(uid, options.version)
    with directory(catalog.root, folder, create=True, video_export=True) as fd:
        if any(os.path.normcase(entry) == os.path.normcase(name) for entry in os.listdir(fd)):
            raise StudioError(ErrorCode.TARGET_EXISTS, "File già presente. Cambia nome.")
        video, plan = plan_for(uid, options, request)
        if not plan["keep"] or (options.cuts is None and not plan["cuts"]):
            raise StudioError(ErrorCode.INVALID_INPUT, "Nessun taglio esportabile.")
        with TemporaryDirectory(dir=request.app.state.jobs.pipeline.cache.root) as tmp:
            path = render(video, catalog, plan["keep"], Path(tmp))
            publish_video(fd, name, path)
            return {"relative_path": f"{folder}/{name}", "size": path.stat().st_size}
