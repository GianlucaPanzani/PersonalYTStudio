from fastapi import APIRouter, Request
from studio.core import JobRequest, Job

router = APIRouter()


@router.post("/jobs", status_code=202)
def submit(body: JobRequest, request: Request) -> Job:
    return request.app.state.jobs.submit(body)


@router.get("/jobs/{uid}")
def status(uid: str, request: Request) -> Job:
    return request.app.state.jobs.status(uid)


@router.post("/jobs/{uid}/cancel")
def cancel(uid: str, request: Request) -> Job:
    return request.app.state.jobs.cancel(uid)
