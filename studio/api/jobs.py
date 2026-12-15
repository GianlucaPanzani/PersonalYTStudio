from fastapi import APIRouter, Request, Response
from studio.core import JobRequest, Job

router = APIRouter()


@router.post("/jobs", status_code=202)
def submit(body: JobRequest, request: Request) -> Job:
    return request.app.state.jobs.submit(body)


@router.get("/jobs/{uid}")
def status(uid: str, request: Request) -> Job:
    return request.app.state.jobs.status(uid)


@router.get("/jobs/{uid}/prompt")
def prompt(uid: str, request: Request):
    return {"text": request.app.state.jobs.document(uid).decode("utf-8")}


@router.get("/jobs/{uid}/pdf")
def pdf(uid: str, request: Request):
    return Response(request.app.state.jobs.document(uid, pdf=True), media_type="application/pdf",
                    headers={"Content-Disposition": 'attachment; filename="prompt.pdf"'})


@router.post("/jobs/{uid}/cancel")
def cancel(uid: str, request: Request) -> Job:
    return request.app.state.jobs.cancel(uid)
