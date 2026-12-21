import os
import shutil
from contextlib import suppress
from pathlib import PureWindowsPath
from secrets import token_hex

from studio.core import ErrorCode, StudioError
from .paths import validate


def export_target(folder: str, filename: str):
    folder = folder.replace("\\", "/").rstrip("/")
    validate(folder)
    validate(f"{folder}/{filename}")
    parts = f"{folder}/{filename}".split("/")
    if (not folder.startswith("Videos/") or len(parts) > 13 or "\\" in filename
            or "/" in filename or not filename.lower().endswith(".mp4")):
        raise StudioError(ErrorCode.INVALID_INPUT, "Cartella o nome MP4 non valido.")
    for part in parts:
        if (any(c in '<>:"|?*' or not c.isprintable() for c in part)
                or PureWindowsPath(part).is_reserved() or part.endswith((" ", "."))):
            raise StudioError(ErrorCode.INVALID_INPUT, "Cartella o nome MP4 non valido.")
    return folder, filename


def publish_video(fd, filename, path):
    tmp_name = f".yt-{token_hex(16)}"
    mode = os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_BINARY", 0)
    kwargs = {}
    if os.name == "nt":
        tmp, target = fd / tmp_name, fd / filename
    else:
        tmp, target = tmp_name, filename
        kwargs = {"dir_fd": fd}

    handle = os.open(tmp, mode, 0o600, **kwargs)
    try:
        with os.fdopen(handle, "wb") as f_tmp, path.open("rb") as f_src:
            shutil.copyfileobj(f_src, f_tmp)
        try:
            if os.name == "nt":
                os.rename(tmp, target)
            else:
                os.link(tmp, target, src_dir_fd=fd, dst_dir_fd=fd)
        except FileExistsError:
            raise StudioError(ErrorCode.TARGET_EXISTS, "File già presente. Cambia nome.")
    finally:
        with suppress(FileNotFoundError):
            os.unlink(tmp, **kwargs)
