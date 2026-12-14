"""Verifica integrata su una copia temporanea, con modelli locali espliciti."""
import hashlib
import os
import shutil
import time
from pathlib import Path

import pytest
from PIL import Image

from studio.core import ErrorCode, JobRequest, Settings, StudioError
from studio.editorial import clipboard, intervals
from studio.jobs import Jobs, Pipeline
from studio.library import Catalog
from studio.llm import Ollama
from studio.media import probe
from studio.speech import SpeechService


def file_hash(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def execute(queue, request):
    start = previous = time.monotonic()
    job = queue.submit(request)
    stages = {}
    while job.state in ("running", "queued"):
        time.sleep(.1)
        now = time.monotonic()
        stages[job.stage] = stages.get(job.stage, 0) + now-previous
        previous = now
        assert now-start < 7200
        job = queue.status(job.id)
    print(request.task, round(time.monotonic()-start, 2),
          {k: round(v, 2) for k, v in stages.items()}, flush=True)
    return job


@pytest.mark.skipif(not os.getenv("YT_E2E_VIDEO"), reason="Filmato e modelli locali facoltativi")
def test_local_pipeline(tmp_path):
    original = Path(os.environ["YT_E2E_VIDEO"])
    initial = file_hash(original)
    root = tmp_path / "YT"
    folder = root / "videos/screen"
    folder.mkdir(parents=True)
    path = folder / ("Prova.01" + original.suffix)
    shutil.copyfile(original, path)
    settings = Settings(yt_root=root, cache_base=tmp_path/"cache",
                        whisper_model=os.environ["YT_TEST_MODEL"])
    catalog = Catalog(settings)
    asset = catalog.list_children(catalog.list_children()[0].id)[0]
    duration = probe(catalog, asset).duration_ms
    request = JobRequest(asset_id=asset.id, version=asset.version, task="editorial")
    with Ollama(settings) as model:
        jobs = Jobs(Pipeline(settings, catalog, SpeechService(settings, catalog), model))
        try:
            cold = execute(jobs, request)
            assert cold.state == "succeeded", cold.error
            warm = execute(jobs, request)
            assert warm.result == cold.result
            draft = cold.result.draft
            assert draft.titles and draft.summary.strip()
            print(draft.model_dump_json(), flush=True)
            pasted = clipboard(draft, duration)
            times = intervals(draft, duration)
            if times:
                assert "\n\n00:00 " in pasted and len(times) >= 3
                assert all(end-start >= 10000 for start, end, _ in times)
            if os.getenv("YT_E2E_STARTS"):
                expected = list(map(int, os.environ["YT_E2E_STARTS"].split(",")))
                assert len(times) == len(expected)
                assert all(abs(t[0]-s*1000) <= 2000 for t, s in zip(times, expected))
            thumb = JobRequest(asset_id=asset.id, version=asset.version,
                               task="thumbnails", selected_title="Guida video")
            for _ in range(2):
                job = execute(jobs, thumb)
                assert job.state == "succeeded", job.error
            uid = job.result.candidates[0].id
            assert jobs.preview(uid).startswith(b"\xff\xd8")
            saved = jobs.save(uid, asset.id, asset.version, create_dirs=True)
            assert saved.relative_path == "images/miniatures/Prova.01.jpg"
            with Image.open(root / saved.relative_path) as jpg:
                assert jpg.format == "JPEG" and jpg.size == (3840, 2160)
                jpg.load()
            with pytest.raises(StudioError) as err:
                jobs.save(uid, asset.id, asset.version)
            assert err.value.code == ErrorCode.TARGET_EXISTS
            print("Cache bytes",sum(p.stat().st_size for p in settings.cache_dir.rglob("*") if p.is_file()))
            jobs.clear()
            assert (root / saved.relative_path).is_file()
            assert initial == file_hash(path) == file_hash(original)
        finally:
            jobs.close()


def test_silent_video(tmp_path):
    import subprocess
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        pytest.skip("Richiede FFmpeg e ffprobe")
    folder = tmp_path / "YT/videos/screen"
    folder.mkdir(parents=True)
    file = folder / "Senza audio.mp4"
    subprocess.run(["ffmpeg","-v","error","-f","lavfi","-i","testsrc2=s=640x360:r=2:d=3",
                    "-an","-c:v","mpeg4",str(file)], check=True)
    initial = file_hash(file)
    settings = Settings(yt_root=tmp_path/"YT", cache_base=tmp_path/"cache")
    catalog = Catalog(settings)
    asset = catalog.list_children(catalog.list_children()[0].id)[0]

    class NoInference:
        def check(self):
            return "test"
        def generate(self, *args, **kwargs):
            pytest.fail("Nessuna inferenza attesa")

    jobs = Jobs(Pipeline(settings, catalog, SpeechService(settings,catalog),NoInference()))
    try:
        for task in ("editorial","thumbnails"):
            req = JobRequest(asset_id=asset.id,version=asset.version,task=task)
            for _ in range(2):
                job = execute(jobs,req)
                if task == "editorial":
                    assert job.state == "failed" and job.error.code == ErrorCode.NO_SPEECH
                else:
                    assert job.state == "succeeded"
                    assert jobs.preview(job.result.candidates[0].id)
        assert not list(settings.cache_dir.rglob("*.wav"))
        assert initial == file_hash(file)
    finally:
        jobs.close()


def test_pause_preserves_offsets(tmp_path):
    import wave
    from threading import Event
    from studio.speech.service import blocks
    from studio.speech.normalize import normalize

    class Decoder:
        def decode(self, path, language, cancel):
            return [{"text":"voce", "offsets":{"from":0,"to":1000}}]

    path=tmp_path/"sample.wav"
    with wave.open(str(path),"wb") as stream:
        stream.setparams((1,2,16000,0,"NONE",""))
        voice=b"\xff\x02"*16000
        stream.writeframes(voice+bytes(32000*5)+voice)
    regions=blocks(path,tmp_path,Decoder(),"it",600,2,Event())
    segments,_=normalize(regions,500,8000)
    assert [s.start_ms for s in segments]==[500,6500]


def test_hash_cancel(tmp_path):
    from threading import Event
    folder = tmp_path/"YT/music"
    folder.mkdir(parents=True)
    (folder/"a.mp3").write_bytes(b"sample")
    cat=Catalog(Settings(yt_root=tmp_path/"YT"))
    asset=cat.list_children(cat.list_children()[0].id)[0]
    flag=Event()
    flag.set()
    with pytest.raises(StudioError) as err:
        cat.content_hash(asset.id,cancel=flag)
    assert err.value.code == ErrorCode.INTERRUPTED
