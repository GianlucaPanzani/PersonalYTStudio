from pathlib import Path
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
"""Composizione del servizio e rilascio delle risorse."""
from contextlib import asynccontextmanager, ExitStack
from .api import create_app
from .diagnostics import inspect
from .jobs import Jobs, Pipeline
from .library import Catalog
from .llm import Ollama
from .speech import SpeechService


def build_app(settings):
    catalog = Catalog(settings)
    resources = ExitStack()
    try:
        model = resources.enter_context(Ollama(settings))
        speech = SpeechService(settings, catalog)
        jobs = Jobs(Pipeline(settings, catalog, speech, model))
        resources.callback(jobs.close)

        @asynccontextmanager
        async def lifespan(app):
            with resources:
                yield

        def health():
            return inspect(settings, catalog)

        app = create_app(catalog, jobs, health, lifespan=lifespan)
        assets = Path(__file__).parent / "web"
        if not assets.is_dir():
            assets = Path(__file__).parent.parent / "web"
        app.mount("/ui", StaticFiles(directory=assets), name="ui")

        @app.get("/")
        def index():
            return FileResponse(assets / "index.html")
        return app
    except BaseException:
        resources.close()
        raise
