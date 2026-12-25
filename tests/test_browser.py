"""Esecuzione esplicita con YT_BROWSER=chromium oppure webkit."""
import os
import shutil
import socket
import subprocess

import pytest


@pytest.mark.skipif(not os.getenv("YT_BROWSER"), reason="Browser opzionale")
def test_workspace(tmp_path, live_server):
    from playwright.sync_api import sync_playwright, expect
    root = tmp_path / "YT"
    folder = root / "Videos/Screen"
    folder.mkdir(parents=True)
    (root/"Music").mkdir()
    links = root / "Links"
    links.mkdir()
    destination = "https://example.invalid/guide?q=1&lang=it"
    (links / "Guida.url").write_text("[InternetShortcut]\nURL="+destination)
    (links / "Errore.url").write_text("[InternetShortcut]\nURL=file:///invalid")
    first = folder / "01 - Montaggio video.mp4"
    subprocess.run(["ffmpeg","-v","error","-f","lavfi","-i","testsrc2=s=960x540:r=3:d=3",
                    "-c:v","libx264","-preset","ultrafast","-pix_fmt","yuv420p",str(first)],check=True)
    shutil.copy(first,folder/"02 - Seconda parte.mp4")
    uploaded = root / "Videos/Uploaded"
    uploaded.mkdir()
    shutil.copy(first, uploaded / "Pubblicato.mp4")
    with socket.socket() as sock:
        if sock.connect_ex(("127.0.0.1",8765))==0:
            pytest.skip("Porta in uso")
    with live_server(root) as client:
        origin = str(client.base_url)
        with sync_playwright() as pw:
            engine=os.environ["YT_BROWSER"]
            launch={}
            if os.getenv("YT_BROWSER_BIN"):
                launch["executable_path"]=os.environ["YT_BROWSER_BIN"]
            browser=getattr(pw,engine).launch(**launch)
            page=browser.new_page(viewport={"width":1440,"height":920},
                                  device_scale_factor=1.25 if os.name == "nt" else 1)
            # Verificare il testo senza sovrascrivere gli appunti dell'utente.
            page.add_init_script("""Object.defineProperty(navigator, 'clipboard', {
                value: {writeText: async value => {window.copiedText = value}}
            })""")
            errors=[]
            page.on("pageerror",lambda e: errors.append(str(e)))
            page.set_default_timeout(10000)
            page.goto(origin)
            expect(page.locator("#filename")).to_have_text(first.name)
            if os.name == "nt" and engine == "chromium":
                expect(page.locator("#media")).to_have_js_property("duration", 3)
                page.locator("#media").evaluate("video => video.currentTime = 1.5")
                expect(page.locator("#time")).to_have_text("00:01")
            page.fill("#instructions","Caffè e città\nSeconda riga")
            page.uncheck("#screenshots")
            page.locator(".file").nth(1).click()
            expect(page.locator("#instructions")).to_have_value("")
            expect(page.locator("#screenshots")).to_be_checked()
            page.locator(".file").first.click()
            expect(page.locator("#instructions")).to_have_value("Caffè e città\nSeconda riga")
            expect(page.locator("#screenshots")).not_to_be_checked()
            page.fill("#filter","Seconda")
            expect(page.locator(".file")).to_have_count(1)
            page.fill("#filter","")
            for width in [1440,390]:
                page.set_viewport_size({"width":width,"height":900})
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                if os.getenv("YT_SCREEN"):
                    page.screenshot(path=os.environ["YT_SCREEN"]+str(width)+".png",full_page=True)
            page.get_by_role("button", name="Video pubblicati").click()
            expect(page.locator("#list .file")).to_have_count(1)
            page.locator("#list .file").click()
            expect(page.locator("#filename")).to_have_text("Pubblicato.mp4")
            page.context.route("https://example.invalid/**",
                               lambda route: route.fulfill(content_type="text/html", body="<title>Guida</title>"))
            page.get_by_role("button", name="Collegamenti").click()
            expect(page.locator("#list .shortcut")).to_have_count(2)
            expect(page.locator("#list a")).to_have_count(1)
            expect(page.locator("#list a")).to_contain_text("example.invalid")
            expect(page.locator("#list [aria-disabled=true]")).to_contain_text("non valido")
            with page.context.expect_page(timeout=10000) as opened:
                page.get_by_role("link", name="Guida", exact=False).click()
            tab = opened.value
            expect(tab).to_have_title("Guida")
            assert tab.url == destination
            assert tab.evaluate("window.opener === null && !document.referrer")
            tab.close()
            expect(page.locator("#filename")).to_have_text("Pubblicato.mp4")
            assert not errors,errors
            browser.close()


