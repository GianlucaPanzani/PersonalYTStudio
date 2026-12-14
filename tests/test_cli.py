import json
import signal
import socket
import subprocess
import sys
import time

import httpx
import pytest

from studio.__main__ import main


def test_bad_root(tmp_path, capsys):
    root = tmp_path / "missing"
    assert main(["doctor","--root",str(root)]) == 2
    assert "inesistente" in capsys.readouterr().err and not root.exists()


def test_doctor(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr("studio.diagnostics.which",lambda n: None)
    root = tmp_path / "YT"
    root.mkdir()
    assert main(["doctor","--root",str(root),"--cache-base",str(tmp_path/"cache")])==0
    data = json.loads(capsys.readouterr().out)
    assert not data["features"]["speech"] and data["features"]["catalog"]
    assert data["suggestions"] and not (tmp_path/"cache").exists()


def test_busy(tmp_path, capsys):
    root=tmp_path/"YT"
    root.mkdir()
    with socket.socket() as sock:
        sock.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
        try:
            sock.bind(("127.0.0.1",8765))
            sock.listen()
        except OSError:
            pass
        assert main(["serve","--root",str(root)])==2
        assert "8765" in capsys.readouterr().err


def test_live_server(tmp_path):
    with socket.socket() as sock:
        if sock.connect_ex(("127.0.0.1",8765))==0:
            pytest.skip("Porta 8765 in uso")
    root=tmp_path/"YT test"
    folder=root/"music"
    folder.mkdir(parents=True)
    (folder/"a.mp3").write_bytes(b"0123456789")
    p=subprocess.Popen([sys.executable,"-m","studio","serve","--root",str(root),
                        "--cache-base",str(tmp_path/"cache")])
    try:
        with httpx.Client(base_url="http://127.0.0.1:8765",trust_env=False) as client:
            for _ in range(100):
                assert p.poll() is None
                try:
                    page=client.get("/")
                    break
                except httpx.ConnectError:
                    time.sleep(.1)
            else:
                pytest.fail("Avvio scaduto")
            assert "YT Studio" in page.text
            assert client.get("/api/v1/health").json()["components"]["features"]["catalog"]
            uid=client.get("/api/v1/assets").json()["items"][0]["id"]
            asset=client.get("/api/v1/assets",params={"parent_id":uid}).json()["items"][0]
            r=client.get("/api/v1/assets/"+asset["id"]+"/content",headers={"Range":"bytes=1-3"})
            assert r.status_code==206 and r.content==b"123"
    finally:
        if p.poll() is None:
            p.send_signal(signal.SIGINT)
            try:
                p.wait(timeout=10)
            except subprocess.TimeoutExpired:
                p.kill()
                p.wait()
                pytest.fail("Arresto scaduto")
    assert p.returncode==0
