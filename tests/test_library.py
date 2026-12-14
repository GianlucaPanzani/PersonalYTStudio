import hashlib
import os
import io
from concurrent.futures import ThreadPoolExecutor

import pytest
from PIL import Image

from studio.core import ErrorCode, Kind, Settings, StudioError
from studio.library import Catalog, ThumbnailWriter
from studio.library.paths import directory


@pytest.fixture
def catalog(tmp_path):
    root = tmp_path / "YT"
    for folder in ("videos/screen", "videos/face", "uploaded_videos", "music"):
        (root / folder).mkdir(parents=True)
    for folder in ("screen", "face"):
        (root / "videos" / folder / "Caffè.01.mp4").write_bytes(b"sample")
    (root / "videos/intro.mp4").write_bytes(b"intro")
    return Catalog(Settings(yt_root=root))


def find(catalog, path):
    return next(a for a in catalog.list_children() if a.relative_path == path)


def clip(catalog, folder="screen"):
    return catalog.list_children(find(catalog, "videos/" + folder).id)[0]


def jpeg(color="red"):
    buffer = io.BytesIO()
    Image.new("RGB", (32, 18), color).save(buffer, "JPEG")
    return buffer.getvalue()


def test_locations(catalog):
    locations = catalog.refresh()
    assert len(locations) == 7
    assert {s.relative_path for s in locations if s.error == ErrorCode.NOT_FOUND} == {
        "images/miniatures", "videos/outro.mp4"}
    assert find(catalog, "videos/intro.mp4").kind == Kind.VIDEO
    (catalog.root / "videos/outro.mp4").touch()
    assert find(catalog, "videos/outro.mp4").kind == Kind.VIDEO
    with pytest.raises(StudioError):
        catalog.get_asset("videos/intro.mp4")


def test_nested(catalog):
    folder = catalog.root / "music"
    (folder / "Festa").mkdir()
    (folder / "Festa/brano.wav").touch()
    for name in (".segreto", "file10.mp3", "file2.MP3", "note.txt"):
        (folder / name).touch()
    children = catalog.list_children(find(catalog, "music").id)
    assert [a.relative_path for a in children] == [
        "music/Festa", "music/file2.MP3", "music/file10.mp3", "music/note.txt"]
    assert children[-1].kind == Kind.OTHER
    assert catalog.list_children(children[0].id)[0].kind == Kind.AUDIO


@pytest.mark.parametrize("path", ["/tmp", "music/../videos", "videos", "music//x",
                                  "videos/intro.mp4/private", "music/.hidden", "private"])
def test_disallowed(catalog, path):
    with pytest.raises(StudioError) as err:
        with directory(catalog.root, path):
            pytest.fail()
    assert err.value.code == ErrorCode.ACCESS_DENIED


def test_hash_and_changes(catalog):
    asset = clip(catalog)
    data = b"x" * 1_100_000
    (catalog.root / asset.relative_path).write_bytes(data)
    with pytest.raises(StudioError) as err:
        ThumbnailWriter(catalog).save(asset, jpeg(), create_dirs=True)
    assert err.value.code == ErrorCode.ASSET_CHANGED
    assert catalog.content_hash(asset.id) == hashlib.sha256(data).hexdigest()


def symlink(link, target):
    try:
        link.symlink_to(target, target_is_directory=target.is_dir())
    except OSError as exc:
        if getattr(exc, "winerror", None) == 1314:
            pytest.skip("Creazione di link simbolici non autorizzata")
        raise


def test_symlinks(catalog, tmp_path):
    asset = clip(catalog)
    victim = catalog.root / asset.relative_path
    victim.unlink()
    symlink(victim, tmp_path / "external")
    assert not catalog.list_children(find(catalog, "videos/screen").id)
    with pytest.raises(StudioError):
        with catalog.open_file(asset.id):
            pytest.fail()
    symlink(catalog.root / "images", tmp_path)
    with pytest.raises(StudioError):
        ThumbnailWriter(catalog).save(clip(catalog, "face"), jpeg(), create_dirs=True)
    assert not (tmp_path / "miniatures").exists()


