"""Esecuzione locale controllata per media e trascrizione."""
import subprocess
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic

from studio.core import ErrorCode, StudioError


def check_cancel(cancel):
    if cancel is not None and cancel.is_set():
        raise StudioError(ErrorCode.INTERRUPTED, "Elaborazione annullata.")


def run(args, *, timeout=60, cancel=None, pass_fds=()):
    check_cancel(cancel)
    try:
        proc = subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL, pass_fds=pass_fds)
    except OSError as exc:
        raise StudioError(ErrorCode.MODEL_UNAVAILABLE, f"Verifica l'installazione di {Path(args[0]).name}.") from exc
    deadline = monotonic() + timeout
    with proc:
        try:
            while True:
                check_cancel(cancel)
                left = deadline - monotonic()
                if left <= 0:
                    raise StudioError(ErrorCode.INTERRUPTED, "Tempo di elaborazione scaduto.", retryable=True)
                try:
                    output, _ = proc.communicate(timeout=min(left, 0.2))
                    break
                except subprocess.TimeoutExpired:
                    continue
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.communicate()
    if proc.returncode:
        raise StudioError(ErrorCode.INVALID_INPUT, f"{Path(args[0]).name} non ha completato l'elaborazione.")
    return output


def media_command(catalog, asset, *, probe=False, before=(), after=(), **options):
    with catalog.open_file(asset.id, asset.version) as stream:
        fd = stream.fileno()
        args = ["ffprobe" if probe else "ffmpeg", "-v", "error", "-protocol_whitelist",
                "file", "-format_whitelist", "mov,matroska,avi,flv,mpegts,mpeg,ogg,wav,mp3,flac,aac",
                *before, "-i", f"/dev/fd/{fd}", *after]
        output = run(args, pass_fds=(fd,), **options)
    catalog.get_asset(asset.id, asset.version)
    return output


@contextmanager
def workspace(cache):
    cache.mkdir(parents=True, exist_ok=True, mode=0o700)
    with TemporaryDirectory(dir=cache) as tmp:
        yield Path(tmp)
