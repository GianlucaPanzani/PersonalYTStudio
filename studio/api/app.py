import secrets
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from studio.core import Error, ErrorCode, StudioError
from . import assets, editorial, jobs, references, restarts, silence, status, thumbnails

PREFIX = "/api/v1"
HOST = "127.0.0.1:8765"
ORIGIN = "http://" + HOST
STATUS = {"NOT_FOUND":404, "ASSET_CHANGED":409, "TARGET_EXISTS":409, "BUSY":409,
          "ACCESS_DENIED":403, "TOO_LARGE":413, "MODEL_UNAVAILABLE":503, "INTERNAL":500}


def failure(code, message, status_code):
    err = Error(code=code, message=message, retryable=False)
    return JSONResponse(err.model_dump(mode="json"), status_code=status_code)


def create_app(catalog, queue, health, *, lifespan=None):
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan)
    app.state.catalog, app.state.jobs, app.state.health = catalog, queue, health
    app.state.token = secrets.token_urlsafe(32)

    @app.middleware("http")
    async def local_only(request: Request, call_next):
        h = request.headers
        changing = request.method not in ("GET", "HEAD")
        if (h.get("host") != HOST or h.get("origin", ORIGIN) != ORIGIN
                or h.get("sec-fetch-site") not in (None, "none", "same-origin")
                or changing and (h.get("origin") != ORIGIN or not secrets.compare_digest(
                    h.get("x-studio-token", "").encode(), app.state.token.encode()))):
            return failure(ErrorCode.ACCESS_DENIED, "Richiesta non autorizzata.", 403)
        if changing:
            length = h.get("content-length", "0")
            limit = 20_100_000 if request.url.path == PREFIX+"/references" else 1_000_000
            if (h.get("transfer-encoding") or not length.isascii() or not length.isdigit()
                    or len(length)>10 or int(length)>limit):
                return failure(ErrorCode.TOO_LARGE, "Richiesta troppo grande o senza dimensione.", 413)
        response = await call_next(request)
        response.headers.update({"X-Content-Type-Options":"nosniff", "Cache-Control":"no-store",
                                 "Cross-Origin-Resource-Policy":"same-origin",
                                 "Content-Security-Policy":"default-src 'self'; img-src 'self' blob:; frame-ancestors 'none'; object-src 'none'"})
        return response

    @app.exception_handler(StudioError)
    async def studio_error(request, exc):
        return JSONResponse(Error.model_validate(exc).model_dump(mode="json"),
                            status_code=STATUS.get(exc.code, 422))

    @app.exception_handler(RequestValidationError)
    async def invalid(request, exc):
        return failure(ErrorCode.INVALID_INPUT, "Controlla i dati inseriti.", 422)

    @app.exception_handler(HTTPException)
    async def http_error(request, exc):
        return failure(ErrorCode.NOT_FOUND if exc.status_code == 404 else ErrorCode.INVALID_INPUT,
                       "Risorsa o richiesta non valida.", exc.status_code)

    @app.exception_handler(Exception)
    async def unexpected(request, exc):
        return failure(ErrorCode.INTERNAL, "Errore del servizio locale.", 500)

    for module in (status, assets, references, jobs, editorial, thumbnails, silence, restarts):
        app.include_router(module.router, prefix=PREFIX)
    return app
