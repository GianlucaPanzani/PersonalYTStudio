"""Pubblicazione atomica di JPEG nella sola destinazione prevista."""
import io
import os
from contextlib import suppress
from pathlib import Path
from secrets import token_hex
from threading import Lock

from PIL import Image

from studio.core import Asset, ErrorCode, Kind, StudioError
from .catalog import Catalog
from .paths import OUTPUT, directory, inspect_at, validate

_WRITE_LOCK = Lock()


def check_jpeg(data: bytes) -> None:
    try:
        if not isinstance(data, bytes) or len(data) >= 50_000_000:
            raise ValueError
        with Image.open(io.BytesIO(data), formats=["JPEG"]) as image:
            if image.width * image.height > 32_000_000:
                raise ValueError
            image.load()
    except (OSError, ValueError, Image.DecompressionBombError) as exc:
        raise StudioError(ErrorCode.INVALID_INPUT, "JPEG non valido o troppo grande.") from exc


class ThumbnailWriter:
    def __init__(self, catalog: Catalog):
        self.catalog = catalog

    def save(self, video: Asset, jpeg: bytes, *, create_dirs: bool = False,
             expected_target_version: str | None = None) -> Asset:
        source = self.catalog.get_asset(video.id, video.version)
        if source.kind != Kind.VIDEO:
            raise StudioError(ErrorCode.INVALID_INPUT, "Seleziona un video.")
        check_jpeg(jpeg)
        name = Path(source.relative_path).stem + ".jpg"
        path = f"{OUTPUT}/{name}"
        validate(path)
        with _WRITE_LOCK, directory(self.catalog.root, OUTPUT, create=create_dirs) as fd:
            tmp = ".yt-" + token_hex(16)
            flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY
            if os.name == "nt":
                tmp, name = fd / tmp, fd / name
                flags |= os.O_BINARY
                relative = {}
                destination = {}
            else:
                relative = {"dir_fd": fd}
                destination = {"src_dir_fd": fd, "dst_dir_fd": fd}
            handle = os.open(tmp, flags, 0o600, **relative)
            try:
                with os.fdopen(handle, "wb") as stream:
                    stream.write(jpeg)
                    stream.flush()
                    os.fsync(stream.fileno())
                self.catalog.get_asset(video.id, video.version)
                if expected_target_version is None:
                    try:
                        if os.name == "nt":
                            # Su Windows rename fallisce se il nome esiste già.
                            os.rename(tmp, name)
                        else:
                            os.link(tmp, name, **destination)
                    except FileExistsError:
                        current = self.catalog._asset(path, inspect_at(fd, path))
                        if current.kind != Kind.IMAGE:
                            raise StudioError(ErrorCode.ACCESS_DENIED, "Destinazione non valida.")
                        raise StudioError(ErrorCode.TARGET_EXISTS, "Conferma la sostituzione.",
                                          details={"target_version": current.version,
                                                   "target_id": current.id}) from None
                else:
                    current = self.catalog._asset(path, inspect_at(fd, path))
                    if current.kind != Kind.IMAGE or current.version != expected_target_version:
                        raise StudioError(ErrorCode.ASSET_CHANGED, "Destinazione modificata.")
                    os.replace(tmp, name, **destination)
                return self.catalog._asset(path, inspect_at(fd, path))
            finally:
                with suppress(FileNotFoundError):
                    os.unlink(tmp, **relative)
