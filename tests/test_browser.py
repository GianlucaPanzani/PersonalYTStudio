"""Esecuzione esplicita con YT_BROWSER=chromium oppure webkit."""
import os
import shutil
import signal
import socket
import subprocess
import sys
import time

import httpx
import pytest


@pytest.mark.skipif(not os.getenv("YT_BROWSER"), reason="Browser opzionale")
def test_workspace(tmp_path):
    from playwright.sync_api import sync_playwright, expect
    root = tmp_path / "YT"
    folder = root / "videos/screen"
    folder.mkdir(parents=True)
    (root/"music").mkdir()
    first = folder / "01 - Montaggio video.mp4"
    subprocess.run(["ffmpeg","-v","error","-f","lavfi","-i","testsrc2=s=960x540:r=3:d=3",
                    "-c:v","libx264","-preset","ultrafast","-pix_fmt","yuv420p",str(first)],check=True)
    shutil.copy(first,folder/"02 - Seconda parte.mp4")
    with socket.socket() as sock:
        if sock.connect_ex(("127.0.0.1",8765))==0:
            pytest.skip("Porta in uso")
    proc=subprocess.Popen([sys.executable,"-m","studio","serve","--root",str(root),
                           "--cache-base",str(tmp_path/"cache")])
    origin="http://127.0.0.1:8765"
    try:
        for _ in range(90):
            assert proc.poll() is None
            try:
                httpx.get(origin,trust_env=False).raise_for_status()
                break
            except httpx.ConnectError:
                time.sleep(.1)
        with sync_playwright() as pw:
            engine=os.environ["YT_BROWSER"]
            launch={}
            if os.getenv("YT_BROWSER_BIN"):
                launch["executable_path"]=os.environ["YT_BROWSER_BIN"]
            browser=getattr(pw,engine).launch(**launch)
            page=browser.new_page(viewport={"width":1440,"height":920})
            errors=[]
            page.on("pageerror",lambda e: errors.append(str(e)))
            page.set_default_timeout(10000)
            page.goto(origin)
            expect(page.locator("#filename")).to_have_text(first.name)
            page.fill("#title","Guida al montaggio")
            page.fill("#summary","Testo personale")
            page.click("#add")
            page.fill(".chapter > input","Introduzione")
            page.click(".chapter button:last-child")
            page.locator(".file").nth(1).click()
            expect(page.locator("#title")).to_have_value("")
            page.locator(".file").first.click()
            expect(page.locator("#summary")).to_have_value("Testo personale")
            page.click("#copy")
            expect(page.locator("#modal[open], #toast:has-text('Copiato')").first).to_be_visible()
            if page.locator("#modal").is_visible():
                page.click("#no")
            page.click("#imagesTab")
            expect(page.locator("#headline")).to_have_value("Guida al montaggio")
            page.fill("#headline","Video")
            page.click("summary")
            page.select_option("#color","cyan")
            page.click("#make")
            save=page.locator("#selected button")
            expect(save).to_be_visible(timeout=45000)
            save.click()
            page.click("#yes")
            target=root/"images/miniatures/01 - Montaggio video.jpg"
            expect(page.locator("#toast")).to_contain_text("Salvata")
            assert target.is_file()
            save.click()
            expect(page.locator(".compare img")).to_have_count(2)
            page.click("#no")
            page.click("#textsTab")
            page.fill("#filter","Seconda")
            expect(page.locator(".file")).to_have_count(1)
            page.fill("#filter","")
            for width in [1440,390]:
                page.set_viewport_size({"width":width,"height":900})
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                if os.getenv("YT_SCREEN"):
                    page.screenshot(path=os.environ["YT_SCREEN"]+str(width)+".png",full_page=True)
            assert not errors,errors
            browser.close()
    finally:
        if proc.poll() is None:
            proc.send_signal(signal.SIGINT)
            proc.wait(timeout=15)