@pytest.mark.skipif(not os.getenv("YT_BROWSER"), reason="Browser opzionale")
def test_prompt_progress(tmp_path, live_server):
    from playwright.sync_api import sync_playwright, expect
    root = tmp_path / "YT"
    folder = root / "Videos/Screen"
    folder.mkdir(parents=True)
    (folder / "test.mp4").touch()
    with socket.socket() as sock:
        if sock.connect_ex(("127.0.0.1",8765)) == 0:
            pytest.skip("Porta in uso")

    calls = []
    result = dict(document_id="demo", image_count=6)

    def start(route):
        calls.append(route.request.post_data_json)
        route.fulfill(json=dict(id="demo", state="running", stage="trascrizione", progress=.42))

    def status(route):
        route.fulfill(json=dict(id="demo", state="succeeded", result=result))

    with live_server(root) as client, sync_playwright() as pw:
        browser = getattr(pw, os.environ["YT_BROWSER"]).launch(executable_path=os.getenv("YT_BROWSER_BIN"))
        page = browser.new_page(viewport={"width":390, "height":900})
        page.route("**/api/v1/health", lambda r: r.fulfill(json={
            "token":"test", "components":{"features":{"speech":True, "editorial":False}}}))
        page.route("**/api/v1/jobs", start)
        page.route("**/api/v1/jobs/demo", status)
        page.add_init_script("""Object.defineProperty(navigator,'clipboard',{
            value:{writeText:async text=>{window.copiedText=text}}})""")
        page.route("**/api/v1/references", lambda r: r.fulfill(json={"id":"portrait"}))
        page.route("**/api/v1/jobs/demo/prompt", lambda r: r.fulfill(json={"text":"[00:00] Ciao"}))
        page.route("**/api/v1/jobs/demo/pdf", lambda r: r.fulfill(content_type="application/pdf", body=b"%PDF"))
        page.goto(str(client.base_url))
        expect(page.locator("#filename")).to_have_text("test.mp4")
        page.fill("#instructions", "Usa il ritratto")
        from PIL import Image
        photo = tmp_path / "foto.png"
        Image.new("RGB", (20, 20)).save(photo)
        page.set_input_files("#refs", photo)
        page.select_option("#refList select", "person")
        page.click("#generate")
        expect(page.locator("#steps strong")).to_have_text("42%")
        expect(page.locator("#steps li")).to_have_count(4)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        expect(page.locator("#download")).to_be_visible()
        expect(page.locator("#steps")).to_be_hidden()
        assert calls[0]["task"] == "prompt" and calls[0]["screenshots"]
        assert calls[0]["person_ids"] == ["portrait"] and calls[0]["prompt"] == "Usa il ritratto"
        page.click("#copy")
        expect(page.locator("#toast")).to_contain_text("Copiato")
        assert page.evaluate("window.copiedText") == "[00:00] Ciao"
        with page.expect_download() as downloaded:
            page.click("#download")
        assert downloaded.value.suggested_filename == "test - prompt.pdf"
        page.click("#refList button")
        expect(page.locator("#result")).to_be_hidden()
        expect(page.locator("#refList img")).to_have_count(0)
        browser.close()


@pytest.mark.skipif(not os.getenv("YT_BROWSER"), reason="Browser opzionale")
def test_video_editor(tmp_path, live_server):
    from playwright.sync_api import sync_playwright, expect
    root = tmp_path / "YT"
    folder = root / "Videos/Screen"
    folder.mkdir(parents=True)
    subprocess.run([
        "ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=320x180:r=25:d=10",
        "-f", "lavfi", "-i", "sine=duration=9", "-af", "apad=pad_dur=1",
        "-c:v", "libx264", "-c:a", "aac", str(folder / "Prova.mp4")
    ], check=True)
    with socket.socket() as sock:
        if sock.connect_ex(("127.0.0.1", 8765)) == 0:
            pytest.skip("Porta in uso")

    with live_server(root) as client, sync_playwright() as pw:
        browser = getattr(pw, os.environ["YT_BROWSER"]).launch(executable_path=os.getenv("YT_BROWSER_BIN"))
        page = browser.new_page(viewport={"width": 390, "height": 900})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        pending = []
        page.route("**/restarts", pending.append)
        page.goto(str(client.base_url))
        expect(page.get_by_role("tab", selected=True)).to_have_text("Parlato")
        expect(page.locator("#zoomControls")).to_be_hidden()
        page.click("#findErrors")
        expect(page.locator("#reviewStatus")).to_contain_text("in corso")

        # La risposta del parlato arriva mentre si lavora sui silenzi.
        page.get_by_role("tab", name="Parlato").press("ArrowRight")
        expect(page.get_by_role("tab", selected=True)).to_have_text("Silenzi")
        expect(page.get_by_role("tabpanel")).to_have_count(1)
        pending.pop().fulfill(json=[{
            "start": 1.5, "end": 2, "reason": "Ripetizione",
            "before": "Oggi vediamo come", "after": "Oggi vediamo come montare un video."
        }])
        expect(page.locator("#timeline")).to_be_hidden()
        page.keyboard.press("s")
        page.click("#analyze")
        expect(page.locator("#cutInfo")).to_contain_text("1 pausa")
        page.click("#clearSilence")
        expect(page.locator("#clearSilence")).to_be_disabled()

        page.click("#speechTab")
        expect(page.locator("#proposal")).to_be_visible()
        expect(page.locator("#zoomControls")).to_be_visible()
        page.keyboard.press("s")
        expect(page.locator("#reviewStatus")).to_contain_text("Revisione completata")
        page.click("#undo")
        expect(page.locator("#proposal")).to_be_visible()
        page.click("#approve")
        page.locator("#speechTab").press("End")
        expect(page.locator("#exportStats")).to_contain_text("1 taglio")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.fill("#exportName", "Montaggio.mp4")
        page.click("#exportSilence")
        expect(page.locator("#exportResult")).to_contain_text("Salvato in")
        assert (folder / "silence_removed/Montaggio.mp4").stat().st_size > 0
        assert not errors, errors
        browser.close()
