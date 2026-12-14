import os
import json
import shutil
import re
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from studio.core import ErrorCode, StudioError
from studio.thumbnails import read_reference


def digest(data):
    return sha256(json.dumps(data, sort_keys=True, default=str).encode()).hexdigest()


def check_folder(path):
    if path.is_symlink() or path.is_junction():
        raise StudioError(ErrorCode.ACCESS_DENIED, "Cache non valida.")


class Cache:
    def __init__(self, root):
        self._root = root
        check_folder(root)
        for name in ("results", "refs", "speech"):
            path = root / name
            check_folder(path)
            path.mkdir(mode=0o700, parents=True, exist_ok=True)

    @property
    def root(self):
        check_folder(self._root)
        for name in ("results", "refs", "speech"):
            check_folder(self._root / name)
        return self._root

    def upload(self, data):
        read_reference(data)
        key = sha256(data).hexdigest()
        with TemporaryDirectory(dir=self.root) as tmp:
            stage = Path(tmp) / "image"
            stage.write_bytes(data)
            os.replace(stage, self.root / "refs" / key)
        return "ref-" + key

    def reference(self, uid):
        if not re.fullmatch("ref-[a-f0-9]{64}", uid):
            raise StudioError(ErrorCode.NOT_FOUND, "Riferimento non valido.")
        path = self.root / "refs" / uid[4:]
        if not path.is_file() or path.is_symlink():
            raise StudioError(ErrorCode.NOT_FOUND, "Riferimento scaduto.")
        return path.read_bytes()

    def clear(self):
        for name in ("results", "refs", "speech"):
            folder = self.root / name
            check_folder(folder)
            if folder.exists():
                shutil.rmtree(folder)
            folder.mkdir(mode=0o700)
