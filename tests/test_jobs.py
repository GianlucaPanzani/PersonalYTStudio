from threading import Event
from time import sleep, monotonic
from types import SimpleNamespace
import pytest

from studio.core import Task, Settings, Job, JobRequest, ErrorCode, StudioError, Draft, EditorialResult
from studio.library import Catalog
from studio.jobs import Jobs, Pipeline
from studio.jobs.store import Store


def finish(jobs, uid):
    end = monotonic()+8
    while monotonic()<end:
        job = jobs.status(uid)
        if job.state not in ("queued","running"):
            return job
        sleep(.01)
    pytest.fail("timeout")


@pytest.fixture
def env(tmp_path):
    root = tmp_path/"YT"
    folder = root/"videos/screen"
    folder.mkdir(parents=True)
    file = folder/"a.mp4"
    file.write_bytes(b"clip")
    s = Settings(yt_root=root, cache_base=tmp_path/"cache")
    cat = Catalog(s)
    a = cat.list_children(cat.list_children()[0].id)[0]
    pipeline = Pipeline(s, cat, None, SimpleNamespace(check=lambda:"model"))
    req = JobRequest(asset_id=a.id, version=a.version, task="editorial")
    jobs = Jobs(pipeline)
    yield jobs, req, file
    jobs.close()


def result():
    return Draft(titles=["Test"], summary="Prova", chapters=[])


def test_dedup_cancel(env):
    jobs, req, _ = env
    ready, release = Event(), Event()
    def delayed(req, uid, stage, cancel):
        ready.set()
        release.wait(2)
        return EditorialResult(draft=result()), "a"
    jobs.pipeline.run = delayed
    job = jobs.submit(req)
    assert ready.wait(2)
    assert jobs.submit(req).id == job.id
    with pytest.raises(StudioError):
        jobs.clear()
    other = jobs.submit(req.model_copy(update={"language":"en"}))
    assert jobs.cancel(other.id).state == "cancelled"
    jobs.cancel(job.id)
    release.set()
    jobs.close()
    assert jobs.cancel(job.id).state == "cancelled" and not jobs.status(job.id).result


def test_changed(env):
    jobs, req, file = env
    def changed(*args):
        file.write_bytes(b"different")
        return EditorialResult(draft=result()), "key"
    jobs.pipeline.run = changed
    job = finish(jobs,jobs.submit(req).id)
    assert job.error.code == ErrorCode.ASSET_CHANGED


def test_recovery(tmp_path):
    store = Store(tmp_path)
    store.put(Job(id="x",asset_id="a",version="v",task="editorial",state="running",stage="test"))
    assert Store(tmp_path).get("x").error.code == ErrorCode.INTERRUPTED


def test_cache(env,monkeypatch):
    jobs, req, file = env
    calls=[]
    def speech(*a,**kw):
        calls.append(1)
        return SimpleNamespace(segments=[1])
    jobs.pipeline.speech = SimpleNamespace(transcribe=speech)
    monkeypatch.setattr("studio.jobs.pipeline.probe",lambda *a,**k: SimpleNamespace(duration_ms=30000))
    monkeypatch.setattr("studio.jobs.pipeline.generate",lambda *a: result())
    for _ in range(2):
        job=finish(jobs,jobs.submit(req).id)
        assert job.state=="succeeded",job.error
    assert len(calls)==1
    jobs.clear()
    assert file.read_bytes()==b"clip"
    with pytest.raises(StudioError):
        jobs.status(job.id)


def test_thumbnail(env,monkeypatch):
    from PIL import Image
    from studio.media import Frame
    from studio.thumbnails import propose
    jobs,req,file=env
    video=SimpleNamespace(asset=jobs.pipeline.source(req))
    monkeypatch.setattr("studio.jobs.pipeline.probe",lambda *a,**k:video)
    frame=Frame(0,Image.effect_noise((800,600),80).convert("RGB"))
    monkeypatch.setattr("studio.jobs.pipeline.propose",lambda *a,**k:propose(*a,frames=[frame],**k))
    req.task=Task.THUMBNAILS
    job=finish(jobs,jobs.submit(req).id)
    assert job.state=="succeeded",job.error
    uid=job.result.candidates[0].id
    assert jobs.preview(uid).startswith(b"\xff\xd8")
    with pytest.raises(StudioError):
        jobs.save(uid,"other",req.version)
    saved=jobs.save(uid,req.asset_id,req.version,create_dirs=True)
    jobs.clear()
    assert (jobs.pipeline.catalog.root/saved.relative_path).is_file()


def test_cache_junction(tmp_path):
    import os
    if os.name != "nt":
        pytest.skip("Giunzioni NTFS")
    import _winapi
    from studio.jobs.cache import Cache

    root = tmp_path / "cache"
    cache = Cache(root)
    external = tmp_path / "external"
    external.mkdir()
    (external / "keep").touch()
    (root / "refs").rmdir()
    _winapi.CreateJunction(str(external), str(root / "refs"))
    for action in (cache.clear, lambda: Cache(root), lambda: cache.reference("ref-" + "0"*64)):
        with pytest.raises(StudioError) as err:
            action()
        assert err.value.code == ErrorCode.ACCESS_DENIED
    assert (external / "keep").exists()
