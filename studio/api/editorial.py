from fastapi import APIRouter
from pydantic import BaseModel, Field
from studio.core import Draft, ErrorCode, StudioError
from studio.editorial import clipboard, intervals

router = APIRouter()


class Validation(BaseModel):
    draft: Draft
    duration_ms: int | None = Field(default=None, gt=0, strict=True)


@router.post("/draft/validate")
def validate(body: Validation):
    draft = body.draft
    if any(len(t)>100 or len(t.splitlines())>1 or set(t)&set("<>") for t in draft.titles):
        raise StudioError(ErrorCode.INVALID_INPUT, "Controlla la lunghezza e i caratteri dei titoli.")
    return {"clipboard":clipboard(draft, body.duration_ms), "intervals":intervals(draft, body.duration_ms)}