def test_save(catalog):
    video = clip(catalog)
    writer = ThumbnailWriter(catalog)
    with pytest.raises(StudioError) as err:
        writer.save(video, jpeg())
    assert err.value.code == ErrorCode.NOT_FOUND
    assert not (catalog.root / "images").exists()
    first = writer.save(video, jpeg(), create_dirs=True)
    assert first.relative_path == "images/miniatures/Caffè.01.jpg"
    second = clip(catalog, "face")
    with pytest.raises(StudioError) as err:
        writer.save(second, jpeg("blue"))
    assert err.value.code == ErrorCode.TARGET_EXISTS
    assert err.value.details["target_version"] == first.version
    target = catalog.root / first.relative_path
    assert target.read_bytes() == jpeg()
    result = writer.save(second, jpeg("blue"), expected_target_version=first.version)
    assert result.version != first.version
    with pytest.raises(StudioError) as err:
        writer.save(video, jpeg(), expected_target_version=first.version)
    assert err.value.code == ErrorCode.ASSET_CHANGED
    assert target.read_bytes() == jpeg("blue")
    assert list(target.parent.iterdir()) == [target]
    assert (catalog.root / video.relative_path).read_bytes() == b"sample"


def test_invalid(catalog):
    writer = ThumbnailWriter(catalog)
    with pytest.raises(StudioError):
        writer.save(clip(catalog), b"fake", create_dirs=True)
    with pytest.raises(StudioError):
        writer.save(find(catalog, "music"), jpeg(), create_dirs=True)
    assert not (catalog.root / "images").exists()


def test_output_link(catalog, tmp_path):
    target = tmp_path / "original.jpg"
    target.write_bytes(b"keep")
    folder = catalog.root / "images/miniatures"
    folder.mkdir(parents=True)
    symlink(folder / "Caffè.01.jpg", target)
    with pytest.raises(StudioError):
        ThumbnailWriter(catalog).save(clip(catalog), jpeg())
    assert target.read_bytes() == b"keep"


def test_concurrent(catalog):
    video = clip(catalog)

    def save(color):
        try:
            ThumbnailWriter(catalog).save(video, jpeg(color), create_dirs=True)
            return "saved"
        except StudioError as exc:
            return exc.code

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert set(pool.map(save, ["red", "blue"])) == {"saved", ErrorCode.TARGET_EXISTS}


def test_permission_failure(catalog, monkeypatch):
    def denied(*args, **kwargs):
        raise PermissionError
    monkeypatch.setattr(os, "rename" if os.name == "nt" else "link", denied)
    with pytest.raises(StudioError) as err:
        ThumbnailWriter(catalog).save(clip(catalog), jpeg(), create_dirs=True)
    assert err.value.code == ErrorCode.ACCESS_DENIED
    assert not list((catalog.root / "images/miniatures").iterdir())


@pytest.mark.skipif(os.name != "nt", reason="NTFS")
def test_windows_paths(catalog, tmp_path):
    import _winapi
    from studio.library.paths import validate

    for name in ("con.txt", "a:stream", "x.", "x ", "C:/path", "NUL"):
        with pytest.raises(StudioError):
            validate("music/" + name)

    item = clip(catalog)
    folder = catalog.root / "videos/screen"
    with catalog.open_file(item.id, item.version) as stream:
        assert stream.read() == b"sample"
        with pytest.raises(PermissionError):
            folder.rename(folder.with_name("old"))
    folder.rename(folder.with_name("old"))
    _winapi.CreateJunction(str(tmp_path), str(folder))
    with pytest.raises(StudioError):
        with catalog.open_file(item.id):
            pytest.fail()
    assert "videos/screen" not in {a.relative_path for a in catalog.list_children()}
    _winapi.CreateJunction(str(tmp_path), str(catalog.root / "images"))
    with pytest.raises(StudioError):
        ThumbnailWriter(catalog).save(clip(catalog, "face"), jpeg(), create_dirs=True)
    assert not (tmp_path / "miniatures").exists()


@pytest.mark.skipif(os.name != "nt", reason="Condivisione file Windows")
def test_locked_destination(catalog):
    video = clip(catalog)
    writer = ThumbnailWriter(catalog)
    result = writer.save(video, jpeg(), create_dirs=True)
    target = catalog.root / result.relative_path
    target.rename(target.with_name(target.name.upper()))
    with pytest.raises(StudioError) as conflict:
        writer.save(video, jpeg("blue"))
    assert conflict.value.code == ErrorCode.TARGET_EXISTS
    with target.open("rb") as stream:
        with pytest.raises(StudioError) as denied:
            writer.save(video, jpeg("blue"), expected_target_version=result.version)
        assert denied.value.code == ErrorCode.ACCESS_DENIED
        assert stream.read() == jpeg()
    assert len(list(target.parent.iterdir())) == 1
