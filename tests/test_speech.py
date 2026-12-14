import os
import shutil
import subprocess
from pathlib import Path
from threading import Event

import pytest

from studio.core import ErrorCode, Settings, StudioError
from studio.library import Catalog
from studio.speech import SpeechService, WhisperCLI, normalize


def row(a, b, text):
    return {"offsets": {"from": a, "to": b}, "text": text}


def test_long_and_overlap():
    blocks = [(3600000, 4000, [row(0, 2500, "Ciao mondo")]),
              (3602000, 4000, [row(0, 1000, "Ciao mondo"), row(1000, 4000, "Fine")])]
    result, warnings = normalize(blocks, 500, 3605000)
    assert [(s.id, s.start_ms, s.end_ms) for s in result] == [
        ("s1", 3600500, 3603500), ("s2", 3603500, 3605000)]
    assert warnings


def test_partial_repeat():
    data = [(0, 3000, [row(0, 2000, "Adesso apriamo la cartella")]),
            (1000, 3000, [row(0, 3000, "la cartella dei video")])]
    segments, _ = normalize(data, -500, None)
    assert segments[0].start_ms == 0
    assert segments[1].text == "dei video" and segments[1].start_ms == 1500


@pytest.mark.parametrize("text", ["[Musica]", "(silence)", "♪", "[BLANK_AUDIO]", " "])
def test_noise(text):
    segments, warnings = normalize([(0, 5000, [row(0, 2000, text)])], 0, None)
    assert not segments and warnings


def test_invalid_data():
    rows = [None, {}, row(-1, 200, "a"), row(200, 50, "b"), row(3000, 4000, "c")]
    segments, warnings = normalize([(0, 5000, rows)], 0, 2000)
    assert not segments and len(warnings) == 3


class Engine:
    calls = 0

    def identity(self):
        return "fake"

    def decode(self, path, language, cancel):
        self.calls += 1
        return [row(0, 2000, f"Frase {self.calls}")]


@pytest.fixture
def setup_video(tmp_path):
    if not all(shutil.which(x) for x in ("ffmpeg", "ffprobe")):
        pytest.skip("Serve FFmpeg con ffprobe")

    def build(sound="sine=duration=4"):
        folder = tmp_path / "YT/Videos/Screen"
        folder.mkdir(parents=True)
        args = ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=s=128x72:d=5"]
        if sound:
            args += ["-itsoffset", "0.5", "-f", "lavfi", "-i", sound, "-c:a", "alac"]
        subprocess.run(args + ["-c:v", "mpeg4", str(folder / "video.mp4")], check=True)
        settings = Settings(yt_root=tmp_path / "YT", cache_base=tmp_path / "cache")
        cat = Catalog(settings)
        asset = cat.list_children(cat.list_children()[0].id)[0]
        return settings, cat, asset
    return build


def test_blocks_and_cache(setup_video):
    settings, cat, asset = setup_video()
    engine = Engine()
    service = SpeechService(settings, cat, engine=engine, seconds=2, overlap=1)
    first = service.transcribe(asset)
    assert [s.start_ms for s in first.segments] == [500, 2500, 3500]
    assert service.transcribe(asset) == first and engine.calls == 3
    service.transcribe(asset, language="en")
    assert engine.calls == 6
    assert not list(settings.cache_dir.rglob("*.wav"))


@pytest.mark.parametrize("sound", [None, "anullsrc=r=16000:d=1"])
def test_no_voice(setup_video, sound):
    settings, cat, asset = setup_video(sound)
    engine = Engine()
    result = SpeechService(settings, cat, engine=engine).transcribe(asset)
    assert not result.segments and result.warnings and not engine.calls


def test_interrupt(setup_video):
    settings, cat, asset = setup_video()
    event = Event()
    event.set()
    with pytest.raises(StudioError) as err:
        SpeechService(settings, cat).transcribe(asset, cancel=event)
    assert err.value.code == ErrorCode.INTERRUPTED


