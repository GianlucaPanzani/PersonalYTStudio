"""Accesso relativo a directory protette, senza seguire link."""
import os
import stat
from contextlib import contextmanager, ExitStack
from pathlib import Path

from studio.core import ErrorCode, StudioError

OUTPUT = "Images/Miniatures"
LINKS = "Links"
FOLDERS = ("Videos/Uploaded", "Videos/Screen", "Videos/Face", "Music", OUTPUT, LINKS)
CLIPS = ("Videos/intro.mp4", "Videos/outro.mp4")
ROOTS = FOLDERS + CLIPS
if os.name == "nt":
    from .windows import open_binary, pinned
else:
    DIR_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW


def validate(relative: str) -> None:
    parts = relative.split("/")
    if os.name == "nt" and any(
            ":" in p or p.endswith((" ", ".")) or Path(p).is_reserved() for p in parts):
        raise StudioError(ErrorCode.ACCESS_DENIED, "Nome Windows non consentito.")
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
def directory(root: Path, relative: str, *, parent=False, create=False, video_export=False):
    """Apre la cartella richiesta oppure il genitore di un percorso ammesso."""
    validate(relative)
    can_create = relative == OUTPUT or (video_export and relative.startswith("Videos/"))
    if create and (not can_create or parent):
        raise StudioError(ErrorCode.ACCESS_DENIED, "Creazione non consentita.")
    parts = relative.split("/")
    if parent:
        parts.pop()
    elif relative in CLIPS:
        raise StudioError(ErrorCode.INVALID_INPUT, "Cartella richiesta.")
    with filesystem_errors(), ExitStack() as stack:
        if os.name == "nt":
            if root.drive.startswith("\\\\"):
                raise PermissionError
            # Proteggere anche gli antenati da rinomina e sostituzione.
            for ancestor in reversed(root.parents):
                stack.enter_context(pinned(ancestor))
            folder = stack.enter_context(pinned(root))
            for part in parts:
                folder = folder / part
                if create:
                    try:
                        folder.mkdir()
                    except FileExistsError:
                        pass
                stack.enter_context(pinned(folder))
            yield folder
            return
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


def open_at(fd: int | Path, relative: str) -> int:
    validate(relative)
    name = relative.split("/")[-1]
    if os.name == "nt":
        return open_binary(fd / name)
    return os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd)


def inspect_at(fd: int | Path, relative: str) -> os.stat_result:
    validate(relative)
    name = relative.split("/")[-1]
    if os.name == "nt":
        info = (fd / name).lstat()
        if info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise StudioError(ErrorCode.ACCESS_DENIED, "Collegamento non consentito.")
    else:
        info = os.stat(name, dir_fd=fd, follow_symlinks=False)
    folder = stat.S_ISDIR(info.st_mode)
    if (not (folder or stat.S_ISREG(info.st_mode)) or
            (relative in FOLDERS and not folder) or (relative in CLIPS and folder)):
        raise StudioError(ErrorCode.ACCESS_DENIED, "Tipo di elemento non consentito.")
    return info
