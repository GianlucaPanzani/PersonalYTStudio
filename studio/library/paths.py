"""Accesso POSIX relativo a directory aperte, senza seguire link."""
import os
import stat
from contextlib import contextmanager, ExitStack
from pathlib import Path

from studio.core import ErrorCode, StudioError

OUTPUT = "images/miniatures"
FOLDERS = ("uploaded_videos", "videos/screen", "videos/face", "music", OUTPUT)
CLIPS = ("videos/intro.mp4", "videos/outro.mp4")
ROOTS = FOLDERS + CLIPS
DIR_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW


def validate(relative: str) -> None:
    parts = relative.split("/")
    if (any(not p or p.startswith(".") or chr(92) in p or chr(0) in p for p in parts)
            or not (relative in ROOTS or any(relative.startswith(f + "/") for f in FOLDERS))):
        raise StudioError(ErrorCode.ACCESS_DENIED, "Percorso non consentito.")


@contextmanager
def filesystem_errors():
    try:
        yield
    except FileNotFoundError as e:
        raise StudioError(ErrorCode.NOT_FOUND, "Elemento non trovato.") from e
    except OSError as e:
        raise StudioError(ErrorCode.ACCESS_DENIED, "Accesso al disco non riuscito.") from e


@contextmanager
def directory(root: Path, relative: str, *, parent=False, create=False):
    """Apre la cartella richiesta oppure il genitore di un percorso ammesso."""
    validate(relative)
    if create and (relative != OUTPUT or parent):
        raise StudioError(ErrorCode.ACCESS_DENIED, "Creazione non consentita.")
    parts = relative.split("/")
    if parent:
        parts.pop()
    elif relative in CLIPS:
        raise StudioError(ErrorCode.INVALID_INPUT, "Cartella richiesta.")
    with filesystem_errors(), ExitStack() as stack:
        fd = os.open(root, DIR_FLAGS)
        stack.callback(os.close, fd)
        for part in parts:
            if create:
                try:
                    os.mkdir(part, mode=0o700, dir_fd=fd)
                except FileExistsError:
                    pass
            fd = os.open(part, DIR_FLAGS, dir_fd=fd)
            stack.callback(os.close, fd)
        yield fd


def inspect_at(fd: int, relative: str) -> os.stat_result:
    validate(relative)
    info = os.stat(relative.split("/")[-1], dir_fd=fd, follow_symlinks=False)
    folder = stat.S_ISDIR(info.st_mode)
    if (not (folder or stat.S_ISREG(info.st_mode)) or
            (relative in FOLDERS and not folder) or (relative in CLIPS and folder)):
        raise StudioError(ErrorCode.ACCESS_DENIED, "Tipo di elemento non consentito.")
    return info
