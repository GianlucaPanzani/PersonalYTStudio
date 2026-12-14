from io import BytesIO

import pytest
from PIL import Image, ImageDraw

from studio.core import ErrorCode, Settings, StudioError
from studio.library import Catalog, ThumbnailWriter
from studio.llm import Graphic
from studio.media import Frame, Video
from studio.thumbnails import interpret, propose, read_reference
from studio.thumbnails.quality import encode


def image(color):
    im = Image.new("RGB", (1280, 720), color)
    draw = ImageDraw.Draw(im)
    for x in range(0, 1280, 80):
        draw.line((x, 0, x+200, 720), fill="white", width=5)
    return im


@pytest.fixture
def scene(tmp_path):
    folder = tmp_path / "videos/screen"
    folder.mkdir(parents=True)
    (folder / "Caffè.1.mp4").write_bytes(b"fixture")
    cat = Catalog(Settings(yt_root=tmp_path))
    asset = cat.list_children(cat.list_children()[0].id)[0]
    return cat, Video(asset, 0, 1280, 720, 0, 90000, ())


def test_save(scene):
    cat, video = scene
    items = propose(cat, video, "job", title="Perché il CSV?", frames=[
        Frame(0, image("navy")), Frame(41000, image("orange"))])
    assert [i.candidate.layout for i in items] == ["A", "B", "C"]
    assert len({i.preview.tobytes() for i in items}) == 3
    assert all(i.candidate.warnings for i in items)
    result = items[1].save(ThumbnailWriter(cat), video.asset, create_dirs=True)
    assert result.relative_path == "images/miniatures/Caffè.1.jpg"
    with Image.open(cat.root / result.relative_path) as saved:
        assert saved.size == (3840, 2160) and saved.mode == "RGB" and saved.info["icc_profile"]
    with pytest.raises(StudioError):
        items[0].save(ThumbnailWriter(cat), video.asset.model_copy(update={"id": "other"}))


def test_reference_opt_in(scene):
    data = BytesIO()
    image("red").save(data, "PNG")
    ref = read_reference(data.getvalue())
    assert not ref.image.info
    frames = [Frame(0, image("navy"))]*2
    items = propose(*scene, "job", frames=frames, references=[ref])
    assert len(items) == 2 and all(len(i.sources) == 1 for i in items)
    assert len(propose(*scene, "job", frames=frames, references=[ref], insert_reference=True)) == 3


def test_prompt_override():
    class Model:
        def generate(self, *args):
            return Graphic(color="green", position="left", headline="errato", emphasis="normal")
    brief, _ = interpret("", "Scritta gialla a destra «Città»", Model())
    assert (brief.color, brief.position, brief.headline) == ("yellow", "right", "Città")


def test_offline():
    class Offline:
        def generate(self, *args):
            raise StudioError(ErrorCode.MODEL_UNAVAILABLE, "Offline")
    brief, notes = interpret("Titolo", "a destra senza testo", Offline())
    assert notes and brief.headline == "" and brief.position == "right"


@pytest.mark.parametrize("data", [b"", b"bad", b"GIF89a"])
def test_corrupt(data):
    with pytest.raises(StudioError):
        read_reference(data)


def test_dark(scene):
    with pytest.raises(StudioError):
        propose(*scene, "job", frames=[Frame(0, Image.new("RGB", (1280, 720)))])


def test_long_text(scene):
    with pytest.raises(StudioError):
        propose(*scene, "job", frames=[Frame(0, image("red"))], title="x"*95)


def test_wrong_dimensions():
    with pytest.raises(StudioError):
        encode(image("blue"))


def test_missing_font(tmp_path):
    from studio.thumbnails.render import font_at
    with pytest.raises(StudioError, match="TrueType"):
        font_at(48, tmp_path / "missing-font-ytstudio.ttf")
