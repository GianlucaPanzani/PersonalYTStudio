"""Crea una distribuzione sorgente dai soli file autorizzati."""
import argparse
import os
from pathlib import Path
import tempfile
import tomllib
import zipfile

ROOT = Path(__file__).resolve().parents[1]
FILES = """
.gitignore
README.md
STATO.md
docs/CONTRATTI.md
docs/COLLAUDO.md
docs/FATTIBILITA.md
docs/README.md
pyproject.toml
scripts/README.md
scripts/check_macos.sh
scripts/windows.ps1
scripts/check_windows.ps1
scripts/models.ps1
scripts/setup.ps1
scripts/start.ps1
scripts/models.sh
scripts/package.py
scripts/requirements.lock
scripts/setup.sh
scripts/start.sh
studio/README.md
studio/__init__.py
studio/__main__.py
studio/api/README.md
studio/api/__init__.py
studio/api/app.py
studio/api/assets.py
studio/api/restarts.py
studio/api/silence.py
studio/api/editorial.py
studio/api/jobs.py
studio/api/references.py
studio/api/status.py
studio/api/thumbnails.py
studio/bootstrap.py
studio/core/README.md
studio/core/__init__.py
studio/core/errors.py
studio/core/schemas.py
studio/core/settings.py
studio/diagnostics.py
studio/editorial/README.md
studio/editorial/__init__.py
studio/editorial/chapters.py
studio/editorial/chunking.py
studio/editorial/formatting.py
studio/editorial/generate.py
studio/editorial/prompt.md
studio/editorial/prompt.py
studio/editorial/document.py
studio/jobs/README.md
studio/jobs/__init__.py
studio/jobs/cache.py
studio/jobs/pipeline.py
studio/jobs/queue.py
studio/jobs/store.py
studio/library/README.md
studio/library/__init__.py
studio/library/catalog.py
studio/library/links.py
studio/library/paths.py
studio/library/windows.py
studio/library/writer.py
studio/library/video_export.py
studio/llm/README.md
studio/llm/__init__.py
studio/llm/client.py
studio/llm/restarts.py
studio/llm/outputs.py
studio/llm/prompts.py
studio/media/README.md
studio/media/__init__.py
studio/media/audio.py
studio/media/frames.py
studio/media/probe.py
studio/media/runner.py
studio/media/silence.py
studio/speech/README.md
studio/speech/__init__.py
studio/speech/normalize.py
studio/speech/service.py
studio/speech/whisper.py
studio/thumbnails/README.md
studio/thumbnails/__init__.py
studio/thumbnails/brief.py
studio/thumbnails/layouts.py
studio/thumbnails/quality.py
studio/thumbnails/references.py
studio/thumbnails/render.py
tests/README.md
tests/conftest.py
tests/windows_samples.ps1
tests/test_api.py
tests/test_browser.py
tests/test_cli.py
tests/test_core.py
tests/test_editorial.py
tests/test_end_to_end.py
tests/test_jobs.py
tests/test_prompt.py
tests/test_library.py
tests/test_llm.py
tests/test_media.py
tests/test_scripts.py
tests/test_speech.py
tests/test_thumbnails.py
web/README.md
web/api.js
web/app.js
web/editorial.js
web/explorer.js
web/index.html
web/mark.svg
web/player.js
web/silence.js
web/styles.css
web/thumbnails.js
""".split()


def package(destination):
    destination.mkdir(parents=True, exist_ok=True)
    version = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["version"]
    label = version.removesuffix(".0")
    output = destination / f"YTStudio_{label}.zip"
    with tempfile.TemporaryDirectory(dir=destination) as folder:
        tmp = Path(folder) / "bundle.zip"
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as archive:
            for name in FILES:
                path = ROOT / name
                if not path.is_file() or path.resolve() != path:
                    raise ValueError(f"File mancante o collegamento non ammesso: {name}")
                archive.write(path, "YTStudio/" + name)
        with zipfile.ZipFile(tmp) as archive:
            if archive.testzip() or len(set(archive.namelist())) != len(FILES):
                raise ValueError("Archivio non valido")
        os.replace(tmp, output)
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=ROOT / "dist")
    print(package(parser.parse_args().out))
