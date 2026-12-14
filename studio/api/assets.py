import mimetypes
import os
import re
from fastapi import APIRouter, Query, Request, Response
from fastapi.responses import StreamingResponse
from studio.core import ErrorCode, StudioError, Kind
from studio.media import probe

router = APIRouter()


@router.get("/assets")
def listing(request: Request, parent_id: str | None = None, offset: int = Query(0, ge=0),
            limit: int = Query(100, ge=1, le=500)):
    catalog = request.app.state.catalog
    missing = []
    if parent_id is None:
        roots = catalog.refresh()
        items = [r.asset for r in roots if r.asset]
        missing = [r for r in roots if r.error]
    else:
        items = catalog.list_children(parent_id)
    page = []
    for asset in items[offset:offset+limit]:
        if asset.kind == Kind.LINK:
            page.append({**asset.model_dump(), "href": catalog.link_url(asset)})
        else:
            page.append(asset)
    return {"items": page, "total": len(items), "missing": missing}


@router.get("/assets/{uid}")
def detail(uid: str, request: Request):
    catalog = request.app.state.catalog
    asset = catalog.get_asset(uid)
    if asset.kind == Kind.VIDEO:
        video = probe(catalog, asset)
        return asset.model_copy(update={"duration_ms":video.duration_ms, "width":video.width,
                                        "height":video.height})
    return asset


class AssetStream(StreamingResponse):
    """Chiude il generatore anche quando il browser interrompe la risposta."""

    def __init__(self, chunks, **options):
        self.chunks = chunks
        super().__init__(chunks, **options)

    async def stream_response(self, send):
        try:
            await super().stream_response(send)
        finally:
            self.chunks.close()


def bounds(header, size):
    if header is None:
        return 0, size
    match = re.fullmatch(r"bytes=([0-9]{0,20})-([0-9]{0,20})", header.strip())
    if not match or not any(match.groups()):
        return None
    a, b = match.groups()
    start = int(a) if a else max(0, size-int(b))
    end = min(size, int(b)+1) if a and b else size
    return (start, end) if start < end else None


@router.api_route("/assets/{uid}/content", methods=["GET", "HEAD"])
def content(uid: str, request: Request):
    catalog = request.app.state.catalog
    asset = catalog.get_asset(uid)
    if asset.kind not in (Kind.AUDIO, Kind.IMAGE, Kind.VIDEO):
        raise StudioError(ErrorCode.INVALID_INPUT, "Formato non riproducibile.")
    with catalog.open_file(uid, asset.version) as stream:
        size = os.fstat(stream.fileno()).st_size
    header = request.headers.get("range")
    span = bounds(header, size)
    headers = {"Accept-Ranges":"bytes"}
    if span is None:
        headers["Content-Range"] = f"bytes */{size}"
        return Response(status_code=416, headers=headers)
    start, end = span
    headers["Content-Length"] = str(end-start)
    if header is not None:
        headers["Content-Range"] = f"bytes {start}-{end-1}/{size}"
    options = dict(status_code=206 if header is not None else 200, headers=headers,
                   media_type=mimetypes.guess_type(asset.relative_path)[0] or "application/octet-stream")
    if request.method == "HEAD":
        return Response(**options)

    def chunks():
        with catalog.open_file(uid, asset.version) as stream:
            stream.seek(start)
            remaining = end-start
            while remaining:
                data = stream.read(min(remaining, 256*1024))
                if not data:
                    break
                remaining -= len(data)
                yield data
    return AssetStream(chunks(), **options)
