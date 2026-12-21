from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi import APIRouter, Request
from fastapi.responses import FileResponse
from pydantic import Field

from studio.core import ErrorCode, Kind, StudioError
from studio.core.schemas import Contract, Text
from studio.media import probe
from studio.media.silence import analyze, render

router = APIRouter()


class SilenceOptions(Contract):
    version: Text
    threshold: float = Field(-35, ge=-80, le=-5)
    minimum: float = Field(0.6, ge=0.1, le=10)
    margin: float = Field(0.15, ge=0, le=2)


def plan_for(uid, options, request):
    catalog = request.app.state.catalog
    asset = catalog.get_asset(uid, options.version)
    if asset.kind != Kind.VIDEO:
        raise StudioError(ErrorCode.INVALID_INPUT, "Seleziona un video.")
    video = probe(catalog, asset)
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


@router.post("/assets/{uid}/silence")
def silence(uid: str, options: SilenceOptions, request: Request):
    return plan_for(uid, options, request)[1]


@router.post("/assets/{uid}/silence/export")
def silence_export(uid: str, options: SilenceOptions, request: Request):
    video, plan = plan_for(uid, options, request)
    if not plan["cuts"] or not plan["keep"]:
        raise StudioError(ErrorCode.INVALID_INPUT, "Nessun taglio esportabile.")

    tmp = TemporaryDirectory(dir=request.app.state.jobs.pipeline.cache.root)
    try:
        path = render(video, request.app.state.catalog, plan["keep"], Path(tmp.name))
        return TemporaryVideo(path, tmp)
    except BaseException:
        tmp.cleanup()
        raise
