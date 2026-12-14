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


class Cache:
    def __init__(self, root):
        self.root = root
        for name in ("results", "refs", "speech"):
            path = root / name
            if path.is_symlink():
                raise StudioError(ErrorCode.ACCESS_DENIED, "Cache non valida.")
            path.mkdir(mode=0o700, parents=True, exist_ok=True)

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
            if folder.is_symlink():
                raise StudioError(ErrorCode.ACCESS_DENIED, "Cache non valida.")
            if folder.exists():
                shutil.rmtree(folder)
            folder.mkdir(mode=0o700)