def test_missing_model(tmp_path):
    with pytest.raises(StudioError) as err:
        WhisperCLI(tmp_path / "missing.bin").identity()
    assert err.value.code == ErrorCode.MODEL_UNAVAILABLE


def test_bad_json(tmp_path, monkeypatch):
    model = tmp_path / "small.bin"
    model.touch()
    monkeypatch.setattr("studio.speech.whisper.run", lambda *a, **k: None)
    (tmp_path / "a.json").write_text("null")
    with pytest.raises(StudioError):
        WhisperCLI(model).decode(tmp_path / "a.wav", "it")


@pytest.mark.skipif(not os.getenv("YT_TEST_VIDEO"), reason="Campione italiano facoltativo")
def test_real_italian(tmp_path):
    folder = tmp_path / "YT/Videos/Screen"
    folder.mkdir(parents=True)
    shutil.copyfile(Path(os.environ["YT_TEST_VIDEO"]), folder / "test.mp4")
    settings = Settings(yt_root=tmp_path / "YT", cache_base=tmp_path / "cache",
                        whisper_model=os.environ["YT_TEST_MODEL"])
    cat = Catalog(settings)
    asset = cat.list_children(cat.list_children()[0].id)[0]
    result = SpeechService(settings, cat).transcribe(asset)
    assert result.segments
    assert all(s.end_ms > s.start_ms for s in result.segments)
    if os.getenv("YT_TEST_WORD"):
        assert os.environ["YT_TEST_WORD"].casefold() in " ".join(s.text for s in result.segments).casefold()


def test_cli_arguments(tmp_path, monkeypatch):
    model = tmp_path / "small prova.bin"
    model.touch()
    wav = tmp_path / "Caffè 01.parte.wav"
    wav.touch()

    def decode(args, **options):
        assert args[args.index("-m")+1] == str(model)
        assert args[args.index("-f")+1] == str(wav)
        prefix = args[args.index("-of")+1]
        Path(prefix + ".json").write_text('{"transcription":[]}', encoding="utf-8-sig")

    monkeypatch.setattr("studio.speech.whisper.run", decode)
    assert WhisperCLI(model, executable="whisper-cli.exe").decode(wav, "it") == []


def test_interrupted_decode_releases_files(setup_video):
    settings, cat, asset = setup_video()

    class Interrupted(Engine):
        def decode(self, path, language, cancel):
            # La rinomina fallirebbe su Windows con il WAV ancora aperto.
            moved = path.rename(path.with_suffix(".old"))
            moved.rename(path)
            raise StudioError(ErrorCode.INTERRUPTED, "Annullato")

    with pytest.raises(StudioError) as err:
        SpeechService(settings, cat, engine=Interrupted()).transcribe(asset)
    assert err.value.code == ErrorCode.INTERRUPTED
    assert not list((settings.cache_dir / "speech").iterdir())


def test_progress_across_overlaps_and_cache(setup_video):
    settings, cat, asset = setup_video()

    class Reporting(Engine):
        def decode(self, path, language, cancel, *, progress):
            for value in (0, .5, .99):
                progress(value)
            return super().decode(path, language, cancel)

    service = SpeechService(settings, cat, engine=Reporting(), seconds=2, overlap=1)
    values = []
    service.transcribe(asset, progress=values.append)
    assert values == sorted(set(values))
    assert values[0] == 0 and values[-1] == 1
    assert .25 in values and .75 in values
    values.clear()
    service.transcribe(asset, progress=values.append)
    assert values == [1.0]


def test_whisper_percentage(tmp_path, monkeypatch):
    weights = tmp_path / "small.bin"
    weights.touch()
    values = []

    def simulate(args, **options):
        assert "-pp" in args and "-np" not in args
        for line in (b"init", b"progress = 42%", b"progress = 117%"):
            options["on_stderr"](line)
        (tmp_path / "test.json").write_text('{"transcription":[]}')

    monkeypatch.setattr("studio.speech.whisper.run", simulate)
    WhisperCLI(weights).decode(tmp_path / "test.wav", "it", progress=values.append)
    assert values == [.42, .99]
