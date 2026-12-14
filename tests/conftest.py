"""Server reale per le prove CLI e browser, senza dipendere da una console."""
import signal
import subprocess
import sys
import time
from contextlib import contextmanager

import httpx
import pytest


# Windows non permette Popen.send_signal(SIGINT). Simulare Ctrl+C nel figlio
# senza inviare eventi agli altri processi della console.
_WINDOWS_SERVER = """
import _thread
import sys
import threading
from studio.__main__ import main

def stop():
    sys.stdin.buffer.read(1)
    _thread.interrupt_main()

threading.Thread(target=stop, daemon=True).start()
sys.exit(main())
"""


@pytest.fixture
def live_server(tmp_path):
    @contextmanager
    def start(root):
        origin = "http://127.0.0.1:8765"
        windows = sys.platform == "win32"
        command = ["-c", _WINDOWS_SERVER] if windows else ["-m", "studio"]
        args = ["serve", "--root", str(root), "--cache-base", str(tmp_path / "cache")]
        with subprocess.Popen([sys.executable, *command, *args], stdin=subprocess.PIPE) as proc:
            try:
                with httpx.Client(base_url=origin, trust_env=False) as client:
                    for _ in range(100):
                        assert proc.poll() is None
                        try:
                            client.get("/").raise_for_status()
                            break
                        except httpx.ConnectError:
                            time.sleep(.1)
                    else:
                        pytest.fail("Avvio scaduto")
                    yield client
            finally:
                if proc.poll() is None:
                    if windows:
                        proc.stdin.write(b"q")
                        proc.stdin.flush()
                    else:
                        proc.send_signal(signal.SIGINT)
                    try:
                        proc.wait(timeout=15)
                    except subprocess.TimeoutExpired:
                        proc.kill()
                        pytest.fail("Arresto scaduto")
            assert proc.returncode == 0
    return start
