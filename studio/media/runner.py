"""Esecuzione locale controllata per media e trascrizione."""
import subprocess
from queue import SimpleQueue
from threading import Thread
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic

from studio.core import ErrorCode, StudioError


def check_cancel(cancel):
    if cancel is not None and cancel.is_set():
        raise StudioError(ErrorCode.INTERRUPTED, "Elaborazione annullata.")


def run(args, *, timeout=60, cancel=None, pass_fds=(), on_stderr=None):
    check_cancel(cancel)
    try:
        proc = subprocess.Popen(args, stdin=subprocess.DEVNULL,
                                stdout=subprocess.DEVNULL if on_stderr else subprocess.PIPE,
                                stderr=subprocess.PIPE if on_stderr else subprocess.DEVNULL,
                                pass_fds=pass_fds)
    except OSError as exc:
        raise StudioError(ErrorCode.MODEL_UNAVAILABLE, f"Verifica l'installazione di {Path(args[0]).name}.") from exc
    deadline = monotonic() + timeout
    with proc:
        if on_stderr:
            # Svuotare la pipe anche mentre il worker controlla annullamento e timeout.
            lines = SimpleQueue()

            def read_lines():
                for line in proc.stderr:
                    lines.put(line)

            reader = Thread(target=read_lines)
            reader.start()
        try:
            while True:
                check_cancel(cancel)
                left = deadline - monotonic()
                if left <= 0:
                    raise StudioError(ErrorCode.INTERRUPTED, "Tempo di elaborazione scaduto.", retryable=True)
                try:
                    if on_stderr:
                        while not lines.empty():
                            on_stderr(lines.get())
                        proc.wait(timeout=min(left, 0.2))
                    else:
                        output, _ = proc.communicate(timeout=min(left, 0.2))
                    break
                except subprocess.TimeoutExpired:
                    continue
        finally:
            if proc.poll() is None:
                proc.kill()
            if on_stderr:
                reader.join()
            elif proc.returncode is None:
                proc.communicate()
    if proc.returncode:
        raise StudioError(ErrorCode.INVALID_INPUT, f"{Path(args[0]).name} non ha completato l'elaborazione.")
    if on_stderr:
        while not lines.empty():
            on_stderr(lines.get())
        return b""
    return output


def media_command(catalog, asset, *, probe=False, before=(), after=(), **options):
    with catalog.media_input(asset.id, asset.version) as (source, descriptors):
        args = ["ffprobe" if probe else "ffmpeg", "-v", "error", "-protocol_whitelist",
                "file", "-format_whitelist", "mov,matroska,avi,flv,mpegts,mpeg,ogg,wav,mp3,flac,aac",
                *before, "-i", source, *after]
        return run(args, pass_fds=descriptors, **options)


@contextmanager
def workspace(cache):
    cache.mkdir(parents=True, exist_ok=True, mode=0o700)
    with TemporaryDirectory(dir=cache) as tmp:
        yield Path(tmp)
