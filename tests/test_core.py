import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from studio.core import (
    Asset, Draft, Error, ErrorCode, Job, JobRequest, Segment, Settings,
    StudioError, Transcript,
)

SOURCE = dict(asset_id="v1", version="rev1")
JOB = dict(**SOURCE, id="j1", task="editorial", stage="test")


@pytest.fixture
def example():
    doc = Path(__file__).resolve().parents[1] / "docs" / "CONTRATTI.md"
    return json.loads(doc.read_text(encoding="utf-8").split("```json")[1].split("```")[0])


def test_contract(example):
    asset = Asset.model_validate(example["asset"])
    transcript = Transcript(**SOURCE, language="it", model="small", segments=example["segments"])
    draft = Draft.model_validate(example["draft"])
    assert transcript.segments[-1].end_ms == asset.duration_ms
    assert [s.id for s in transcript.segments] == [c.segment_id for c in draft.chapters]
    job = Job(**JOB, state="succeeded", result={"draft": draft}, progress=1)
    assert Job.model_validate_json(job.model_dump_json()) == job


def test_cache(tmp_path, monkeypatch):
    monkeypatch.setattr("studio.core.settings.sys.platform", "darwin")
    root = tmp_path / "raccolta è"
    root.mkdir()
    assert Settings(yt_root=root).cache_base == (Path.home() / "Library/Caches/YTStudio").resolve()
    cache = tmp_path / "cache"
    a = Settings(yt_root=str(root), cache_base=cache)
    other = tmp_path / "altra"
    other.mkdir()
    b = Settings(yt_root=other, cache_base=cache)
    assert a.cache_dir != b.cache_dir
    assert a.language == "it" and a.ollama_model == "qwen3:4b"
    assert not cache.exists()
    with pytest.raises(ValidationError):
        Settings(yt_root=root, cache_base=root)


def test_invalid_root(tmp_path, monkeypatch):
    target = tmp_path / "inesistente"
    for path in (target, Path(__file__), tmp_path):
        monkeypatch.setattr("studio.core.settings.os.access", lambda *args: False)
        with pytest.raises(StudioError) as err:
            Settings(yt_root=path)
        assert err.value.code == ErrorCode.ROOT_INVALID
    assert not target.exists()


@pytest.mark.parametrize("url", ["https://example.org", "http://localhost.example",
                                 "http://localhost@external.com", "http://127.0.0.1/api"])
def test_remote(tmp_path, url):
    with pytest.raises(ValidationError):
        Settings(yt_root=tmp_path, ollama_url=url)


@pytest.mark.parametrize("path", ["/etc", "../test", "a/../b", "C:/file"])
def test_invalid_path(path):
    with pytest.raises(ValidationError):
        Asset(id="x", version="v", relative_path=path, kind="video")


@pytest.mark.parametrize("start,end", [(-1, 1), (10, 5), (1, 1), (False, 1), (1.2, 3)])
def test_invalid_interval(start, end):
    with pytest.raises(ValidationError):
        Segment(id="s", start_ms=start, end_ms=end, text="esempio")


@pytest.mark.parametrize("change", [{"id": "s1"}, {"start_ms": 100}])
def test_bad_transcript(example, change):
    example["segments"][1].update(change)
    with pytest.raises(ValidationError):
        Transcript(**SOURCE, language="it", model="small", segments=example["segments"])


@pytest.mark.parametrize("values", [dict(state="failed"), dict(state="succeeded"),
                                    dict(state="running", progress=1.1)])
def test_invalid_state(values):
    with pytest.raises(ValidationError):
        Job(**JOB, **values)


def test_failed_job():
    exc = StudioError(ErrorCode.INTERRUPTED, "Lavoro interrotto", retryable=True)
    job = Job(**JOB, state="failed", error=Error.model_validate(exc))
    assert job.error.retryable and job.error.code.value == "INTERRUPTED"


def test_candidate():
    request = JobRequest(**SOURCE, task="thumbnails")
    candidate = dict(**SOURCE, id="c1", job_id="j1", frame_ms=0, layout="A",
                     headline="", preview_url="/api/v1/candidates/c1/preview")
    data = dict(**JOB, state="succeeded", result={"candidates": [candidate]})
    with pytest.raises(ValidationError):
        Job(**data)
    data["task"] = request.task
    assert Job(**data).result.candidates[0].id == "c1"
    candidate["asset_id"] = "v2"
    with pytest.raises(ValidationError):
        Job(**data)


def test_windows_defaults(tmp_path, monkeypatch):
    monkeypatch.setattr("studio.core.settings.sys.platform", "win32")
    root = tmp_path / "YT"
    root.mkdir()
    base = tmp_path / "Dati utente è"
    monkeypatch.setenv("LOCALAPPDATA", str(base))
    settings = Settings(yt_root=root)
    assert settings.cache_base == base / "YTStudio/Cache"
    assert settings.whisper_model == base / "YTStudio/Models/ggml-small.bin"
    monkeypatch.delenv("LOCALAPPDATA")
    assert Settings(yt_root=root).cache_base == (Path.home() / "AppData/Local/YTStudio/Cache").resolve()
