from fastapi import APIRouter, Request
from studio.core import StudioError, ErrorCode

router = APIRouter()


@router.get("/health")
def health(request: Request):
    return {"token": request.app.state.token, "components": request.app.state.health()}


@router.delete("/cache")
def clear(request: Request, confirm: bool = False):
    if not confirm:
        raise StudioError(ErrorCode.INVALID_INPUT, "Conferma la pulizia della cache.")
    request.app.state.jobs.clear()
    return {"cleared": True}
