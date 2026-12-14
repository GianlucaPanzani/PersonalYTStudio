from fastapi import APIRouter, Request, UploadFile
from studio.core import ErrorCode, StudioError

router = APIRouter()


@router.post("/references", status_code=201)
def upload(request: Request, file: UploadFile):
    data = file.file.read(20_000_001)
    if len(data)>20_000_000:
        raise StudioError(ErrorCode.TOO_LARGE, "Massimo 20 MB per immagine.")
    return {"id":request.app.state.jobs.upload(data)}
