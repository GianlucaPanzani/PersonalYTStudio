import shutil
import subprocess
import sys
import wave
from threading import Event

import pytest

from studio.core import ErrorCode, Settings, StudioError
from studio.library import Catalog
from studio.media import best_frames, extract_audio, frame_at, probe
from studio.media.probe import parse_probe
from studio.media.runner import run


@pytest.fixture
def make_video(tmp_path):
    if not all(shutil.which(x) for x in ("ffmpeg", "ffprobe")):
        pytest.skip("Installare FFmpeg con ffprobe")
    folder = tmp_path / "YT/Videos/Screen"
    folder.mkdir(parents=True)
    cat = Catalog(Settings(yt_root=tmp_path / "YT"))

    def make(source="testsrc=size=160x90:rate=10:duration=2", *, audio=False, rotate=False):
        path = folder / "Prova caffè 01.mp4"
        args = ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", source]
        if audio:
            args += ["-itsoffset", "0.5", "-f", "lavfi", "-i", "sine=duration=1",
                     "-c:a", "alac"]
        subprocess.run(args + ["-c:v", "mpeg4", "-q:v", "2", str(path)], check=True)
        if rotate:
            dest = tmp_path / "turned.mp4"
            subprocess.run(["ffmpeg", "-v", "error", "-display_rotation:v:0", "90", "-i", str(path), "-c", "copy",
                            str(dest)], check=True)
            dest.replace(path)
        root = cat.list_children()[0]
        asset = cat.list_children(root.id)[0]
        return cat, probe(cat, asset)
    return make


def test_audio(make_video, tmp_path):
    cat, video = make_video(audio=True)
    assert video.duration_ms == 2000 and video.tracks[0].offset_ms == 500
    with extract_audio(cat, video, tmp_path / "cache") as audio:
        with wave.open(str(audio.path)) as wav:
            assert wav.getparams()[:4] == (1, 2, 16000, 16000)
    assert not audio.path.exists()


def test_color_and_silent(make_video, tmp_path):
    cat, video = make_video("color=red:s=160x90:r=10:d=1[r];color=blue:s=160x90:r=10:d=1[b];[r][b]concat=n=2")
    assert frame_at(cat, video, 0).image.getpixel((0, 0))[0] > 230
    assert frame_at(cat, video, 1900).image.getpixel((0, 0))[2] > 230
    with pytest.raises(StudioError) as err:
        with extract_audio(cat, video, tmp_path):
            pytest.fail()
    assert err.value.code == ErrorCode.NO_SPEECH


def test_rotation(make_video):
    cat, video = make_video(rotate=True)
    assert (video.width, video.height) == (90, 160)
    assert frame_at(cat, video, 0).image.size == (90, 160)


def test_sampling(make_video):
    cat, video = make_video("testsrc=s=160x90:r=1:d=1,setsar=2,loop=loop=3:size=1:start=0")
    picks = best_frames(cat, video, samples=3)
    assert len(picks) == 1 and picks[0].image.size == (320, 90)


def test_black(make_video):
    cat, video = make_video("color=black:s=160x90:d=1")
    assert not best_frames(cat, video, samples=2)


def test_unknown_duration():
    info = parse_probe(None, {"streams": [dict(index=0, codec_type="video", width=10, height=10)]})
    assert info.duration_ms is None


def test_control():
    flag = Event()
    flag.set()
    with pytest.raises(StudioError):
        run(["unavailable"], cancel=flag)
    with pytest.raises(StudioError) as err:
        run([sys.executable, "-c", "import time; time.sleep(2)"], timeout=.05)
    assert err.value.code == ErrorCode.INTERRUPTED


def test_playlist(tmp_path):
    root = tmp_path / "Videos/Uploaded"
    root.mkdir(parents=True)
    (root / "fake.mp4").write_text("#EXTM3U\n#EXT-X-TARGETDURATION:10\n#EXTINF:10,\nhttp://invalid.local/x.ts\n")
    cat = Catalog(Settings(yt_root=tmp_path))
    with pytest.raises(StudioError):
        probe(cat, cat.list_children(cat.list_children()[0].id)[0])


def test_media_release(make_video):
    cat, video = make_video()
    path = cat.root / video.asset.relative_path
    flag = Event()
    flag.set()
    with pytest.raises(StudioError) as err:
        frame_at(cat, video, 100, cancel=flag)
    assert err.value.code == ErrorCode.INTERRUPTED
    if sys.platform == "win32":
        with cat.media_input(video.asset.id, video.asset.version) as (source, fds):
            assert source == str(path) and not fds
            with pytest.raises(PermissionError):
                path.rename(path.with_suffix(".old"))
    path.rename(path.with_suffix(".old"))


def test_streamed_progress():
    lines = []
    run([sys.executable, "-c", "import sys; print('progress = 42%', file=sys.stderr)"],
        on_stderr=lines.append)
    assert [line.strip() for line in lines] == [b"progress = 42%"]


def test_silence_export(make_video, tmp_path):
    from studio.media.silence import analyze, render

    cat, video = make_video(audio=True)
    plan = analyze(video, cat, -35, 0.3, 0.1)
    assert len(plan["cuts"]) == 2
    assert plan["removed"] == pytest.approx(0.8, abs=0.05)
    assert analyze(video, cat, -35, 1, 0.1)["cuts"] == []

    path = render(video, cat, plan["keep"], tmp_path)
    duration = float(subprocess.check_output(
        ['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'default=noprint_wrappers=1:nokey=1', str(path)]
    ))
    assert duration == pytest.approx(1.2, abs=0.12)
