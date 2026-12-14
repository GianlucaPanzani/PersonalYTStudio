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


requires_windows = pytest.mark.skipif(sys.platform != "win32", reason="PowerShell Windows")


def powershell(project, script, *args, cwd, **env):
    return subprocess.run(
        ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "RemoteSigned",
         "-File", str(project / "scripts" / script), *args],
        cwd=cwd, env={**os.environ, **env}, capture_output=True, timeout=180,
    )


@requires_windows
def test_windows_selection_and_missing_root(tmp_path):
    result = powershell(ROOT, "models.ps1", cwd=tmp_path)
    assert result.returncode == 2 and b"Uso" in result.stderr
    result = powershell(ROOT, "start.ps1", cwd=tmp_path)
    assert result.returncode == 2 and b"Uso" in result.stderr


@requires_windows
def test_windows_model_mismatch(tmp_path):
    project = tmp_path / "copia"
    shutil.copytree(ROOT / "scripts", project / "scripts")
    weights = tmp_path / "YTStudio/Models/ggml-small.bin"
    weights.parent.mkdir(parents=True)
    weights.write_bytes(b"keep")
    result = powershell(project, "models.ps1", "whisper", cwd=tmp_path, LOCALAPPDATA=str(tmp_path))
    assert result.returncode != 0 and b"Conservato" in result.stderr
    assert weights.read_bytes() == b"keep"


@requires_windows
@pytest.mark.skipif(not os.getenv("YT_TEST_WHEELS"), reason="Wheel locali facoltative")
def test_windows_setup_offline(tmp_path):
    import json
    project = tmp_path / "Progetto con spazi e città"
    for folder in ("studio", "web", "scripts"):
        shutil.copytree(ROOT / folder, project / folder, ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copyfile(ROOT / "pyproject.toml", project / "pyproject.toml")
    env = dict(PIP_NO_INDEX="1", PIP_FIND_LINKS=Path(os.environ["YT_TEST_WHEELS"]).resolve().as_uri())
    for _ in range(2):
        result = powershell(project, "setup.ps1", "-Python", sys.executable, "-Dev", cwd=tmp_path, **env)
        assert result.returncode == 0, (result.stdout[-500:], result.stderr[-800:])
    (tmp_path / "Raccolta test/Music").mkdir(parents=True)
    result = powershell(project, "start.ps1", "Raccolta test", "-CacheBase", "Dati test",
                        "-WhisperModel", "pesi assenti.bin", "-Doctor", cwd=tmp_path)
    assert result.returncode == 0, result.stderr
    data = json.loads(result.stdout)
    assert data["locations"]["Music"] == "ok" and not data["features"]["speech"]
    assert not (tmp_path / "Dati test").exists()
    assert not (project / "dist").exists()
