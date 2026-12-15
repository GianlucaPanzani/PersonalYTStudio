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
    folder = root/"Videos/Screen"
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
    monkeypatch.setattr(jobs.pipeline, "_overview", lambda *a: None)
    monkeypatch.setattr("studio.jobs.pipeline.generate",lambda *a, **kw: result())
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


def test_overview_reused_for_partial_jobs(env, monkeypatch):
    from studio.core import Transcript
    from studio.llm import Overview, Titles, Description, Selection

    jobs, req, _ = env
    calls = []
    transcript = Transcript(asset_id=req.asset_id, version=req.version, language="it", model="small",
                            segments=[dict(id="s1", start_ms=0, end_ms=8000, text="Guida video")])

    def generate(schema, data, **kwargs):
        calls.append(schema)
        point = dict(segment_id="s1", text="Guida video")
        output = {Overview: dict(topic="Video", goal="Guida", points=[point], conclusion=""),
                  Titles: dict(titles=[point]), Description: dict(summary=[point]),
                  Selection: dict(chapters=[])}
        return schema.model_validate(output[schema], context={"ids": {"s1"}})

    jobs.pipeline.model.generate = generate
    jobs.pipeline.speech = SimpleNamespace(transcribe=lambda *a, **kw: transcript)
    monkeypatch.setattr("studio.jobs.pipeline.probe", lambda *a, **kw: SimpleNamespace(duration_ms=60000))

    def submit(part):
        request = req.model_copy(update={"part": part, "refresh": True})
        complete = finish(jobs, jobs.submit(request).id)
        assert complete.state == "succeeded", complete.error
        return complete.result.draft

    submit(None)
    assert calls == [Overview, Titles, Description, Selection]
    calls.clear()
    assert submit("description").summary == "Guida video."
    assert submit("titles").titles == ["Guida video"]
    submit("chapters")
    assert calls == [Description, Titles, Selection]
    transcript.segments[0].text = "Nuova registrazione"
    submit("titles")
    assert calls[-2:] == [Overview, Titles]
    jobs.clear()
    assert not list((jobs.pipeline.cache.root / "results").iterdir())


@pytest.mark.parametrize("with_images", [True, False])
def test_document(env, monkeypatch, with_images):
    from io import BytesIO
    from PIL import Image
    from studio.api import create_app
    from studio.api.app import ORIGIN
    from fastapi.testclient import TestClient
    from studio.core import Segment, Transcript

    jobs, req, _ = env
    jobs.pipeline.model = None
    transcript = Transcript(asset_id=req.asset_id, version=req.version, model="test", language="it",
                            segments=[Segment(id="t", start_ms=1000, end_ms=2500, text="È <test> & caffè")])
    jobs.pipeline.speech = SimpleNamespace(transcribe=lambda *a, **kw: transcript)
    monkeypatch.setattr("studio.editorial.document.probe", lambda *a, **kw: SimpleNamespace(duration_ms=50000))
    times = []

    def frame(catalog, video, ms, **kwargs):
        times.append(ms)
        return SimpleNamespace(image=Image.new("RGB", (320, 180), (len(times), 4, 6)))

    monkeypatch.setattr("studio.editorial.document.frame_at", frame)
    buf = BytesIO()
    Image.new("RGB", (80, 120)).save(buf, "PNG")
    refs = [jobs.upload(buf.getvalue())] if with_images else []
    request = JobRequest(asset_id=req.asset_id, version=req.version, task="prompt",
                         screenshots=with_images, reference_ids=refs, person_ids=refs)
    job = finish(jobs, jobs.submit(request).id)
    assert job.state == "succeeded", job.error
    assert job.result.image_count == (6 if with_images else 0)
    assert [t // 10000 for t in times] == (list(range(5)) if with_images else [])
    client = TestClient(create_app(jobs.pipeline.catalog, jobs, dict), base_url=ORIGIN)
    path = "/api/v1/jobs/" + job.result.document_id
    text = client.get(path + "/prompt").json()["text"]
    assert "[00:01] È <test> & caffè" in text
    assert ("Persona da rappresentare" in text) == with_images
    pdf = client.get(path + "/pdf")
    assert pdf.headers["content-type"] == "application/pdf"
    assert pdf.content.startswith(b"%PDF") and pdf.content.count(b"/Subtype /Image") == job.result.image_count
    jobs.clear()
    assert client.get(path + "/pdf").status_code == 404
