import os
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

import pytest

ROOT = Path(__file__).resolve().parents[1]
requires_bash = pytest.mark.skipif(
    os.name != "posix" or not shutil.which("bash"),
    reason="Gli script Bash richiedono un ambiente POSIX con Bash.",
)


@requires_bash
def test_shell_syntax():
    for path in (ROOT / "scripts").glob("*.sh"):
        subprocess.run(["bash", "-n", str(path)], check=True)


@pytest.mark.skipif(os.getenv("YT_TEST_PACKAGE") != "1", reason="Esportazione ZIP facoltativa.")
def test_package(tmp_path):
    project = tmp_path / "Cartella con spazi"
    shutil.copytree(ROOT, project, ignore=shutil.ignore_patterns(
        ".venv", ".cache", "build", "dist", "*.egg-info", "__pycache__", ".pytest_cache", ".git",
        "models", "*.bin", "*.mp4", "*.sqlite3"))
    for name in (".env", "tests/prova.mp4", "web/privato.js", "studio/jobs.sqlite3"):
        (project / name).write_text("private", encoding="utf-8")
    subprocess.run([sys.executable, str(project/"scripts/package.py")], check=True)
    with zipfile.ZipFile(next((project/"dist").glob("*.zip"))) as archive:
        assert archive.testzip() is None
        assert {"YTStudio/web/index.html", "YTStudio/scripts/setup.sh",
                "YTStudio/scripts/requirements.lock"}.issubset(archive.namelist())
        assert not any(name.endswith((".env", ".mp4", "privato.js", ".sqlite3", ".bin"))
                       for name in archive.namelist())


@requires_bash
def test_models_require_selection(tmp_path):
    project = tmp_path / "project"
    (project / "scripts").mkdir(parents=True)
    (project / ".venv/bin").mkdir(parents=True)
    (project / ".venv/bin/python").symlink_to(sys.executable)
    path = shutil.copy(ROOT / "scripts/models.sh", project / "scripts")
    result = subprocess.run(["bash", path], env={**os.environ,"HOME":str(tmp_path)},capture_output=True)
    assert result.returncode == 2 and b"Uso" in result.stderr
    assert not (tmp_path / ".local").exists()
