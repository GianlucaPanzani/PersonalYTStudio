"""Catalogo su richiesta. Gli ID sono validi per la vita del catalogo."""
import os
import re
import stat
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
from secrets import token_urlsafe
from threading import RLock

from pydantic import BaseModel

from studio.core import Asset, ErrorCode, Kind, Settings, StudioError
from . import links
from .paths import LINKS, ROOTS, directory, inspect_at, open_at

EXTENSIONS = {
    Kind.VIDEO: {".mp4", ".mov", ".mkv", ".webm", ".m4v", ".avi"},
    Kind.AUDIO: {".wav", ".mp3", ".aac", ".m4a", ".ogg", ".flac", ".aiff"},
    Kind.IMAGE: {".jpg", ".jpeg", ".png", ".webp", ".heic", ".gif"},
}


class Location(BaseModel):
    relative_path: str
    asset: Asset | None = None
    error: ErrorCode | None = None


def version(path: str, info: os.stat_result) -> str:
    # Su Windows stat e fstat attribuiscono significati diversi a st_ctime.
    stamp = info.st_birthtime_ns if os.name == "nt" else info.st_ctime_ns
    fields = (path, info.st_size, info.st_mtime_ns, stamp, info.st_dev, info.st_ino)
    return sha256(repr(fields).encode()).hexdigest()


def natural_key(asset: Asset):
    name = Path(asset.relative_path).name
    pieces = tuple(int(s) if i % 2 else s
                   for i, s in enumerate(re.split(r"([0-9]+)", name.casefold())))
    return asset.kind != Kind.FOLDER, pieces, name


class Catalog:
    def __init__(self, settings: Settings):
        self.root = settings.yt_root
        self._paths: dict[str, str] = {}
        self._ids: dict[str, str] = {}
        self._lock = RLock()

    def _asset(self, path: str, info: os.stat_result) -> Asset:
        with self._lock:
            if path not in self._ids:
                key = token_urlsafe(18)
                self._ids[path] = key
                self._paths[key] = path
            key = self._ids[path]
        ext = Path(path).suffix.lower()
        kind = Kind.FOLDER if stat.S_ISDIR(info.st_mode) else next(
            (k for k, types in EXTENSIONS.items() if ext in types), Kind.OTHER)
        if path.startswith(LINKS + "/") and kind != Kind.FOLDER:
            kind = Kind.LINK if ext in links.EXTENSIONS else Kind.OTHER
        return Asset(id=key, relative_path=path, version=version(path, info), kind=kind)

    def _inspect(self, path: str) -> Asset:
        with directory(self.root, path, parent=True) as fd:
            return self._asset(path, inspect_at(fd, path))

    def refresh(self) -> list[Location]:
        result = []
        for path in ROOTS:
            try:
                result.append(Location(relative_path=path, asset=self._inspect(path)))
            except StudioError as exc:
                result.append(Location(relative_path=path, error=exc.code))
        return result

    def get_asset(self, asset_id: str, expected_version: str | None = None) -> Asset:
        with self._lock:
            path = self._paths.get(asset_id)
        if path is None:
            raise StudioError(ErrorCode.NOT_FOUND, "ID sconosciuto.")
        asset = self._inspect(path)
        if expected_version is not None and asset.version != expected_version:
            raise StudioError(ErrorCode.ASSET_CHANGED, "Elemento modificato. Aggiorna la selezione.")
        return asset

    def list_children(self, parent_id: str | None = None) -> list[Asset]:
        if parent_id is None:
            return [loc.asset for loc in self.refresh() if loc.asset is not None]
        folder = self.get_asset(parent_id)
        if folder.kind != Kind.FOLDER:
            raise StudioError(ErrorCode.INVALID_INPUT, "Seleziona una cartella.")
        items = []
        with directory(self.root, folder.relative_path) as fd:
            for name in os.listdir(fd):
                if name.startswith(".") or os.fsencode(name).decode("utf8", "ignore") != name:
                    continue
                path = f"{folder.relative_path}/{name}"
                try:
                    info = inspect_at(fd, path)
                except (FileNotFoundError, StudioError):
                    continue
                if (path.startswith(LINKS + "/") and not stat.S_ISDIR(info.st_mode)
                        and Path(name).suffix.lower() not in links.EXTENSIONS):
                    continue
                items.append(self._asset(path, info))
        return sorted(items, key=natural_key)

    def link_url(self, asset: Asset) -> str | None:
        if asset.kind != Kind.LINK:
            return None
        try:
            with self.open_file(asset.id, asset.version) as stream:
                return links.read_url(stream, Path(asset.relative_path).suffix.lower())
        except StudioError:
            return None

    @contextmanager
    def open_file(self, asset_id: str, expected_version: str | None = None):
        asset = self.get_asset(asset_id, expected_version)
        if asset.kind == Kind.FOLDER:
            raise StudioError(ErrorCode.INVALID_INPUT, "Seleziona un file.")
        path = asset.relative_path
        with directory(self.root, path, parent=True) as fd:
            handle = open_at(fd, path)
            with os.fdopen(handle, "rb") as stream:
                info = os.fstat(stream.fileno())
                if not stat.S_ISREG(info.st_mode) or version(path, info) != asset.version:
                    raise StudioError(ErrorCode.ASSET_CHANGED, "File modificato durante l'apertura.")
                yield stream

    @contextmanager
    def media_input(self, asset_id: str, expected_version: str):
        """Mantiene il file verificato aperto per tutta la durata del processo."""
        asset = self.get_asset(asset_id, expected_version)
        with self.open_file(asset.id, asset.version) as stream:
            if os.name == "nt":
                # L'handle consente solo altre letture e blocca la sostituzione.
                yield str(self.root / asset.relative_path), ()
            else:
                fd = stream.fileno()
                yield f"/dev/fd/{fd}", (fd,)
        self.get_asset(asset.id, asset.version)

    def content_hash(self, asset_id: str, expected_version: str | None = None, *, cancel=None) -> str:
        asset = self.get_asset(asset_id, expected_version)
        digest = sha256()
        with self.open_file(asset_id, asset.version) as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                if cancel is not None and cancel.is_set():
                    raise StudioError(ErrorCode.INTERRUPTED, "Calcolo impronta annullato.")
                digest.update(block)
        self.get_asset(asset_id, asset.version)
        return digest.hexdigest()
