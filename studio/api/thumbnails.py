from fastapi import APIRouter, Request, Response
from pydantic import BaseModel, ConfigDict
from studio.core import Asset

router = APIRouter()


class Save(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    asset_id: str
    version: str
    expected_target_version: str | None = None
    create_dirs: bool = False


@router.get("/candidates/{uid}/preview")
def preview(uid: str, request: Request):
    return Response(request.app.state.jobs.preview(uid), media_type="image/jpeg")


@router.post("/candidates/{uid}/save")
def save(uid: str, body: Save, request: Request) -> Asset:
    return request.app.state.jobs.save(uid, **body.model_dump())
